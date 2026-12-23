"""Official yearly series, read from every edition that is still online (private build).

District handbooks (DCS), livestock bulletins (DAPH), foreign employment (SLBFE), university
admissions (UGC), electricity sales (CEB), older Statistical Abstracts, food insecurity phases
(FEWS NET) and two seagrass maps. A figure printed in several editions is taken from the newest one,
and the change is counted in the QA report. Method and limits: ``docs/methods/official-series.md``.
"""

from __future__ import annotations

import csv
import json
import re
import zipfile
from collections import defaultdict
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import rasterio.windows

from slf import handbooks as hb
from slf.new_sources import (
    CROPS,
    LIBRARIES,
    Values,
    Words,
    _season,
    fill_blanks,
    label_of,
    load_matches,
    national_gaps,
    read_words,
    split_line,
    table_rows,
)
from slf.new_sources import SPECS as NEW_SPECS
from slf.official_series_files import HANDBOOKS, handbook_tables
from slf.research_layers import METRIC, Context, Out, _spec, _year, qa
from slf.spatial.build import Emitter, Held, Hierarchy, Layer, check_frame, load_zones
from slf.spatial.layers import IndicatorSpec, indicator_yaml

METHOD = "docs/methods/official-series.md"
MATCHES = ("geographies", "name-matches", "official-series.csv")
SPLIT_VINTAGE = "2012"  # divisions that were split between the 2012 and 2024 censuses
_AGRI: dict[str, Any] = {"topic": ("agriculture",)}
_SPECS = [
    _spec("vehicle_revenue_licences", "Vehicles with a revenue licence", HANDBOOKS, "count", "vehicles", 0,
          "Yearly revenue licences issued by the divisional secretariat, by kind of vehicle. A vehicle can be licensed away from where it is kept.", topic=("transport",), universe="licensed_vehicles"),
    _spec("samurdhi_families", "Families receiving Samurdhi", HANDBOOKS, "count", "families", 0,
          "Families receiving Samurdhi assistance. Aswesuma began to replace it in 2023, so later falls are a change of scheme.", topic=("social_protection",), universe="samurdhi_families", higher_is="neutral"),
    _spec("aswesuma_families", "Families receiving Aswesuma", HANDBOOKS, "count", "families", 0,
          "Families receiving the Aswesuma welfare benefit, all payment levels.", topic=("social_protection",), universe="aswesuma_families", higher_is="neutral"),
    _spec("government_pensioners", "Government pensioners", HANDBOOKS, "count", "pensioners", 0,
          "Retired civil government staff paid a pension through the divisional secretariat. Survivors, armed forces and other groups are left out.", topic=("social_protection",), universe="government_pensioners"),
    _spec("livestock_animals", "Farm animals", HANDBOOKS, "count", "animals", 0,
          "Farm animals counted by the livestock offices, by kind.", universe="livestock", **_AGRI),
    _spec("milk_per_day", "Milk production per day", HANDBOOKS, "count", "litres per day", 0,
          "Daily milk production, from cows and from buffaloes.", universe="milk_production", **_AGRI),
    _spec("eggs_per_day", "Egg production per day", HANDBOOKS, "count", "eggs per day", 0,
          "Daily production of hen eggs.", universe="egg_production", **_AGRI),
    _spec("milk_production", "Milk production", "daph-livestock-bulletins", "count", "litres", 0,
          "Milk produced in the year, from cows and from buffaloes. An estimate by the livestock department.", universe="milk_production", **_AGRI),
    _spec("meat_production", "Beef and mutton production", "daph-livestock-bulletins", "count", "kilograms", 0,
          "Beef and mutton from recorded slaughter in the year.", universe="recorded_slaughter", **_AGRI),
    _spec("foreign_employment_departures", "Registrations for foreign employment", "slbfe-foreign-employment", "count", "registrations", 0,
          "People registered with the Sri Lanka Bureau of Foreign Employment before leaving for work, by home district. Not a count of people abroad.", topic=("economy",), universe="registered_migrant_workers", higher_is="neutral"),
    _spec("university_admissions", "Students admitted to state universities", "ugc-university-admissions", "count", "students", 0,
          "Undergraduates admitted for the academic year, by district of admission. The year shown is the first year of the academic year. District quotas shape these numbers.", topic=("education",), universe="undergraduate_admissions"),
    _spec("electricity_sales", "Electricity sold", "ceb-electricity-sales", "count", "gigawatt hours", 3,
          "Electricity sold by the Ceylon Electricity Board in the area. LECO's customers are not included. Electricity areas are not districts.", topic=("energy",), universe="ceb_customers"),
    _spec("electricity_accounts", "Electricity consumer accounts", "ceb-electricity-sales", "count", "accounts", 0,
          "Consumer accounts of the Ceylon Electricity Board in the area at the end of the year. LECO's customers are not included.", topic=("energy",), universe="ceb_customers"),
    _spec("food_insecurity_phase", "Food insecurity phase (FEWS NET)", "fews-net-food-insecurity", "index", "IPC phase", 0,
          "Area phase of acute food insecurity judged by FEWS NET analysts, from 1 (minimal) to 5 (famine). An expert classification, not a survey.", topic=("food_security",), higher_is="worse", aggregation="none"),
    _spec("seagrass_area", "Seagrass seen by satellite", "global-seagrass-10m", "count", "hectares", 0,
          "Seagrass on a 10 m satellite map, given to the nearest district coast within 30 km. Deep or turbid water hides seagrass.", topic=("environment",), universe="coastal_waters"),
]  # fmt: skip
SPECS = {s.id: s for s in _SPECS}
ALL_SPECS = {**NEW_SPECS, **SPECS}
MODEL_ONLY = frozenset({"global-seagrass-10m", "fews-net-food-insecurity"})


def matches(catalog: Path, scheme: str) -> dict[str, str]:
    with catalog.joinpath(*MATCHES).open(encoding="utf-8") as f:
        return {r["source_label"]: r["geography_id"] for r in csv.DictReader(f) if r["scheme"] == scheme}  # fmt: skip


def districts(catalog: Path) -> dict[str, str]:
    """Printed district names; provinces are left out."""
    names = {**load_matches(catalog, "admin"), **matches(catalog, "admin")}
    return {k: v for k, v in names.items() if v == "LK" or len(v) == 4}


def emit(
    layer: Layer, indicator: str, values: Values, locator: str,
    breakdown: dict[str, str] | None = None, vintage: str | None = None,
    specs: dict[str, IndicatorSpec] | None = None, **kw: Any,
) -> list[pd.DataFrame]:  # fmt: skip
    frames = []
    for period, by_place in sorted(values.items()):
        ids = sorted(by_place)
        out = Emitter(Hierarchy(ids, {}, {}), specs=specs or ALL_SPECS)
        when = _season(period) if period.endswith(("maha", "yala")) else _year(period)
        out.add(
            layer, indicator, np.array([by_place[g] for g in ids], dtype=float),
            **{**when, "time_support": "interval_total", "collection_method": "admin_register",
               "data_nature": "administrative_count", "how": "value as published",
               "locator": locator, "first": len(ids), "breakdown": breakdown, **kw},
        )  # fmt: skip
        for frame in out.frames:
            if vintage:
                frame = frame.assign(geography_vintage=vintage)
            old = frame.geography_id.str.contains("-V2012-")
            frames.append(frame.assign(geography_vintage=frame.geography_vintage.mask(old, SPLIT_VINTAGE)))  # fmt: skip
    return frames


def layer_of(dataset: str, held: Held) -> Layer:
    return Layer(dataset, [held], "admin-as-published", held.path.name)


def words(ctx: Context, dataset: str, stem: str) -> dict[int, list[Words]]:
    path = ctx.held_dir / "words" / dataset / f"{stem}.tsv"
    if not path.exists():
        raise FileNotFoundError(f"{path}: run scripts/pdf_words.swift first (see {METHOD})")
    return read_words(path)


class Newest:
    """Values by series, period and place. The newest edition wins; changed figures are counted."""

    def __init__(self) -> None:
        self.held: dict[tuple[str, str], dict[str, tuple[float, int, Held, str]]] = defaultdict(
            dict
        )
        self.revised: list[tuple[str, str, str, float, float]] = []

    def put(self, series: str, period: str, rows: dict[str, float], edition: int, held: Held, where: str) -> None:  # fmt: skip
        slot = self.held[series, period]
        for place, value in rows.items():
            old = slot.get(place)
            if old and not np.isnan(old[0]) and not np.isnan(value) and old[1] != edition:
                a, b = (old[0], value) if old[1] < edition else (value, old[0])
                if abs(a - b) > 0.5:
                    self.revised.append((series, period, place, a, b))
            if old is None or np.isnan(old[0]) or (edition > old[1] and not np.isnan(value)):
                slot[place] = (value, edition, held, where)

    def values(self, series: str) -> Values:
        return {p: {g: v[0] for g, v in slot.items()} for (s, p), slot in self.held.items() if s == series}  # fmt: skip

    def frames(self, dataset: str, series: str, indicator: str, **kw: Any) -> list[pd.DataFrame]:
        out = []
        for (name, period), slot in sorted(self.held.items(), key=lambda x: x[0]):
            if name != series:
                continue
            groups: dict[tuple[str, str], list[str]] = defaultdict(list)
            for place, (_, _, held, where) in slot.items():
                groups[held.path.name, where].append(place)
            for (_, where), places in sorted(groups.items()):
                held = slot[places[0]][2]
                out += emit(layer_of(dataset, held), indicator, {period: {g: slot[g][0] for g in places}}, where, **kw)  # fmt: skip
        return out

    def note(self, what: str) -> str:
        big = [r for r in self.revised if abs(r[4] - r[3]) > 0.1 * max(abs(r[3]), 1)]
        text = f"{what}: {len(self.revised)} figures differ between editions, {len(big)} by more than 10%. The newest edition is used."
        worst = sorted(big, key=lambda r: -abs(r[4] - r[3]) / max(abs(r[3]), 1))[:5]
        if worst:
            text += " Largest: " + "; ".join(f"{s} {g} {p}: {a:,.0f} then {b:,.0f}" for s, p, g, a, b in worst) + "."  # fmt: skip
        return text


# --- District handbooks -----------------------------------------------------------------------

KINDS = {
    "livestock": ("cattle", "buffalo", "goats", "pigs", "chicken", "ducks", "turkeys"),
    "vehicles": ("car", "motor_cycle", "three_wheeler", "private_bus", "dual_purpose", "lorry", "land_vehicle", "other"),
}  # fmt: skip
WIDTHS = {
    "livestock": (7,), "milk": (6,), "schools": (7, 6), "teachers": (3,), "samurdhi": (5, 4, 3, 6),
    "aswesuma": (5, 6, 4), "vehicles": (8,), "pensioners": (7, 8, 9, 6, 10),
}  # fmt: skip
# Words that must stand over a column: the headings are checked, not assumed.
HEADS = {
    "livestock": {"cattle": 0, "buffaloes": 1, "goats": 2, "pigs": 3, "duck": 5, "turkey": 6},
    "vehicles": {"cars": 0, "bicycles": 1, "weelers": 2, "wheelers": 2, "bus": 3, "lorry": 5, "land": 6},
    "pensioners": {"civil": 0},
}  # fmt: skip


def headings_agree(lines: list[hb.Placed], columns: list[float], heads: dict[str, int]) -> str:
    """Empty if each heading that can be read stands over its column; else what is wrong."""
    for line in lines[:45]:
        for centre, word in line:
            column = heads.get(hb.key(word))
            if column is None or centre < columns[0] - 40:
                continue
            nearest = int(np.abs(np.array(columns) - centre).argmin())
            if abs(nearest - column) > 1 or (len(heads) == 1 and nearest != column):
                return f"'{word}' stands over column {nearest + 1}, not {column + 1}"
    return ""


# Tables that read well but are wrong at the source.
WITHHELD = {
    "2025-LK23-teachers.pdf": "source error: pupils and teachers are twice the Statistical Abstract's (293,128 pupils against 146,564)",
    "2019-LK52-vehicles.pdf": "source error: about a tenth of the licences of the years before and after",
}  # fmt: skip


def read_handbook(path: Path, topic: str, names: dict[str, str]) -> hb.Table:
    lines = hb.read_lines(path)
    first = hb.Table(problem="no text (scanned page)") if not lines else None
    for width in WIDTHS[topic] if lines else ():
        table = hb.read_table(lines, names, width)
        if not table.problem and topic in HEADS:
            table.problem = headings_agree(lines, table.columns, HEADS[topic])
        if not table.problem:
            return table
        first = first or table
    assert first is not None
    return first


def checked(topic: str, table: hb.Table) -> list[str]:
    """Checks a table can fail as a whole: its own totals, across and down."""
    wrong = []
    skip = {2} if topic == "teachers" else set()
    for i, gap in enumerate(hb.column_gaps(table)):
        size = max((table.total or [0] * 99)[i], 1)
        if i not in skip and gap is not None and abs(gap) > max(1, 0.001 * size):
            wrong.append(f"column {i + 1} adds up to {size + gap:,.0f}, printed {size:,.0f}")
    return wrong


def handbooks(ctx: Context) -> Out:
    name = HANDBOOKS
    files = ctx.files("dcs", name)
    places = hb.Places(ctx.catalog)
    notes: list[str] = []
    frames: list[pd.DataFrame] = []
    tally: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    refused, gaps, rows_out = [], [], 0
    for want in handbook_tables(ctx.catalog):
        topic = want.topic
        if topic in ("births", "business", "crimes", "accidents"):
            continue
        count = tally[topic]
        count["wanted"] += 1
        held = files.get(want.name)
        if held is None:
            count["not online"] += 1
            refused.append((want.name, "not online"))
            continue
        words_file = ctx.held_dir / "words" / name / f"{want.name[:-4]}.tsv"
        if not words_file.exists():
            raise FileNotFoundError(
                f"{words_file}: run scripts/pdf_words.swift first (see {METHOD})"
            )
        where = f"District handbook {want.edition}, table {want.number}"
        table = read_handbook(words_file, topic, places.names[want.district])
        if table.problem:
            count["refused"] += 1
            refused.append((want.name, table.problem))
            continue
        ids = places.resolve(want.district, list(table.rows))
        if len(set(ids.values())) != len(ids):
            count["refused"] += 1
            refused.append((want.name, "two names for one division"))
            continue
        wrong = checked(topic, table)
        absent = places.missing(want.district, set(ids.values()))
        reason = WITHHELD.get(want.name)
        if absent and (wrong or table.total is None):
            reason = f"incomplete: {len(absent)} divisions missing and no total to prove the rest"
        if reason:
            count["refused"] += 1
            refused.append((want.name, reason))
            continue
        count["read"] += 1
        if wrong:
            count["total does not add up"] += 1
            gaps.append((want.name, "; ".join(wrong)))
        elif table.total is None:
            count["no total printed"] += 1
        rows = {ids[n]: v for n, v in table.rows.items()}
        bad_columns = {i for i, g in enumerate(hb.column_gaps(table)) if g is not None and not (topic == "teachers" and i == 2) and abs(g) > max(1, 0.001 * (table.total or [0] * 99)[i])}  # fmt: skip
        total = [float("nan") if i in bad_columns else t for i, t in enumerate(table.total or [])]
        if total:
            rows[want.district] = total
        rows_out += len(rows)
        layer = layer_of(name, held)
        for indicator, breakdown, values, drop in _measures(topic, rows):
            if drop:
                notes.append(f"{want.name}: {drop}")
            frames += emit(layer, indicator, {str(want.edition - 1): values}, where, breakdown, time_support="interval_total" if topic in ("vehicles",) else "snapshot")  # fmt: skip
    checks = []
    for topic, count in tally.items():
        done = count["read"] / count["wanted"]
        text = ", ".join(f"{v} {k}" for k, v in count.items())
        checks.append((f"{topic}: at least 80% of the tables read", done >= 0.8, text))
    by_reason: dict[str, list[str]] = defaultdict(list)
    for file, reason in refused:
        by_reason[re.sub(r"\d+ names, \d+ rows", "names and rows do not match:", reason.split(":")[0])].append(f"{file[:-4]} ({reason})")  # fmt: skip
    for reason, items in sorted(by_reason.items(), key=lambda x: -len(x[1])):
        notes.append(f"Refused, {reason}: {len(items)}. " + "; ".join(sorted(items)) + ".")
    for file, text in gaps:
        notes.append(f"Printed total withheld, {file[:-4]}: {text}.")
    notes.append("Held but not built: births (table 2.14) and business places (5.1: counted by local authority, with kinds that change between editions).")  # fmt: skip
    notes.append("Held but not built: crimes (12.1) and road accidents (12.2). The area covered changes between editions without notice (Puttalam's crimes for 2017 are 1,077 in the 2018 edition and 3,094 in the 2020 edition), and some editions print national totals in a district table (Colombo, Trincomalee and Anuradhapura, 2020).")  # fmt: skip
    notes.append("Tables on illness (7.2) and maternal deaths (8.16) hold cells of one person and were not fetched.")  # fmt: skip
    frame = pd.concat(frames)
    return Out(name, frame, notes, checks)


def _measures(topic: str, rows: dict[str, list[float]]) -> Iterable[tuple[str, dict[str, str] | None, dict[str, float], str]]:  # fmt: skip
    def column(i: int) -> dict[str, float]:
        return {g: v[i] for g, v in rows.items()}

    if topic in KINDS:
        indicator = "livestock_animals" if topic == "livestock" else "vehicle_revenue_licences"
        for i, kind in enumerate(KINDS[topic]):
            yield indicator, {"kind": kind}, column(i), ""
    elif topic == "milk":
        yield "milk_per_day", {"animal": "cow"}, column(1), ""
        yield "milk_per_day", {"animal": "buffalo"}, column(3), ""
        yield "eggs_per_day", None, column(5), ""
    elif topic == "teachers":
        # The table prints pupils, teachers and their ratio: a row that disagrees is withheld.
        bad = [g for g, (p, t, r) in rows.items() if not (t > 0 and abs(p / t - r) <= max(0.15, 0.01 * r))]  # fmt: skip
        text = f"ratio does not follow from pupils and teachers, both withheld: {', '.join(bad)}" if bad else ""  # fmt: skip
        nan = float("nan")
        yield "government_school_pupils", None, {g: nan if g in bad else v[0] for g, v in rows.items()}, text  # fmt: skip
        yield "government_school_teachers", None, {g: nan if g in bad else v[1] for g, v in rows.items()}, ""  # fmt: skip
    elif topic == "schools":
        bad = [g for g, v in rows.items() if abs(np.nansum(v[:-1]) - v[-1]) > 0.5]
        text = f"types do not add up to the total, withheld: {', '.join(bad)}" if bad else ""
        yield "government_schools", None, {g: float("nan") if g in bad else v[-1] for g, v in rows.items()}, text  # fmt: skip
    elif topic in ("samurdhi", "aswesuma"):
        # The first column is all families, the others are payment bands that change over the years.
        bad = [g for g, v in rows.items() if abs(np.nansum(v[1:]) - v[0]) > max(1, 0.02 * v[0])]
        text = f"payment bands do not add up to all families, withheld: {', '.join(bad)}" if bad else ""  # fmt: skip
        yield f"{topic}_families", None, {g: float("nan") if g in bad else v[0] for g, v in rows.items()}, text  # fmt: skip
    elif topic == "pensioners":
        yield "government_pensioners", None, column(0), ""


# --- Livestock bulletins ----------------------------------------------------------------------

BULLETINS = (
    (r"Cattle Population", "cattle", True), (r"Buffalo Population", "buffalo", True),
    (r"Goat Population", "goats", False), (r"Swine Population", "pigs", False),
    (r"Cow Milk Production", "cow", False), (r"Buffalo Milk Production", "buffalo_milk", False),
    (r"Beef and Mutton Production", "meat", False), (r"Beef Production", "beef", False),
    (r"Mutton Production", "mutton", False), (r"4\.1 Milk Production", "milk", False),
)  # fmt: skip


def livestock(ctx: Context) -> Out:
    name = "daph-livestock-bulletins"
    files = ctx.files("daph", name)
    labels = districts(ctx.catalog)
    newest = Newest()
    checks: list[tuple[str, bool, str]] = []
    notes: list[str] = []
    odd_tables = []
    good = 0
    for file, held in sorted(files.items()):
        edition = int(file[10:14])
        used = 0
        tables: list[tuple[int, tuple[str, bool], list[str], dict[str, list[float]]]] = []
        for page, lines in words(ctx, name, file[:-4]).items():
            texts = [" ".join(w for _, w in line) for line in lines]
            title = next(((s, last) for text in texts[:6] for p, s, last in BULLETINS if re.search(p, text, re.I)), None)  # fmt: skip
            found: dict[str, list[float]] = {}
            for line in lines:
                text, cells = split_line(line)
                label = label_of(re.sub(r"[*\s]+$", "", text), labels)
                if label and cells and labels[label] not in found:
                    found[labels[label]] = cells
            if title and len(found) >= 8:
                years = next((re.findall(r"20[12]\d", t) for t in texts[:12] if len(re.findall(r"20[12]\d", t)) >= 2 and not re.search("[a-z]{4}", t, re.I)), [])  # fmt: skip
                tables.append((page, title, years, found))
            elif (
                tables
                and not title
                and page == tables[-1][0] + 1
                and not set(found) & set(tables[-1][3])
            ):
                tables[-1][3].update(found)  # the table goes on
        for page, (series, last_only), years, rows in tables:
            columns = [series] if last_only else {"milk": ["cow", "buffalo_milk", "all_milk"], "meat": ["beef", "mutton"]}.get(series, [series] * max(1, len(years)))  # fmt: skip
            periods = [str(edition)] * len(columns) if last_only or len(years) < 2 else years
            rows = {g: v[-1:] if last_only else v for g, v in rows.items()}
            rows = {g: v for g, v in rows.items() if len(v) == len(columns)}
            missing = 26 - len(rows)
            if "LK" not in rows or missing:
                odd_tables.append(f"{edition} page {page} {series}: {len(rows)} of 26 rows")
            if len(rows) < 20:
                continue
            used += 1
            if "LK" in rows:
                bad = national_gaps(rows, lambda t: max(5, 0.001 * t))
                good += not bad
                for i, parts in bad.items():
                    notes.append(f"{edition}, page {page}, {columns[i]} {periods[i]}: districts add up to {parts:,.0f}, which is not the printed total. National value withheld.")  # fmt: skip
            for i, (column, period) in enumerate(zip(columns, periods, strict=True)):
                newest.put(column, period, {g: v[i] for g, v in rows.items()}, edition, held, f"Livestock Statistical Bulletin {edition}, PDF page {page}")  # fmt: skip
        checks.append((f"{edition}: district tables found", used > 0, f"{used} tables" if used else "pages are pictures, not text; the years are covered by the five-year tables of later bulletins where they exist"))  # fmt: skip
    # Two series with one and the same figure in one place and year are a copying error.
    for period, by_place in newest.values("cow").items():
        other = newest.values("buffalo_milk").get(period, {})
        for place, value in by_place.items():
            if value > 0 and other.get(place) == value:
                notes.append(f"Milk {period}, {place}: cow and buffalo milk are both printed as {value:,.0f}. Both withheld as a likely copying error.")  # fmt: skip
                for series in ("cow", "buffalo_milk"):
                    slot = newest.held[series, period]
                    slot[place] = (float("nan"), *slot[place][1:])
    frames: list[pd.DataFrame] = []
    for series, indicator, breakdown in (
        ("cattle", "livestock_animals", {"kind": "cattle"}), ("buffalo", "livestock_animals", {"kind": "buffalo"}),
        ("goats", "livestock_animals", {"kind": "goats"}), ("pigs", "livestock_animals", {"kind": "pigs"}),
        ("cow", "milk_production", {"animal": "cow"}), ("buffalo_milk", "milk_production", {"animal": "buffalo"}),
        ("beef", "meat_production", {"kind": "beef"}), ("mutton", "meat_production", {"kind": "mutton"}),
    ):  # fmt: skip
        snapshot = indicator == "livestock_animals"
        frames += newest.frames(name, series, indicator, breakdown=breakdown, data_nature="official_estimate", time_support="snapshot" if snapshot else "interval_total")  # fmt: skip
    notes += [newest.note("Livestock and milk"), *odd_tables]
    notes.append(f"{good} tables add up to their printed national total in every column.")
    return Out(name, pd.concat(frames), notes, checks)


# --- Foreign employment -----------------------------------------------------------------------


def migration(ctx: Context) -> Out:
    name = "slbfe-foreign-employment"
    files = ctx.files("slbfe", name)
    labels = districts(ctx.catalog)
    newest = Newest()
    checks = []
    for edition, page, years, take in (
        (2020, 27, ("2017", "2018", "2019", "2020"), (0, 1, 2, 3)),
        (2021, 28, ("2017", "2018", "2019", "2020", "2021"), (0, 1, 2, 3, 4)),
        (2022, 15, ("2022",), (0,)), (2023, 18, ("2023",), (0,)), (2025, 12, ("2024", "2025"), (4, 9)),
    ):  # fmt: skip
        file = f"migration-{edition}.pdf"
        lines = words(ctx, name, file[:-4])[page]
        rows, odd = table_rows(lines, {**labels, "Total": "LK"}, max(take) + 1)
        unknown = next((c for t, c in map(split_line, lines) if t == "Not Identified"), [0.0] * len(rows["LK"]))  # fmt: skip
        parts = np.sum([v for g, v in rows.items() if g != "LK"], axis=0) + np.array(unknown)
        ok = len(rows) == 26 and np.abs(parts - np.array(rows["LK"])).max() == 0
        checks.append((f"{edition}: 25 districts add up to the total", ok, f"{len(rows) - 1} districts; {odd or 'no odd rows'}"))  # fmt: skip
        for year, i in zip(years, take, strict=True):
            newest.put("all", year, {g: v[i] for g, v in rows.items()}, edition, files[file], f"SLBFE annual statistics {edition}, PDF page {page}")  # fmt: skip
    frames = newest.frames(name, "all", "foreign_employment_departures")
    # DS divisions: 2023 only
    held = files["migration-2023.pdf"]
    places = hb.Places(ctx.catalog)
    pages = hb.read_lines(ctx.held_dir / "words" / name / "migration-2023.tsv")
    done, bad = _divisions(pages, places, labels)
    values = {g: v for _, rows in done for g, v in rows.items()}
    notes = [newest.note("Foreign employment"), *bad]
    checks.append(("2023: DS divisions read for every district", len(done) == 25, f"{len(done)} districts, {len(values)} divisions"))  # fmt: skip
    national = newest.held["all", "2023"]
    wrong = [
        d for d, rows in done if abs(sum(rows.values()) - national[d][0]) > 0.02 * national[d][0]
    ]
    checks.append(("2023: divisions add up to the district within 2%", not wrong, ", ".join(wrong) or "all"))  # fmt: skip
    frames += emit(layer_of(name, held), "foreign_employment_departures", {"2023": values}, "SLBFE annual statistics 2023, tables 17 onward")  # fmt: skip
    notes.append("DS division tables for 2020 to 2022 are not used. In 2020 Badulla town holds 62% of its district, and in 2022 one division of Galle holds 11,754 of 15,330 registrations: a default entry in the register, not where people live.")  # fmt: skip
    notes.append("Cells by skill level and sex are often below five people for a DS division, so only the total is built.")  # fmt: skip
    return Out(name, pd.concat(frames), notes, checks)


def _divisions(lines: list[hb.Placed], places: hb.Places, labels: dict[str, str]) -> tuple[list[tuple[str, dict[str, float]]], list[str]]:  # fmt: skip
    """The 2023 tables by DS division: a heading with the district, then names with seven numbers."""
    names = {hb.key(k): v for k, v in labels.items() if v != "LK"}
    done: list[tuple[str, dict[str, float]]] = []
    bad = []
    district, block, inside, edge = "", [], False, 0.0
    for line in lines:
        said = hb.key(hb.words_only(line))
        if said.endswith("district") and said[:-8] in names and not hb.cells(line):
            district, block, inside = names[said[:-8]], [], False
        elif district and "divisional" in said and "secretariat" in said:
            edge = next(c for c, w in line if "ivisional" in w) - 60
            inside = True
        elif inside and said.startswith("total"):
            text = "".join(hb.key(" ".join(w for c, w in x if c > edge and re.search("[A-Za-z]", w))) for x in block)  # fmt: skip
            numbers = [c for x in block if len(c := [v for _, v in hb.cells(x)]) == 7]
            text = text.replace("femalemaletotal", "")
            found, left = hb.find_names(text, places.names[district])
            total = [v for _, v in hb.cells(line)][-1]
            own = "".join(k for k, v in names.items() if v == district)
            left = [x for x in left if x not in own]  # the district's name beside the table
            if left or len(found) != len(numbers) or len(set(found)) != len(found):
                bad.append(f"2023 divisions of {district} refused: {len(found)} names, {len(numbers)} rows, unknown {left}.")  # fmt: skip
            elif abs(sum(n[-1] for n in numbers) - total) > 2:
                bad.append(
                    f"2023 divisions of {district} refused: they do not add up to {total:,.0f}."
                )
            else:
                ids = places.resolve(district, found)
                done.append(
                    (district, {ids[n]: v[-1] for n, v in zip(found, numbers, strict=True)})
                )
            district, block, inside = "", [], False
        elif inside:
            block.append(line)
    return done, bad


# --- University admissions --------------------------------------------------------------------

UGC_ORDER = ("LK11", "LK12", "LK13", "LK22", "LK21", "LK23", "LK31", "LK32", "LK33", "LK41", "LK45", "LK42", "LK44", "LK43", "LK53", "LK51", "LK52", "LK62", "LK61", "LK71", "LK72", "LK81", "LK82", "LK92", "LK91")  # fmt: skip


def universities(ctx: Context) -> Out:
    name = "ugc-university-admissions"
    files = ctx.files("ugc", name)
    typed = ctx.catalog.parent / "overrides" / "ugc-university-admissions.csv"
    by_hand: dict[int, list[float]] = {}
    with typed.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            edition = int(r["target"].split(",")[0].removeprefix("edition "))
            by_hand.setdefault(edition, []).append(float(r["new_value"]))
    labels = districts(ctx.catalog)
    frames: list[pd.DataFrame] = []
    checks, notes = [], []
    for file, held in sorted(files.items()):
        edition = int(file[11:15])
        pages = words(ctx, name, file[:-4])
        cells, where = _admission_row(pages)
        if cells is None and edition in by_hand:
            cells, where = by_hand[edition], "read by eye from the page picture (overrides/ugc-university-admissions.csv)"  # fmt: skip
        if cells is None:
            notes.append(f"{edition}: no text and not read by eye; no values.")
            continue
        *places, special, total = cells
        ok = len(places) == 25 and sum(places) + special == total
        checks.append((f"{edition - 1}/{edition % 100}: 25 districts and special intake add up to the total", ok, f"{total:,.0f} students, {special:,.0f} special intake"))  # fmt: skip
        order = _column_order(pages, labels)
        if order and order != list(UGC_ORDER):
            checks.append((f"{edition}: districts in the expected column order", False, str(order)))
        if ok:
            values = {**dict(zip(UGC_ORDER, places, strict=True)), "LK": total}
            frames += emit(layer_of(name, held), "university_admissions", {str(edition - 1): values}, f"University Statistics {edition}, chapter 2, {where}")  # fmt: skip
    notes.append("The country total includes special and additional intake, which has no district.")
    return Out(name, pd.concat(frames), notes, checks)


def _admission_row(pages: dict[int, list[Words]]) -> tuple[list[float] | None, str]:
    """25 districts, special intake and total, from the row that adds up to its own last number."""
    best: tuple[list[float] | None, str] = (None, "")
    for page, lines in pages.items():
        for line in lines:
            _, c = split_line(line)
            if len(c) == 27 and c[26] > 15_000 and sum(c[:26]) == c[26]:
                best = (c, f"PDF page {page}")
    return best


def _column_order(pages: dict[int, list[Words]], labels: dict[str, str]) -> list[str] | None:
    """Districts from left to right on a page whose headings can be read."""
    keyed = {hb.key(k): v for k, v in labels.items() if v != "LK"}
    keyed["nuwara"] = "LK23"
    for lines in pages.values():
        at: dict[str, float] = {}
        for line in lines:
            for left, word in line:
                place = keyed.get(hb.key(word))
                if place:
                    at.setdefault(place, left)
        if len(at) == 25 and len({round(x) for x in at.values()}) == 25:
            return sorted(at, key=lambda g: at[g])
    return None


# --- Electricity ------------------------------------------------------------------------------

_AREA = re.compile(
    r"^(.*?[A-Za-z).\d]\*?)\s+([\d,]+\.\d{3}|-)\s+([\d,]+\.\d{3}|-)\s+(?:-?[\d,.]+%|-)\s+(?:[\d,]+\.\d+|-)\s+"
    r"(?:[\d,]+\.\d+|-)\s+(?:-?[\d,.]+%|-)\s+([\d,]+|-)\s+([\d,]+|-)\s+(?:-?[\d,.]+%|-)$"
)


def electricity(ctx: Context) -> Out:
    name = "ceb-electricity-sales"
    files = ctx.files("ceb", name)
    areas = matches(ctx.catalog, "ceb")
    newest = Newest()
    checks, notes = [], []
    for file, held in sorted(files.items()):
        edition = int(file[6:10])
        folder = ctx.held_dir / "pages" / name / file[:-4]
        if edition == 2015:
            notes.append("2015 edition: pages are pictures. Its year is printed again in the 2016 edition.")  # fmt: skip
            continue
        texts = sorted(folder.glob("page-*.txt"))
        if not texts:
            raise FileNotFoundError(f"{folder}: run scripts/pdf_pages.swift first (see {METHOD})")
        blocks = wrong = 0
        seen: set[str] = set()
        for path in texts:
            text = path.read_text(encoding="utf-8")
            if "PROVINCIAL SALES BY AREAS" not in text:
                continue
            block: list[tuple[str, list[float]]] = []
            for line in text.splitlines():
                found = _AREA.match(line.strip())
                if not found:
                    continue
                label = found[1]
                numbers = [0.0 if x == "-" else float(x.replace(",", "")) for x in found.groups()[1:]]  # fmt: skip
                if not label.endswith("TOTAL"):
                    block.append((label, numbers))
                    continue
                gap = np.abs(np.sum([n for _, n in block], axis=0) - np.array(numbers)) if block else np.array([9e9])  # fmt: skip
                blocks += 1
                if gap.max() > 1.5:
                    wrong += 1
                    notes.append(f"{edition}, {path.stem}: areas before '{label}' miss the total by up to {gap.max():,.1f}.")  # fmt: skip
                for area, (gwh0, gwh1, acc0, acc1) in block:
                    new = area.endswith("*") and gwh0 == 0
                    place = areas.get(area.rstrip("*").replace("\u2019", "'"))
                    if place is None:
                        checks.append((f"{edition}: area '{area}' is known", False, "not in the name file"))  # fmt: skip
                        continue
                    seen.add(place)
                    if (
                        new
                    ):  # opened during the year: no earlier figure, and sales of part of a year
                        notes.append(f"{edition}: {area.rstrip('*')} is a new area; its first sales cover part of the year and are withheld.")  # fmt: skip
                        gwh0 = gwh1 = acc0 = float("nan")
                    where = f"Sales and Generation Data Book {edition}, PDF {path.stem}"
                    for series, year, value in (("gwh", edition - 1, gwh0), ("gwh", edition, gwh1), ("accounts", edition - 1, acc0), ("accounts", edition, acc1)):  # fmt: skip
                        newest.put(series, str(year), {place: value}, edition, held, where)
                block = []
        checks.append((f"{edition}: areas add up to each province total", not wrong, f"{len(seen)} areas, {blocks} totals"))  # fmt: skip
    frames = newest.frames(name, "gwh", "electricity_sales", vintage="ceb-areas")
    frames += newest.frames(name, "accounts", "electricity_accounts", vintage="ceb-areas", time_support="snapshot")  # fmt: skip
    notes.append(newest.note("Electricity"))
    notes.append("Area limits move. Areas created or redrawn in the period (for example Matale, Nuwara Eliya, Wariyapola in 2021) must not be compared across the change.")  # fmt: skip
    return Out(name, pd.concat(frames), notes, checks)


# --- Statistical Abstract, other editions -------------------------------------------------------


MIN_DISTRICTS = 20  # a table read for fewer places is left out


def abstracts(ctx: Context) -> Out:
    name = "dcs-statistical-abstract-series"
    files = ctx.files("dcs", name)
    district = {**districts(ctx.catalog), "Total": "LK"}
    fishing = load_matches(ctx.catalog, "fisheries")
    fishing = {**fishing, **matches(ctx.catalog, "fisheries")}
    newest = Newest()
    checks: list[tuple[str, bool, str]] = []
    notes: list[str] = []

    def lines(edition: int, table: str) -> list[Words]:
        return [line for page in words(ctx, name, f"{edition}-{table}").values() for line in page]

    def put(edition: int, table: str, series: str, periods: Iterable[str], rows: dict[str, list[float]], offset: int = 0) -> None:  # fmt: skip
        for i, period in enumerate(periods):
            newest.put(series, period, {g: v[offset + i] for g, v in rows.items()}, edition, files[f"{edition}-{table}.pdf"], f"Statistical Abstract {edition}, table {table}")  # fmt: skip

    def tidy(rows: dict[str, list[float]], edition: int, table: str, slack: float = 0) -> bool:
        gaps = national_gaps(rows, lambda t: slack) if "LK" in rows else {}
        for i, parts in gaps.items():
            notes.append(f"{edition} table {table}, column {i + 1}: places add up to {parts:,.0f}, not the printed total. Total withheld.")  # fmt: skip
        return not gaps

    for edition, first in ((2022, 2016), (2023, 2017), (2025, 2019)):
        school: dict[str, dict[str, list[float]]] = defaultdict(dict)
        place = None
        for line in lines(edition, "14.11"):
            text, cells = split_line(line)
            kind = next((k for k in ("Schools", "Pupils", "Teachers") if text.endswith(k)), None)
            if kind and place and len(cells) == 6:
                school[kind].setdefault(place, cells)
            elif not cells:
                label = "Sri Lanka" if text.endswith("Total") else label_of(text, district)
                place = district[label] if label else place
        for kind, series in (("Schools", "government_schools"), ("Pupils", "government_school_pupils"), ("Teachers", "government_school_teachers")):  # fmt: skip
            tidy(school[kind], edition, "14.11")
            checks.append((f"{edition} 14.11 {kind.lower()}: 25 districts", len([g for g in school[kind] if g != "LK"]) == 25, f"{len(school[kind])} rows"))  # fmt: skip
            put(edition, "14.11", series, [str(first + i) for i in range(6)], school[kind])

    for edition, first, width in ((2022, 2014, 8), (2023, 2015, 8), (2025, 2018, 7)):
        rows, odd = table_rows(lines(edition, "5.34"), fishing, width)
        checks.append((f"{edition} 5.34: 15 fishing districts", len(rows) == 16, f"{len(rows)} rows; {odd or 'none odd'}"))  # fmt: skip
        tidy(rows, edition, "5.34", 6)
        rows.pop("LK", None)
        put(edition, "5.34", "marine_fish_catch", [str(first + i) for i in range(width)], rows)

    for edition, year in ((2022, "2020"), (2023, "2021"), (2025, "2024")):
        rows, odd = table_rows(lines(edition, "6.7"), district, 6)
        checks.append((f"{edition} 6.7: 25 districts", len(rows) == 26, f"{len(rows)} rows; {odd or 'none odd'}"))  # fmt: skip
        tidy(rows, edition, "6.7")
        for i, kind in enumerate(("residential", "non_residential", "additions")):
            put(edition, "6.7", f"new_buildings:{kind}", [year], rows, 2 * i)
            if edition != 2023:  # 2021 works out at under 9 per building: another unit, not stated
                put(edition, "6.7", f"new_building_floor_space:{kind}", [year], rows, 2 * i + 1)

    notes.append("2023 edition 6.7: floor space for 2021 withheld. 46,641 for 5,349 new homes cannot be square feet, and the unit is not stated.")  # fmt: skip

    for edition, years in ((2022, ("2020", "2021")), (2023, ("2021", "2022")), (2025, ("2023", "2024"))):  # fmt: skip
        rows, odd = table_rows(lines(edition, "7.20"), district, 18)
        rows = {g: v for g, v in rows.items() if g == "LK" or len(g) == 4}
        checks.append((f"{edition} 7.20: 25 districts", len(rows) == 26, f"{len(rows)} rows; {odd or 'none odd'}"))  # fmt: skip
        tidy(rows, edition, "7.20")
        if len(rows) < MIN_DISTRICTS:
            notes.append(f"{edition} 7.20: blank cells cannot be placed in {len(odd)} rows; edition not used.")  # fmt: skip
            continue
        if all(v[j] == v[j + 1] for g, v in rows.items() if g != "LK" for j in range(0, 18, 2)):
            notes.append(
                f"{edition} 7.20: both years print the same figures, so they are one count."
            )
        for i, kind in enumerate(LIBRARIES):
            put(edition, "7.20", f"libraries:{kind}", years, rows, 2 * i)

    for edition, first in ((2022, 2017), (2023, 2018), (2025, 2020)):
        rows, odd = table_rows(lines(edition, "8.5"), district, 5)
        rows = {g: v for g, v in rows.items() if g != "LK" and len(g) == 4}
        high = max((x for v in rows.values() for x in v if not np.isnan(x)), default=0)
        checks.append((f"{edition} 8.5: 25 districts, prices in a believable range", len(rows) == 25 and high < 200, f"{len(rows)} rows, highest {high}; {odd or 'none odd'}"))  # fmt: skip
        rows = {g: [x if x > 0 else float("nan") for x in v] for g, v in rows.items()}
        put(edition, "8.5", "paddy_farm_gate_price_samba", [str(first + i) for i in range(5)], rows)

    for edition, year in ((2023, "2012"), (2025, "2024")):
        rows, odd = table_rows(lines(edition, "14.2"), district, 3)
        between = all(min(v[1:]) <= v[0] <= max(v[1:]) for v in rows.values())
        checks.append((f"{edition} 14.2: 25 districts, both sexes between male and female", len(rows) == 26 and between, f"{len(rows)} rows; {odd or 'none odd'}"))  # fmt: skip
        for i, sex in enumerate(("both", "male", "female")):
            put(edition, "14.2", f"literacy_rate_10plus:{sex}", [year], rows, i)

    _crops(ctx, name, district, put, notes, checks)

    frames: list[pd.DataFrame] = []
    field = {"new_buildings": "kind", "new_building_floor_space": "kind", "libraries": "type", "literacy_rate_10plus": "sex", "highland_crop_extent": "crop"}  # fmt: skip
    for series in sorted({s for s, _ in newest.held}):
        indicator, _, part = series.partition(":")
        kw: dict[str, Any] = {}
        if indicator == "literacy_rate_10plus":
            kw = {"data_nature": "census_count", "collection_method": "enumeration", "time_support": "snapshot"}  # fmt: skip
        elif indicator == "paddy_farm_gate_price_samba":
            kw = {"time_support": "interval_mean", "data_nature": "survey_estimate", "collection_method": "sample_survey"}  # fmt: skip
        elif indicator == "marine_fish_catch":
            kw = {"vintage": "fisheries-2024"}
        elif indicator == "highland_crop_extent":
            kw = {"data_nature": "official_estimate"}
        elif indicator.startswith(("government_school", "libraries")):
            kw = {"time_support": "snapshot"}
        frames += newest.frames(name, series, indicator, breakdown={field[indicator]: part} if part else None, **kw)  # fmt: skip
    notes.append(newest.note("Statistical Abstracts 2022, 2023 and 2025"))
    notes.append("The 2024 edition is the dataset dcs-statistical-abstract-2024. Held but not built here: 15.1 and 16.5.")  # fmt: skip
    return Out(name, pd.concat(frames), notes, checks)


def _crops(ctx: Context, name: str, district: dict[str, str], put: Any, notes: list[str], checks: list[Any]) -> None:  # fmt: skip
    """Table 5.17: two pages a season. The season is read from each page."""
    for edition in (2022, 2023, 2025):
        ok = 0
        pages = words(ctx, name, f"{edition}-5.17")
        for page, page_lines in sorted(pages.items()):
            head = " ".join(w for line in page_lines[:14] for _, w in line)
            when = re.search(r"(Maha|Yala)\D{0,12}(20\d\d)(?:\s*/\s*(?:20)?(\d\d))?", head, re.I)
            width = next((len(c) for t, c in map(split_line, page_lines) if t.endswith("Sri Lanka")), 0)  # fmt: skip
            if not when or width not in (8, 9):
                notes.append(
                    f"{edition} 5.17 page {page}: season or columns not recognised; not used."
                )
                continue
            season = f"{when[2]}/{when[3]}-maha" if when[1].lower() == "maha" and when[3] else f"{when[2]}-yala"  # fmt: skip
            group = CROPS[(page - 1) % 2]
            first_crop = "kurakkan" if (page - 1) % 2 == 0 else "manioc"
            if first_crop not in head.lower().replace(" ", ""):
                notes.append(
                    f"{edition} 5.17 page {page}: expected the {first_crop} group; not used."
                )
                continue
            rows, odd = table_rows(fill_blanks(page_lines, width), district, width)
            gaps = national_gaps(rows, lambda t: max(15, 0.01 * t)) if "LK" in rows else {}
            ok += len(rows) == 26
            if odd:
                notes.append(f"{edition} 5.17 {season}: rows with another number of cells: {odd}.")
            if gaps:
                notes.append(f"{edition} 5.17 {season}: total withheld for {', '.join(group[i] for i in gaps if i < len(group))}.")  # fmt: skip
            if len(rows) < MIN_DISTRICTS:
                notes.append(f"{edition} 5.17 {season}: only {len(rows)} rows read; page not used.")
                continue
            for i, crop in enumerate(group[:width]):
                put(edition, "5.17", f"highland_crop_extent:{crop}", [season], rows, i)
        checks.append((f"{edition} 5.17: 26 rows on each page", ok == len(pages), f"{ok} of {len(pages)} pages"))  # fmt: skip


# --- Food insecurity and seagrass ---------------------------------------------------------------


def food_insecurity(ctx: Context) -> Out:
    name = "fews-net-food-insecurity"
    held = ctx.files("fews-net", name)["ipcphase-lk.csv"]
    labels = districts(ctx.catalog)
    data = pd.read_csv(held.path, encoding="utf-8-sig")
    now = data[data.scenario_name.str.strip() == "Current Situation"]
    unknown = sorted(set(now.geographic_unit_name) - set(labels))
    frames: list[pd.DataFrame] = []
    layer = layer_of(name, held)
    per_month = []
    for start, rows in now.groupby("projection_start"):
        month = str(start)[:7]
        values = {labels[n]: float(v) for n, v in zip(rows.geographic_unit_name, rows.value, strict=True) if n in labels}  # fmt: skip
        per_month.append(len(values))
        frames += emit(layer, "food_insecurity_phase", {month: values}, f"IPC phase API, current situation from {start}", period=month, start=str(start), end=str(rows.projection_end.iloc[0]), time_support="snapshot", collection_method="expert_assessment", data_nature="modelled_estimate")  # fmt: skip
    checks = [("Every unit is a known district, 25 each month", not unknown and set(per_month) == {25}, f"{per_month}; unknown: {unknown or 'none'}")]  # fmt: skip
    notes = [f"{len(data) - len(now)} rows of projections are held but not built: they are forecasts and go out of date.",
             "FEWS NET began reporting on Sri Lanka by district in June 2026, so there is no longer history."]  # fmt: skip
    return Out(name, pd.concat(frames), notes, checks)


def _seagrass_blocks(job: tuple[str, str]) -> pd.DataFrame:
    """Hectares of seagrass in blocks of 16 cells (about 160 m), around Sri Lanka."""
    archive, member = job
    with rasterio.open(f"zip://{archive}!{member}") as src:
        box = rasterio.windows.from_bounds(79.0, 5.5, 82.3, 10.2, src.transform)
        window = box.round_offsets().round_lengths().intersection(rasterio.windows.Window(0, 0, src.width, src.height))  # type: ignore[call-arg]  # fmt: skip
        window = rasterio.windows.Window(int(window.col_off) // 16 * 16, int(window.row_off) // 16 * 16, int(window.width) // 16 * 16, int(window.height) // 16 * 16)  # type: ignore[call-arg]  # fmt: skip
        found = []
        for top in range(0, int(window.height), 4096):
            high = min(4096, int(window.height) - top)
            part = rasterio.windows.Window(window.col_off, window.row_off + top, window.width, high)  # type: ignore[call-arg]  # fmt: skip
            cells = src.read(1, window=part) == 1
            blocks = cells.reshape(high // 16, 16, -1, 16).sum(axis=(1, 3))
            r, c = np.nonzero(blocks)
            x, y = src.transform * (window.col_off + c * 16 + 8, window.row_off + top + r * 16 + 8)
            step = abs(src.transform.a)
            hectares = (step * 111_320 * np.cos(np.radians(y))) * (step * 110_600) / 1e4
            found.append(pd.DataFrame({"x": x, "y": y, "ha": blocks[r, c] * hectares}))
    return pd.concat(found)


def seagrass(ctx: Context) -> Out:
    name = "global-seagrass-10m"
    files = ctx.files("zenodo", name)
    zones = ctx.zones.frame[["geography_id", "geometry"]]
    land = gpd.GeoDataFrame(zones).to_crs(METRIC)
    land = land.assign(district=land.geography_id.str[:4]).dissolve("district").reset_index()
    land["geometry"] = land.geometry.simplify(20)
    frames: list[pd.DataFrame] = []
    checks, notes = [], []
    outline = ctx.files("natural-earth", "natural-earth")["ne_50m_admin_0_countries.zip"]
    countries: Any = gpd.read_file(f"zip://{outline.path}")
    india = countries[countries.ADM0_A3 == "IND"].to_crs(METRIC).geometry.union_all()
    for file, period, start, end in (
        ("GlobalSeagrass2019_2020.zip", "2020", "2019-01-01", "2020-12-31"),
        ("GlobalSeagrass2023_2024.zip", "2024", "2023-01-01", "2024-12-31"),
    ):  # fmt: skip
        held = files[file]
        with zipfile.ZipFile(held.path) as z:
            members = [m for m in z.namelist() if m.endswith(("-0000851968-0002883584.tif", "-0000917504-0002883584.tif"))]  # fmt: skip
        with ProcessPoolExecutor(2) as pool:
            cells = pd.concat(pool.map(_seagrass_blocks, [(str(held.path), m) for m in members]))
        points: Any = gpd.GeoDataFrame(cells, geometry=gpd.points_from_xy(cells.x, cells.y), crs="EPSG:4326").to_crs(METRIC).reset_index(drop=True)  # fmt: skip
        near: Any = gpd.sjoin_nearest(points, land[["district", "geometry"]], max_distance=30_000, distance_col="d")  # fmt: skip
        near = near[~near.index.duplicated()]
        away = near.geometry.distance(india)
        ours = near[near.d <= away]
        by = ours.groupby("district").ha.sum()
        values = {str(g): float(v) for g, v in by.items()}
        values["LK"] = float(by.sum())
        checks.append((f"{period}: two tiles cover the island", len(members) == 2, f"{by.sum():,.0f} ha nearer to Sri Lanka, {near.ha.sum() - by.sum():,.0f} ha nearer to India, {cells.ha.sum() - near.ha.sum():,.0f} ha beyond 30 km"))  # fmt: skip
        frames += emit(layer_of(name, held), "seagrass_area", {period: values}, f"{file}, tiles at column 2883584", period=period, start=start, end=end, time_support="observed_around", collection_method="satellite_observation", data_nature="modelled_estimate", how="cells given to the nearest district coast within 30 km")  # fmt: skip
    notes.append("Each cell is given to the nearest district coast. This is our own allocation, not a legal sea boundary. Cells nearer to India than to Sri Lanka are left out.")  # fmt: skip
    notes.append("The two maps come from the same method on different images. The difference between them mixes real change with mapping error, which the authors do not give for Sri Lanka.")  # fmt: skip
    return Out(name, pd.concat(frames), notes, checks)


BUILDERS: dict[str, Callable[[Context], Out]] = {
    HANDBOOKS: handbooks,
    "daph-livestock-bulletins": livestock,
    "slbfe-foreign-employment": migration,
    "ugc-university-admissions": universities,
    "ceb-electricity-sales": electricity,
    "dcs-statistical-abstract-series": abstracts,
    "fews-net-food-insecurity": food_insecurity,
    "global-seagrass-10m": seagrass,
}


def build(
    *, raw_root: Path, catalog_root: Path, spine_dir: Path, text_dir: Path, out_dir: Path,
    only: Iterable[str] = (),
) -> list[tuple[Out, list[str]]]:  # fmt: skip
    """``text_dir`` holds ``words/<dataset>/<pdf>.tsv`` and ``pages/<dataset>/<pdf>/page-NNN.txt``."""
    names = list(only) or list(BUILDERS)
    zones: Any = None  # slow to load, and only the seagrass map needs the shapes
    if "global-seagrass-10m" in names:
        zones = load_zones(spine_dir)
    ctx = Context([raw_root.parent], catalog_root, zones, Hierarchy([], {}, {}), text_dir, out_dir)
    done = []
    for name in names:
        folder = out_dir / name
        folder.mkdir(parents=True, exist_ok=True)
        out = BUILDERS[name](ctx)
        errors = check_frame(out.frame)
        frame = out.frame
        if name in MODEL_ONLY:
            frame = frame.assign(preferred=False, preferred_reason="Model output or expert judgement; not a count.")  # fmt: skip
        frame = frame.assign(breakdown=[json.dumps(b) if isinstance(b, dict) else None for b in frame["breakdown"]])  # fmt: skip
        frame.to_parquet(folder / "observations.parquet", index=False)
        (folder / "qa.md").write_text(qa(out, errors), encoding="utf-8")
        done.append((out, errors))
    return done


def write_indicators(catalog_root: Path) -> None:
    for spec in SPECS.values():
        text = indicator_yaml(spec).replace("docs/methods/landscape.md", METHOD)
        (catalog_root / "indicators" / f"{spec.id}.yaml").write_text(text, encoding="utf-8")
