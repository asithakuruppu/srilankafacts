"""Fifth December 2026 source scan: vital statistics, jobs, poverty, old forest, soil and others.

Private build. Vital statistics are in ``vital_tables``. Method: ``docs/methods/district-tables.md``.
"""

from __future__ import annotations

import html
import json
import re
import zipfile
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import openpyxl
import pandas as pd
import rasterio

from slf import vital_tables as vt
from slf.district_tables_files import (
    CLIMATE,
    CLIMATE_VARIABLES,
    DEPTHS,
    EXPRESSWAYS,
    FOREST,
    FUTURES,
    HEAT,
    INSCRIPTIONS,
    JOBS,
    LAND,
    MONUMENTS,
    POVERTY,
    QUAKES,
    SCENARIOS,
    SOIL,
    SOILS,
    STARTER,
    STORMS,
    VITAL,
    YIELD_ERRORS,
)
from slf.new_sources import _write_points
from slf.official_series import emit, layer_of
from slf.official_series import words as read_pdf_words
from slf.recorded_tables import adds_up
from slf.research_layers import Context, Out, _mean, _national, _spec, qa
from slf.sector_tables import text_of
from slf.spatial import zonal
from slf.spatial.build import Emitter, Hierarchy, Layer, check_frame, load_zones
from slf.spatial.layers import IndicatorSpec, indicator_yaml

METHOD = "docs/methods/district-tables.md"
_FOREST: dict[str, Any] = {"topic": ("environment",)}
_SOIL = "Modelled worldwide by ISRIC on a 250 m grid, mean over the place, top 30 cm. A model, not a local survey."
_CLIMATE = "Middle of many climate models, with the 10th and 90th percentile. A projection under an emissions scenario, not a forecast and not a fact."
_SPECS: list[IndicatorSpec] = [
    *vt.SPECS.values(),
    _spec("private_employees", "Private and semi-government employees", JOBS, "count", "persons", 0,
          "Employees of private and semi-government workplaces, estimated from a postal survey. Small districts are unreliable: Mannar goes from 1,332 to 302 in two years.", topic=("economy",), universe="private_employees"),
    _spec("mpi_headcount", "People poor on several measures", POVERTY, "ratio", "percent", 1,
          "People who lack at least a third of the weighted measures of the national poverty index (health, education, living standard), 2019. A sample survey: read the 95% range (`estimate` low and high).", topic=("economy", "poverty"), universe="population", higher_is="worse"),
    _spec("mpi_value", "Multidimensional poverty index", POVERTY, "index", "index", 3,
          "Share of people poor on several measures times how many measures they lack, 2019, with its 95% range.", topic=("economy", "poverty"), universe="population", higher_is="worse", aggregation="none"),
    _spec("natural_forest_1992", "Natural forest by type, 1992", FOREST, "count", "hectares", 0,
          "Natural forest by type in 1992, from satellite images of that time. Old definitions: do not compare directly with today's satellite maps.", **_FOREST),
    _spec("closed_forest_area", "Closed forest, 1983 and 1992", FOREST, "count", "hectares", 0,
          "Closed-canopy natural forest in 1983 and 1992. The two years may come from different methods, and gains of over 40% in some districts are hard to believe.", **_FOREST),
    _spec("forest_plantation_1992", "Timber plantations, 1992", FOREST, "count", "hectares", 0, "Planted timber forest by kind of tree, 1992.", **_FOREST),
    _spec("home_garden_area", "Home gardens, 1983 and 1992", FOREST, "count", "hectares", 0,
          "Land under home gardens. Two studies give different areas for 1992 (`study`).", topic=("agriculture",)),
    _spec("tree_crop_area_1992", "Rubber, coconut and tea land, 1992", FOREST, "count", "hectares", 0, "Land under rubber, coconut and tea in 1992.", topic=("agriculture",)),
    _spec("declared_monuments", "Declared ancient monuments", MONUMENTS, "count", "monuments", 0,
          "Ancient monuments declared by gazette up to the end of 2024. It shows what has been declared, not all that exists.", topic=("culture",), universe="declared_monuments"),
    _spec("expressway_daily_traffic", "Vehicles a day on expressways", EXPRESSWAYS, "count", "vehicles per day", 0,
          "Average daily traffic by expressway. Until 2022 the southern and outer circular roads are counted together.", topic=("transport",), universe="expressway_traffic", aggregation="none"),
    _spec("projected_temperature", "Projected average temperature", CLIMATE, "mean", "degrees Celsius", 2, _CLIMATE, topic=("climate",), universe="ambient_air"),
    _spec("projected_rainfall", "Projected yearly rain", CLIMATE, "mean", "mm", 0, _CLIMATE, topic=("climate",), universe="rainfall"),
    *(_spec(f"soilgrids_{v}", n, SOIL, "mean", u, 1, f"{d} {_SOIL}", topic=("landscape", "soil")) for v, n, u, d in (
        ("phh2o", "Soil acidity (world model)", "pH", "Acidity of the soil in water."),
        ("soc", "Soil organic carbon (world model)", "grams per kilogram", "Organic carbon in the soil."),
        ("clay", "Clay in soil (world model)", "percent", "Clay share of the soil."),
        ("sand", "Sand in soil (world model)", "percent", "Sand share of the soil."),
        ("nitrogen", "Soil nitrogen (world model)", "grams per kilogram", "Total nitrogen in the soil."))),
    _spec("paddy_yield_standard_error", "Paddy yield, margin of error", YIELD_ERRORS, "ratio", "kilograms per hectare", 0,
          "Standard error of the official average paddy yield. The true yield is likely to lie within two of these on either side.", topic=("agriculture",), universe="paddy_fields"),
]  # fmt: skip
SPECS = {s.id: s for s in _SPECS}
MODEL_ONLY = frozenset({SOIL, CLIMATE})
NEEDS_ZONES = frozenset({SOIL, QUAKES, HEAT})


def _emit(dataset: str, held: Any, indicator: str, values: dict[str, dict[str, float]], where: str, breakdown: dict[str, str] | None = None, **kw: Any) -> list[pd.DataFrame]:  # fmt: skip
    return emit(layer_of(dataset, held), indicator, values, where, breakdown, specs=SPECS, **kw)


# --- Jobs, poverty, monuments, traffic ----------------------------------------------------------


def jobs(ctx: Context) -> Out:
    files = ctx.files("labour-department", JOBS)
    names = {**vt.district_names(ctx.catalog), "Total": "LK"}
    frames: list[pd.DataFrame] = []
    checks, by_year = [], {}
    kw: dict[str, Any] = {"collection_method": "sample_survey", "data_nature": "survey_estimate", "time_support": "observed_around"}  # fmt: skip
    ends = "|".join(sorted(names, key=len, reverse=True))
    for year in ("2020", "2021", "2022"):
        rows: dict[str, float] = {}
        shares: dict[str, float] = {}
        pages = read_pdf_words(ctx, JOBS, f"survey-{year}")
        page = max((p for p, x in pages.items() if any("Table 5.1" in text_of(w) for w in x)), key=lambda p: sum(bool(re.search(rf"({ends}) \d", text_of(w))) for w in pages[p]))  # fmt: skip
        for line in pages[page]:
            m = re.search(rf"\b({ends}) (\d[\d,]*) (\d+(?:\.\d)?)\b", text_of(line))
            if m and names[m[1]] not in rows:
                rows[names[m[1]]] = float(m[2].replace(",", ""))
                shares[names[m[1]]] = float(m[3])
        gap = rows["LK"] - sum(v for g, v in rows.items() if g != "LK")
        near = all(abs(100 * v / rows["LK"] - shares[g]) < 0.0501 for g, v in rows.items())
        checks.append((f"{year}: 25 districts add up, printed shares agree", len(rows) == 26 and abs(gap) <= 5 and near, f"{len(rows) - 1} districts, {rows['LK']:,.0f} employees, gap {gap:,.0f}"))  # fmt: skip
        by_year[year] = rows
        frames += _emit(JOBS, files[f"survey-{year}.pdf"], "private_employees", {year: rows}, f"Table 5.1, PDF p. {page}", **kw)  # fmt: skip
    table = pd.DataFrame(by_year).drop("LK")
    swing = (table.max(axis=1) / table.min(axis=1)).sort_values(ascending=False)
    unsteady: Any = swing[swing > 1.5]
    frame = pd.concat(frames)
    weak = frame.geography_id.isin(unsteady.index)
    frame = frame.assign(preferred=~weak, preferred_reason=np.where(weak, "The three yearly surveys differ by more than half; too uncertain to show.", frame.preferred_reason))  # fmt: skip
    return Out(JOBS, frame, [
        "**A postal survey with no margin of error by district.** Workplaces with 100 or more workers were all approached, smaller ones only sampled.",
        f"In {len(unsteady)} districts the highest year is more than 1.5 times the lowest, so they are marked `preferred = false`: " + ", ".join(f"{g} ({v:.1f})" for g, v in unsteady.items()) + ".",
        "Do not read yearly changes as jobs gained or lost.",
    ], checks)  # fmt: skip


def poverty(ctx: Context) -> Out:
    held = ctx.files("dcs", POVERTY)["mpi-2019.pdf"]
    names = {k: v for k, v in vt.district_names(ctx.catalog).items() if v != "LK"}
    pages = read_pdf_words(ctx, POVERTY, "mpi-2019")
    ends = "|".join(sorted(names, key=len, reverse=True))
    number = r"(\d+\.\d+)"
    row = re.compile(
        rf"({ends}) {number}% {number} {number} {number} {number}% {number}% {number}%"
    )
    found: dict[str, tuple[list[float], int]] = {}
    for page, lines in pages.items():
        for line in lines:
            m = row.search(text_of(line))
            if m and names[m[1]] not in found:
                found[names[m[1]]] = ([float(x) for x in m.groups()[1:]], page)
    ordered = all(v[2] <= v[1] <= v[3] and v[5] <= v[4] <= v[6] for v, _ in found.values())
    page = next(p for _, p in found.values())
    kw: dict[str, Any] = {"collection_method": "sample_survey", "data_nature": "survey_estimate", "time_support": "observed_around"}  # fmt: skip
    frames: list[pd.DataFrame] = []
    for indicator, first in (("mpi_value", 1), ("mpi_headcount", 4)):
        for i, estimate in enumerate(("value", "low_95", "high_95")):
            frames += _emit(POVERTY, held, indicator, {"2019": {g: v[first + i] for g, (v, _) in found.items()}}, f"Table 4, PDF p. {page}", {"estimate": estimate}, **kw)  # fmt: skip
    wide = sorted(((v[6] - v[5], g) for g, (v, _) in found.items()), reverse=True)[:3]
    share = sum(v[0] for v, _ in found.values())
    return Out(POVERTY, pd.concat(frames), [
        "**Show the range with every figure.** Widest: " + ", ".join(f"{g} ({w:.1f} points)" for w, g in wide) + ".",
        "The table's own column of population shares looks wrong (it gives Mullaitivu 5.4% and Kandy 3.0% of the population), so it is not built. I did not find what it should be.",
        "The other tables (children, provinces, single measures) are held, not built.",
    ], [("25 districts, each value inside its range", len(found) == 25 and ordered, f"{len(found)} districts; population shares add up to {share:.1f}%")])  # fmt: skip


def monuments(ctx: Context) -> Out:
    held = ctx.files("archaeology-department", MONUMENTS)["report-2024.pdf"]
    names = {**vt.district_names(ctx.catalog), "Total": "LK"}
    lines = [(p, text_of(x)) for p, v in read_pdf_words(ctx, MONUMENTS, "report-2024").items() for x in v]  # fmt: skip
    start = next(
        i for i, (_, t) in enumerate(lines) if t.startswith("Number of Monuments declared")
    )
    rows: dict[str, list[float]] = {}
    for _, text in lines[start:]:
        m = re.fullmatch(r"(?:\d\d )?([A-Z][A-Za-z ]+?) (\d+)", text)
        if m and m[1] in names and names[m[1]] not in rows:
            rows[names[m[1]]] = [float(m[2])]
            if m[1] == "Total":
                break
    ok, said = adds_up(rows)
    return Out(MONUMENTS, pd.concat(_emit(MONUMENTS, held, "declared_monuments", {"2024": {g: v[0] for g, v in rows.items()}}, f"Number of monuments declared, PDF p. {lines[start][0]}", time_support="snapshot")), [
        "Counts only: the report gives no places or names. Fewer in one district can mean less survey work, not less history.",
    ], [("25 districts add up to the printed total", ok and len(rows) == 26, f"{said}, {rows['LK'][0]:,.0f} monuments")])  # fmt: skip


def expressways(ctx: Context) -> Out:
    held = ctx.files("ministry-of-highways", EXPRESSWAYS)["report-2023.pdf"]
    pages = read_pdf_words(ctx, EXPRESSWAYS, "report-2023")
    page = next(p for p, x in pages.items() if any("Table 2.2.1.1" in text_of(w) for w in x) and p > 20)  # fmt: skip
    rows = {}
    for line in pages[page]:
        m = re.search(r"\b(20[12]\d) (\d[\d,]*(?:\.\d+)?) (\d[\d,]*(?:\.\d+)?)", text_of(line))
        if m:
            rows[m[1]] = [float(m[i].replace(",", "")) for i in (2, 3)]
    frames: list[pd.DataFrame] = []
    for i, road in enumerate(("southern_and_outer_circular", "colombo_katunayake")):
        frames += _emit(EXPRESSWAYS, held, "expressway_daily_traffic", {y: {"LK": v[i]} for y, v in rows.items()}, f"Table 2.2.1.1, PDF p. {page}", {"road": road}, time_support="interval_mean")  # fmt: skip
    years = sorted(rows)
    return Out(EXPRESSWAYS, pd.concat(frames), [
        "A count of trips, not of different vehicles. The roads are recorded under the country, because a road crosses districts.",
        "The report does not explain the jump of the southern and outer circular roads: the network also grew in these years.",
        "Monthly figures for 2023 are only in charts; not built.",
    ], [("eleven years", years == [str(y) for y in range(2013, 2024)], f"{years[0]} to {years[-1]}, {len(years)} years")])  # fmt: skip


# --- Forest and tree crops ----------------------------------------------------------------------


def html_rows(content: str) -> list[list[str]]:
    """Cells of every table row; the text between two rows goes with the row that follows it."""
    text = re.sub(r"(?i)</t[dh]>", "|", content)
    text = re.sub(r"(?i)</tr>", "\x00", text)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    return [[" ".join(c.split()) for c in row.split("|")][:-1] for row in text.split("\x00")]


def forest_tables(content: str, names: dict[str, str]) -> dict[int, dict[str, list[float]]]:
    """Table number -> place -> cells. An empty cell or NA is not a number."""
    out: dict[int, dict[str, list[float]]] = {}
    at = 0
    for cells in html_rows(content):
        head = re.search(r"Table ?(\d+)\s?\.", cells[0]) if cells else None
        if head:
            at = int(head[1])
        name = cells[0] if cells else ""
        if at and name in names and names[name] not in out.setdefault(at, {}):
            values = []
            for cell in cells[1:]:
                plain = cell.replace(",", "").replace(" ", "")
                values.append(float(plain) if re.fullmatch(r"-?\d*\.?\d+", plain) else float("nan"))
            out[at][names[name]] = values
    return out


def forest(ctx: Context) -> Out:
    held = ctx.files("fao", FOREST)["tables.html"]
    totals = dict.fromkeys(("Totals", "TOTALS", "Totals (ha)"), "LK")
    names = {**vt.district_names(ctx.catalog), **totals}
    tables = forest_tables(held.path.read_text(encoding="latin-1"), names)
    frames: list[pd.DataFrame] = []
    checks: list[tuple[str, bool, str]] = []
    kw: dict[str, Any] = {"collection_method": "satellite_observation", "data_nature": "modelled_estimate", "time_support": "observed_around"}  # fmt: skip

    def put(table: int, column: int, indicator: str, year: str, part: dict[str, str] | None, slack: float, scale: float = 1) -> None:  # fmt: skip
        rows = {g: v[column] * scale for g, v in tables[table].items() if len(v) > column}
        parts = np.nansum([v for g, v in rows.items() if g != "LK"])
        off = rows["LK"] - parts
        ok = abs(off) <= slack
        checks.append((f"{indicator} {year} {part or ''}".strip(), ok, f"table {table}: {sum(1 for g, v in rows.items() if g != 'LK' and v == v)} districts, printed total {rows['LK']:,.0f}, districts {parts:,.0f}"))  # fmt: skip
        if not ok:
            rows["LK"] = float("nan")
        frames.extend(_emit(FOREST, held, indicator, {year: rows}, f"Table {table}", part, **kw))

    kinds = ("montane", "sub_montane", "lowland_rain", "moist_monsoon", "dry_monsoon", "riverine_dry", "mangrove", "sparse", "all")  # fmt: skip
    for i, kind in enumerate(kinds):
        put(3, i, "natural_forest_1992", "1992", {"type": kind}, 15)
    put(6, 2, "closed_forest_area", "1983", None, 15)
    put(6, 1, "closed_forest_area", "1992", None, 15)
    # Table 7 gives Galle and Matara as one figure (99,000 ha in 1992); it belongs to neither.
    both = next((r for r in html_rows(held.path.read_text(encoding="latin-1")) if r and r[0] == "Galle and Matara"), None)  # fmt: skip
    joint = [float(c.replace(",", "")) for c in both[2:4]] if both else [0.0, 0.0]
    for column, year in ((1, "1983"), (2, "1992")):
        rows7 = tables[7]
        rows7["outside"] = [float("nan"), *joint]
        parts = np.nansum([v[column] for g, v in rows7.items() if g != "LK"])
        off = rows7["LK"][column] - parts
        checks.append((f"home_garden_area {year}, first study", abs(off) <= 15, f"table 7: printed total {rows7['LK'][column]:,.0f}, rows {parts:,.0f}, of which Galle and Matara together {joint[column - 1]:,.0f}"))  # fmt: skip
        by = {g: v[column] for g, v in rows7.items() if g != "outside"}
        if abs(off) > 15:
            by["LK"] = float("nan")
        frames += _emit(FOREST, held, "home_garden_area", {year: by}, "Table 7", {"study": "jewell_1995"}, **kw)  # fmt: skip
    put(12, 1, "home_garden_area", "1992", {"study": "forestry_master_plan_1995"}, 1500, 1000)
    for i, kind in enumerate(("conifers", "eucalyptus", "teak", "mahogany", "all")):
        put(9, i, "forest_plantation_1992", "1992", {"kind": kind}, 15)
    for i, crop in enumerate(("rubber", "coconut", "tea")):
        put(13, i, "tree_crop_area_1992", "1992", {"crop": crop}, 1500, 1000)
    change = {g: 100 * (v[1] / v[2] - 1) for g, v in tables[6].items() if g != "LK"}
    up = sorted(((v, g) for g, v in change.items() if v > 30), reverse=True)
    return Out(FOREST, pd.concat(frames), [
        f"Closed forest fell from {tables[6]['LK'][2]:,.0f} ha in 1983 to {tables[6]['LK'][1]:,.0f} ha in 1992 in the printed totals.",
        "**Treat district changes with care.** Some districts gain over 30% in nine years, which natural forest does not do: " + ", ".join(f"{g} +{v:.0f}%" for v, g in up) + ". Different methods in the two years are the likely reason; I could not confirm it.",
        "Home gardens: the first study gives one figure for Galle and Matara together. It is in the country total and in no district.",
        "Where the districts do not add up to the printed total, the total is withheld and the districts are kept.",
        "An empty cell in the source is kept as no value, not as zero.",
    ], checks)  # fmt: skip


# --- Land documents -----------------------------------------------------------------------------


def land(ctx: Context) -> Out:
    """Monthly documents by land registry. Kept as a table: registry areas are not districts."""
    files = ctx.files("registrar-general", LAND)
    rows: list[dict[str, Any]] = []
    pictures, notes, off = [], [], []
    for name, held in sorted(files.items()):
        month = name.removesuffix(".pdf")
        pages = read_pdf_words(ctx, LAND, month)
        if not pages:
            pictures.append(month)
            continue
        first = pages[min(pages)]
        got = 0
        total: list[str] = []
        for line in first:
            text = re.sub(r"(?<=[A-Za-z])-", " -", text_of(line))
            m = re.fullmatch(r"(\d\d?) ([A-Za-z][A-Za-z ]*?)((?: (?:\d[\d,]*|-))*)", text)
            t = re.match(r"(?:Total|TOTAL)((?: \d[\d,]*)+)$", text)
            if t:
                total = t[1].split()
            if not m:
                continue
            cells = m[3].split()
            got += 1
            values = [None if c == "-" else int(c.replace(",", "")) for c in cells]
            full = len(values) == 4
            rows.append({
                "period": month, "registry_as_printed": m[2], "cells_as_printed": m[3].strip(),
                "received_regular": values[0] if full else None, "received_one_day": values[1] if full else None,
                "done_regular": values[2] if full else None, "done_one_day": values[3] if full else None,
                "status": "read" if full else "blank" if not values else "columns_unclear",
                "dataset_id": LAND, "snapshot_sha256": held.sha256, "source_locator": f"{name}, p. 1",
                "verification": "machine_extracted",
            })  # fmt: skip
        if total and len(total) == 4:
            for i, column in enumerate(("received_regular", "received_one_day", "done_regular", "done_one_day")):  # fmt: skip
                have = sum(r[column] or 0 for r in rows if r["period"] == month)
                if have != int(total[i].replace(",", "")):
                    off.append(f"{month} {column}: {total[i]} printed, {have:,} read")
        notes.append(f"{month} {got}")
    table = pd.DataFrame(rows)
    table.to_parquet(ctx.out_dir / LAND / "monthly.parquet", index=False)
    counts = table.status.value_counts().to_dict()
    return Out(LAND, pd.DataFrame(), [
        f"{len(table):,} registry months in `monthly.parquet`: " + ", ".join(f"{v:,} {k}" for k, v in counts.items()) + ". Registry areas are not districts, so there are no observations by place.",
        "**Not fit for comparing months or places yet.** A blank means the office sent nothing, not that nothing was registered.",
        "Registries read by month: " + ", ".join(notes) + ".",
        f"Months that are pictures, not read: {', '.join(pictures) or 'none'}.",
        "The word for the last two columns is 'registered / copies issued', so the figures may mix two services.",
    ], [("columns add up to the printed totals", not off, f"{len(off)} columns differ: " + "; ".join(off[:12]) if off else "all months with a printed total")])  # fmt: skip


# --- Climate, soil ------------------------------------------------------------------------------


def climate(ctx: Context) -> Out:
    files = ctx.files("worldbank", CLIMATE)
    frames: list[pd.DataFrame] = []
    table: dict[tuple[str, str, str, str], float] = {}
    runs = [("1995-2014", "historical"), *((p, s) for s in SCENARIOS for p in FUTURES)]
    for variable, indicator in zip(CLIMATE_VARIABLES, ("projected_temperature", "projected_rainfall"), strict=True):  # fmt: skip
        for period, scenario in runs:
            start, end = period.split("-")
            for part in ("median", "p10", "p90"):
                held = files[f"{variable}-{scenario}-{period}-{part}.json"]
                (stamp, value), = json.loads(held.path.read_text())["data"]["LKA"].items()  # fmt: skip
                if not stamp.startswith(start):
                    raise ValueError(f"{held.path.name}: answer is for {stamp}")
                table[variable, scenario, period, part] = value
                out = Emitter(Hierarchy(["LK"], {}, {}), specs=SPECS)
                # Periods have no form for twenty years: the middle year stands for them.
                out.add(
                    Layer(CLIMATE, [held], "grid-25km", held.path.name), indicator, np.array([value]),
                    period=str(int(start) + 10), start=f"{start}-01-01", end=f"{end}-12-31",
                    time_support="interval_mean", collection_method="model", how="value as published",
                    first=1, breakdown={"scenario": scenario, "estimate": part, "years": period},
                )  # fmt: skip
                frames += out.frames
    ordered = all(table[v, s, p, "p10"] <= table[v, s, p, "median"] <= table[v, s, p, "p90"] for v, s, p, _ in table)  # fmt: skip
    now = table["tas", "historical", "1995-2014", "median"]
    late = {s: table["tas", s, "2080-2099", "median"] - now for s in SCENARIOS}
    rain = {s: 100 * (table["pr", s, "2080-2099", "median"] / table["pr", "historical", "1995-2014", "median"] - 1) for s in SCENARIOS}  # fmt: skip
    return Out(CLIMATE, pd.concat(frames), [
        "**Projections, not facts.** Never show one scenario alone, or a value without its range.",
        "Change by 2080 to 2099 against the models' own 1995 to 2014: temperature " + ", ".join(f"{s} {v:+.1f}" for s, v in late.items()) + " degrees; rain " + ", ".join(f"{s} {v:+.0f}%" for s, v in rain.items()) + ".",
        "The country only. The service gave no answer for provinces, and the grid is too coarse (about 25 km) for smaller places.",
        "`period` is the middle of the twenty years; the full span is in `time_start`, `time_end` and `years`.",
    ], [("low, middle and high in order", ordered, f"{len(table)} values")])  # fmt: skip


def soil(ctx: Context) -> Out:
    files = ctx.files("isric", SOIL)
    em = Emitter(ctx.hierarchy, specs=SPECS)
    scale = {"phh2o": 10, "soc": 10, "clay": 10, "sand": 10, "nitrogen": 100}
    thick = {"0-5cm": 5, "5-15cm": 10, "15-30cm": 15}
    checks, notes = [], []
    for variable in SOILS:
        held = [files[f"{variable}-{d}.tif"] for d in DEPTHS]
        bands, profile = [], {}
        for h in held:
            with rasterio.open(h.path) as src:
                band = src.read(1).astype("float32")
                empty = src.nodata if src.nodata is not None else 0
                bands.append(
                    np.where((band == empty) | (band <= 0), np.nan, band / scale[variable])
                )
                profile = {**src.profile, "dtype": "float32", "nodata": None, "count": 1}
        mixed = sum(b * thick[d] for b, d in zip(bands, DEPTHS, strict=True)) / 30
        reducer = zonal.Moments(len(ctx.zones), valid=lambda a: np.isfinite(a) & (a > 0))
        with rasterio.MemoryFile() as memory:
            with memory.open(**profile) as target:
                target.write(np.nan_to_num(mixed, nan=-1).astype("float32"), 1)
            with memory.open() as src:
                zonal.walk([src], ctx.zones, reducer, upsample=5, block=512)
        values = _mean(ctx, reducer)
        em.add(
            Layer(SOIL, held, "grid-250m", f"{variable}, 0-30 cm"), f"soilgrids_{variable}", values,
            period="2020", start="2020-01-01", end="2020-12-31", time_support="snapshot",
            collection_method="model", how="mean over GN divisions, three depths weighted by thickness",
        )  # fmt: skip
        national = _national(ctx, values)
        spread = values[[i for i, g in enumerate(ctx.hierarchy.ids) if len(g) == 4]]
        notes.append(f"{variable}: Sri Lanka {national:.1f}, districts {np.nanmin(spread):.1f} to {np.nanmax(spread):.1f}")  # fmt: skip
        limits = {"phh2o": (4, 9), "soc": (2, 100), "clay": (5, 70), "sand": (10, 90), "nitrogen": (0.2, 10)}[variable]  # fmt: skip
        checks.append((f"{variable}: national mean is a possible value", limits[0] < national < limits[1], f"{national:.2f}, expected {limits}"))  # fmt: skip
        checks.append((f"{variable}: every district has a value", not np.isnan(spread).any(), f"{int(np.isnan(values).sum()):,} of {len(values):,} places have none: the model leaves out towns and water"))  # fmt: skip
    notes += _against_local(ctx, pd.concat(em.frames))
    return Out(SOIL, pd.concat(em.frames), [
        *notes,
        "**A world model with few Sri Lankan samples.** For most uses the Sri Lankan soil maps we already hold are the better choice.",
        "The period 2020 is the release of the model (version 2.0), not a year of measurement.",
    ], checks)  # fmt: skip


def _against_local(ctx: Context, frame: pd.DataFrame) -> list[str]:
    """Rank agreement with the national soil maps, by district."""
    path = ctx.out_dir.parent / "landscape" / "observations.parquet"
    if not path.exists():
        return ["Not compared with the Sri Lankan soil maps: that build is not here."]
    wanted = {"soilgrids_phh2o": "soil_ph", "soilgrids_clay": "soil_clay", "soilgrids_sand": "soil_sand", "soilgrids_soc": "soil_organic_carbon"}  # fmt: skip
    old: Any = pd.read_parquet(path, columns=["indicator_id", "geography_id", "value"])
    old = old[old.indicator_id.isin(wanted.values()) & old.geography_id.str.fullmatch(r"LK\d\d")]
    said = []
    for new, local in wanted.items():
        ours: Any = frame[frame.indicator_id == new].set_index("geography_id").value
        theirs = old[old.indicator_id == local].groupby("geography_id").value.mean()
        both: Any = pd.DataFrame({"a": ours, "b": theirs}).dropna()
        if len(both) > 5:
            said.append(f"{new} and our Sri Lankan map ({local}): rank agreement {both.a.corr(both.b, method='spearman'):.2f} over {len(both)} districts")  # fmt: skip
    return said or ["The Sri Lankan soil maps have no district values to compare with."]


# --- Points, tracks and lists -------------------------------------------------------------------


def quakes(ctx: Context) -> Out:
    held = ctx.files("figshare", QUAKES)["earthquakes.csv"]
    raw: Any = pd.read_csv(held.path, skipinitialspace=True)
    raw.columns = [c.strip().lstrip("#").strip() or "number" for c in raw.columns]
    table = raw.rename(columns={"date_time_UTC": "time_utc", "lon_E": "longitude", "lat_N": "latitude", "depth": "depth_km", "ML": "magnitude"})  # fmt: skip
    table = table.assign(snapshot_sha256=held.sha256, dataset_id=QUAKES, verification="machine_extracted")  # fmt: skip
    outside = _write_points(ctx, QUAKES, table, {})
    good = table.latitude.between(4, 11).all() and table.longitude.between(78, 84).all()
    return Out(QUAKES, pd.DataFrame(), [
        f"{len(table)} earthquakes from {table.time_utc.min()[:10]} to {table.time_utc.max()[:10]}, magnitude {table.magnitude.min():.1f} to {table.magnitude.max():.1f}; {outside} outside the island's divisions. In `points.parquet`.",
        "**Not a hazard map.** One short study found mostly tiny events that nobody feels; a longer study would find others.",
    ], [("all points near Sri Lanka", bool(good), f"{len(table)} rows")])  # fmt: skip


def heat(ctx: Context) -> Out:
    held = ctx.files("zenodo", HEAT)
    cells = gpd.read_file(held["heat_stress_indicators.shp"].path.parent / "heat_stress_indicators.shp") if (held["heat_stress_indicators.shp"].path.parent / "heat_stress_indicators.dbf").exists() else _shape(ctx, held)  # fmt: skip
    cells = cells.to_crs("EPSG:4326")
    cells.to_parquet(ctx.out_dir / HEAT / "cells.parquet", index=False)
    columns = [c for c in cells.columns if c != "geometry"]
    box = [round(float(v), 2) for v in cells.total_bounds]
    return Out(HEAT, pd.DataFrame(), [
        f"{len(cells):,} cells of 500 m in `cells.parquet`, box {box}. Columns: {', '.join(columns)}.",
        "One city, one heatwave in 2020, from a weather model. Kept as a map layer; no figures by place.",
    ], [("cells lie in or near Colombo", 79.6 < box[0] < box[2] < 80.4 and 6.5 < box[1] < box[3] < 7.4, str(box))])  # fmt: skip


def _shape(ctx: Context, held: dict[str, Any]) -> gpd.GeoDataFrame:
    """A shapefile whose parts were stored in different snapshot folders."""
    import shutil
    import tempfile

    with tempfile.TemporaryDirectory(dir=ctx.out_dir / HEAT) as folder:
        for name, h in held.items():
            shutil.copy(h.path, Path(folder) / name)
        return gpd.read_file(Path(folder) / "heat_stress_indicators.shp")


NEAR_KM = 300


def storms(ctx: Context) -> Out:
    held = ctx.files("zenodo", STORMS)["tracks.csv"]
    keep = []
    rows = 0
    for part in pd.read_csv(held.path, chunksize=500_000):
        rows += len(part)
        east = (part.x - 80.7) * 111.32 * np.cos(np.radians(7.8))
        north = (part.y - 7.8) * 110.6
        part = part.assign(distance_km=np.hypot(east, north).round())
        keep.append(part[part.distance_km <= NEAR_KM + 200])
    near: Any = pd.concat(keep)
    close = near.groupby("track_id").distance_km.min()
    chosen = close[close <= NEAR_KM].index
    near = near[near.track_id.isin(chosen)].assign(snapshot_sha256=held.sha256, dataset_id=STORMS)
    near.to_parquet(ctx.out_dir / STORMS / "tracks.parquet", index=False)
    first = near.groupby("track_id").year.min()
    decades = (first // 10 * 10).value_counts().sort_index()
    return Out(STORMS, pd.DataFrame(), [
        f"{len(chosen):,} systems passed within {NEAR_KM} km of the centre of the island, {near.year.min()} to {near.year.max()}; hourly positions within {NEAR_KM + 200} km in `tracks.parquet` ({len(near):,} rows of {rows:,}).",
        "Systems by decade: " + ", ".join(f"{k}s {v}" for k, v in decades.items()) + ". Before satellites (about 1979) the record is weaker, so an apparent trend may not be real.",
        "Found by a program in weather-model history. Most are weak lows, not storms. For cyclones use the official storm tracks we hold.",
        "Categories are numbers in the source; their meaning is not in the file, so check the paper before using them.",
    ], [("the file covers 1940 to 2025", bool(near.year.min() <= 1941 and near.year.max() >= 2024), f"{near.year.min()} to {near.year.max()}")])  # fmt: skip


def yield_errors(ctx: Context) -> Out:
    held = ctx.files("zenodo", YIELD_ERRORS)["yield_standard_errors.csv"]
    names = vt.district_names(ctx.catalog)
    table: Any = pd.read_csv(held.path)
    unknown = sorted(set(table.district) - set(names))
    table = table[~table.district.isin(unknown)]
    table = table.assign(place=table.district.map(names))
    seasons = table.groupby(["season", "year"])
    values: dict[str, dict[str, float]] = {}
    for (season, year), part in seasons:
        # The deposit names Maha by the year of its harvest: "Maha 2015" is 2014/15.
        period = f"{year - 1}/{year % 100:02d}-maha" if season == "Maha" else f"{year}-yala"
        values[period] = dict(zip(part.place, part.se_kg_ha.astype(float), strict=True))
    frames = _emit(YIELD_ERRORS, held, "paddy_yield_standard_error", values, "yield_standard_errors.csv", collection_method="sample_survey", data_nature="survey_estimate", time_support="interval_mean")  # fmt: skip
    share = (100 * table.se_kg_ha / table.yield_kg_ha - table.pct_se).abs().max()
    agree = _against_panel(ctx, table)
    return Out(YIELD_ERRORS, pd.concat(frames), [
        f"{len(table)} errors in {len(values)} seasons. Half are below {table.pct_se.median():.1f}% of the yield; the largest is {table.pct_se.max():.0f}%.",
        "The deposit left out errors above 25% of the yield, so the least certain districts are missing.",
        f"Names not placed: {unknown or 'none'}.",
        *agree,
    ], [("one error per district and season", not table.duplicated(["season", "year", "district"]).any(), f"{len(table)} rows"),
        ("the percentages follow from the figures", bool(share < 0.05), f"largest difference {share:.3f} points")])  # fmt: skip


def _against_panel(ctx: Context, table: pd.DataFrame) -> list[str]:
    """Which year does 'Maha 2015' mean? The yields themselves decide."""
    path = ctx.out_dir.parent / "research-panels" / "paddy-district-panel-1979-2026" / "observations.parquet"  # fmt: skip
    if not path.exists():
        return ["Season years not tested: the paddy panel is not here."]
    held: Any = pd.read_parquet(path)
    held = held[
        held.indicator_id.str.contains("yield") & held.geography_id.str.fullmatch(r"LK\d\d")
    ]
    known = held.groupby(["geography_id", "period"]).value.max()
    said = []
    for label, shift in (("harvest year", -1), ("sowing year", 0)):
        gaps = []
        maha: Any = table[table.season == "Maha"]
        for r in maha.to_dict("records"):
            first = int(r["year"]) + shift
            at = (r["place"], f"{first}/{(first + 1) % 100:02d}-maha")
            if at in known.index:
                gaps.append(abs(known[at] / float(r["yield_kg_ha"]) - 1))
        if gaps:
            said.append(f"{label}: {np.median(gaps):.1%} away from the paddy panel in the middle case, {len(gaps)} yields")  # fmt: skip
    return ["Test of what 'Maha 2015' means. " + "; ".join(said) + "."]


def starter_kit(ctx: Context) -> Out:
    held = ctx.files("zenodo", STARTER)["LKA.zip"]
    names = [i for i in zipfile.ZipFile(held.path).infolist() if not i.is_dir()]
    pd.DataFrame({"file": [i.filename for i in names], "bytes": [i.file_size for i in names]}).to_parquet(ctx.out_dir / STARTER / "contents.parquet", index=False)  # fmt: skip
    folders: dict[str, int] = {}
    for i in names:
        key = "/".join(i.filename.split("/")[:-1])
        folders[key] = folders.get(key, 0) + 1
    return Out(STARTER, pd.DataFrame(), [
        f"Held, not built: {len(names)} files. Folders: " + ", ".join(f"{k} ({v})" for k, v in sorted(folders.items())) + ".",
    ], [("the archive opens", zipfile.ZipFile(held.path).testzip() is None, f"{len(names)} files")])  # fmt: skip


def inscriptions(ctx: Context) -> Out:
    held = ctx.files("zenodo", INSCRIPTIONS)["inscriptions.xlsx"]
    sheet = openpyxl.load_workbook(held.path).worksheets[0]
    rows = [r[:4] for r in sheet.iter_rows(values_only=True) if r[0] and re.fullmatch(r"IN\d+", str(r[0]))]  # fmt: skip
    table = pd.DataFrame(rows, columns=["inscription_id", "object_id", "description", "publications"]).astype("string")  # fmt: skip
    table.to_parquet(ctx.out_dir / INSCRIPTIONS / "inscriptions.parquet", index=False)
    return Out(INSCRIPTIONS, pd.DataFrame(), [
        f"{len(table)} inscriptions in `inscriptions.parquet`. **No coordinates**, so they cannot go on a map yet. The site name is often part of the title.",
    ], [("one row per inscription number", not table.inscription_id.duplicated().any(), f"{len(table)} rows")])  # fmt: skip


BUILDERS: dict[str, Callable[[Context], Out]] = {
    VITAL: vt.vital,
    JOBS: jobs,
    POVERTY: poverty,
    FOREST: forest,
    MONUMENTS: monuments,
    EXPRESSWAYS: expressways,
    LAND: land,
    CLIMATE: climate,
    SOIL: soil,
    YIELD_ERRORS: yield_errors,
    QUAKES: quakes,
    HEAT: heat,
    STORMS: storms,
    INSCRIPTIONS: inscriptions,
    STARTER: starter_kit,
}


def build(
    *,
    raw_root: Path,
    catalog_root: Path,
    spine_dir: Path,
    out_dir: Path,
    only: Iterable[str] = (),
    builders: dict[str, Callable[[Context], Out]] = BUILDERS,
    needs_zones: frozenset[str] = NEEDS_ZONES,
    model_only: frozenset[str] = MODEL_ONLY,
) -> list[tuple[Out, list[str]]]:
    """``out_dir`` also holds ``words/`` (PDFs), ``cells/`` (old Excel) and ``transcriptions/``."""
    chosen = list(only) or list(builders)
    zones: Any = None
    hierarchy = Hierarchy([], {}, {})
    if needs_zones & set(chosen):
        zones = load_zones(spine_dir)
        hierarchy = Hierarchy.from_spine(zones, spine_dir)
    ctx = Context([raw_root.parent], catalog_root, zones, hierarchy, out_dir, out_dir)
    done = []
    for name in chosen:
        folder = out_dir / name
        folder.mkdir(parents=True, exist_ok=True)
        table = folder / "observations.parquet"
        table.unlink(missing_ok=True)  # an earlier build may hold values that are now withheld
        out = builders[name](ctx)
        errors = check_frame(out.frame) if len(out.frame) else []
        if len(out.frame):
            frame = out.frame
            if name in model_only:
                frame = frame.assign(preferred=False, preferred_reason="Model output; not a fact about the place.")  # fmt: skip
            frame = frame.assign(breakdown=[json.dumps(b) if isinstance(b, dict) else None for b in frame["breakdown"]])  # fmt: skip
            frame.to_parquet(table, index=False)
        (folder / "qa.md").write_text(qa(out, errors), encoding="utf-8")
        done.append((out, errors))
    return done


def write_indicators(catalog_root: Path) -> None:
    for spec in SPECS.values():
        text = indicator_yaml(spec).replace("docs/methods/landscape.md", METHOD)
        (catalog_root / "indicators" / f"{spec.id}.yaml").write_text(text, encoding="utf-8")
