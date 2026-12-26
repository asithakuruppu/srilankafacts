"""Sixth December 2026 source scan: survey archive, weekly diseases, schools, industry and others.

Private build. Household surveys are in ``archive_surveys``. Method: ``docs/methods/archive-tables.md``.
"""

from __future__ import annotations

import datetime as dt
import io
import os
import re
import zipfile
from collections import defaultdict
from collections.abc import Callable, Iterable
from itertools import pairwise
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

from slf import archive_surveys as surveys
from slf import district_tables
from slf.archive_surveys import NAN, column, district_names, pages_of, rows_in, table
from slf.archive_tables_files import (
    CHILDREN,
    CHINA,
    DISEASES,
    DRIVERS,
    ELEPHANTS,
    FARMS,
    HEALTH,
    INCOME,
    INDUSTRY,
    KARAINAGAR,
    LABOUR,
    LEGAL,
    MARRIAGES,
    PENSIONS,
    SCHOOLS,
    SPICES,
    WATER_RISK,
)
from slf.new_sources import _write_points
from slf.official_series import emit, layer_of
from slf.recorded_tables import adds_up
from slf.research_layers import Context, Out, _national, _spec
from slf.sector_tables import text_of
from slf.spatial import zonal
from slf.spatial.build import Emitter, Hierarchy, Layer
from slf.spatial.layers import IndicatorSpec, indicator_yaml

METHOD = "docs/methods/archive-tables.md"
_INDUSTRY: dict[str, Any] = {"topic": ("economy",), "universe": "manufacturing_establishments"}
_NOT_TREND = "From a sample survey of factories with 5 or more workers. **Do not read as a trend:** the yearly figures jump in ways that look like changes in the survey."
_SCHOOL: dict[str, Any] = {"topic": ("education",)}
_OLD_POPULATION = "Values above 100 come from poor population estimates, mostly in the north and east during the war."
_SPECS: list[IndicatorSpec] = [
    *surveys.SPECS.values(),
    _spec("notified_disease_cases_weekly", "Notified disease cases by week", DISEASES, "count", "cases", 0, "Cases doctors notified in the week, by disease, 2006 to 2020. Only notified cases: fewer can mean less testing or reporting.", topic=("health",), universe="notified_cases", higher_is="worse"),
    _spec("manufacturing_establishments", "Factories and workshops, 2006 to 2008", INDUSTRY, "count", "establishments", 0, f"Manufacturing establishments. {_NOT_TREND}", **_INDUSTRY),
    _spec("manufacturing_workers", "People working in manufacturing, 2006 to 2008", INDUSTRY, "count", "persons", 0, f"People engaged in manufacturing. {_NOT_TREND}", **_INDUSTRY),
    _spec("manufacturing_value_added", "Manufacturing value added, 2006 to 2008", INDUSTRY, "currency", "rupees", 0, f"Value of output less value of inputs, in rupees of the year. {_NOT_TREND}", **_INDUSTRY),
    _spec("government_schools_by_type", "Government schools by type, 2006 to 2008", SCHOOLS, "count", "schools", 0, "Government schools by the grades they teach (1AB and 1C reach A/L, type 2 reaches O/L, type 3 is primary). Provisional.", **_SCHOOL, universe="government_schools"),
    _spec("government_school_pupils_by_type", "Pupils by type of government school, 2006 to 2008", SCHOOLS, "count", "pupils", 0, "Pupils in government schools by type of school. Provisional.", **_SCHOOL, universe="government_schools"),
    _spec("government_school_teachers_by_training", "Teachers by training, 2006 to 2008", SCHOOLS, "count", "teachers", 0, "Teachers in government schools: graduates, trained teachers and all. Provisional.", **_SCHOOL, universe="government_schools"),
    _spec("private_schools", "Private schools, 2006 to 2008", SCHOOLS, "count", "schools", 0, "Private schools the statistics department counted, with special education schools. International schools are probably not included.", **_SCHOOL, universe="private_schools"),
    _spec("private_school_pupils", "Private school pupils, 2006 to 2008", SCHOOLS, "count", "pupils", 0, "Pupils in the private schools counted.", **_SCHOOL, universe="private_schools"),
    _spec("primary_net_enrolment", "Net enrolment in primary school, 1998 to 2007", SCHOOLS, "ratio", "per 100 children", 1, f"Primary pupils of primary age per 100 children of that age. {_OLD_POPULATION}", **_SCHOOL, universe="primary_age_children"),
    _spec("primary_survival_rate", "Pupils reaching grade 5, 1996 to 2007", SCHOOLS, "ratio", "per 100 pupils", 1, "Pupils reaching grade 5 per 100 starting grade 1, worked out from yearly counts. Values above 100 come from pupils who move or repeat.", **_SCHOOL, universe="primary_pupils"),
    _spec("school_gender_parity", "Girls per 100 boys in school, 1991 to 2007", SCHOOLS, "ratio", "girls per 100 boys", 1, "Girls per 100 boys at primary, junior secondary and secondary level.", **_SCHOOL, universe="school_pupils"),
    _spec("marriages_1993", "Marriages by type, 1993", MARRIAGES, "count", "marriages", 0, "Marriages registered in 1993 under the general, Kandyan and Muslim marriage laws, by district of registration.", topic=("population",), universe="marriages"),
    _spec("elephant_compensation_cases", "Compensation cases for wild elephant attacks", ELEPHANTS, "count", "cases", 0, "Cases paid by the district compensation committees: deaths, injuries and property damage. It counts payments in the year, not all incidents; 2024 deaths include two caused by crocodiles.", topic=("environment", "safety"), universe="compensation_cases", higher_is="worse"),
    _spec("export_crop_area", "Spices and other export crops", SPICES, "count", "hectares", 0, "Estimated land under each crop. An estimate that starts from the 2002 census and adds new planting; the source marks 2014 as provisional.", topic=("agriculture",), universe="export_crops"),
    _spec("legal_aid_clients", "People given legal advice", LEGAL, "count", "clients", 0, "People advised by the Legal Aid Commission in the year, first and repeat visits. The country only; centres are in a table.", topic=("justice",), universe="legal_aid_clients"),
    _spec("pension_payments_monthly", "Government pensions paid in December", PENSIONS, "currency", "rupees", 0, "Pensions paid in the month before deductions, by district where the pension is paid.", topic=("social_protection",), universe="government_pensioners"),
    _spec("pensioners_december", "Government pensioners in December", PENSIONS, "count", "persons", 0, "People drawing a government pension, by district where the pension is paid.", topic=("social_protection",), universe="government_pensioners"),
    _spec("forest_loss_driver_area", "Main cause of forest loss", DRIVERS, "count", "hectares", 0, "Area of the 1 km cells where each cause drove most of the tree cover loss from 2001 to 2025. **Not the area of forest lost:** a cell counts whole even if little was lost in it. From a world model.", topic=("landscape", "forest")),
]  # fmt: skip
SPECS = {s.id: s for s in _SPECS}
MODEL_ONLY = frozenset({DRIVERS})
NEEDS_ZONES = frozenset({DRIVERS, KARAINAGAR})


def _emit(dataset: str, held: Any, indicator: str, values: dict[str, dict[str, float]], where: str, breakdown: dict[str, str] | None = None, **kw: Any) -> list[pd.DataFrame]:  # fmt: skip
    return emit(layer_of(dataset, held), indicator, values, where, breakdown, specs=SPECS, **kw)


# --- Weekly diseases ----------------------------------------------------------------------------

DISEASE_NAMES = {
    "Dengue": "dengue", "Dysentery": "dysentery", "Encephalitis": "encephalitis",
    "Enteric Fever": "enteric_fever", "Food Poisioning": "food_poisoning",
    "Leptospirosis": "leptospirosis", "Typhus Fever": "typhus_fever",
    "Viral Hepatistis": "viral_hepatitis", "Human Rabies": "human_rabies",
    "Chickenpox": "chickenpox", "Meningitis": "meningitis", "Leishmaniasis": "leishmaniasis",
}  # fmt: skip
SKIPPED_WEEKS = ("2015_53", "2016_53")
HEALTH_AREAS = {"NuwaraEliya": "LK23", "Kurunagala": "LK61", "Kalmune": "LK52"}


def week_start(name: str, printed: str) -> dt.date:
    """The Saturday the week began. Weeks of 2016 are dated one week early in the file."""
    day = dt.date.fromisoformat(printed)
    day -= dt.timedelta(days=(day.weekday() - 5) % 7)  # two weeks of 2009 are a day late
    return day + dt.timedelta(days=7) if name.startswith("2016_") else day


def diseases(ctx: Context) -> Out:
    names = {**district_names(ctx.catalog), **HEALTH_AREAS}
    values: dict[tuple[str, int, int, dt.date], dict[str, float]] = {}
    files = ctx.files("smart-research", DISEASES)
    odd, contents = [], {}
    for name, held in sorted(files.items()):
        stem = name.removesuffix("_week.csv")
        raw: Any = pd.read_csv(held.path, dtype=str)
        contents[stem] = raw[[c for c in raw.columns if c in DISEASE_NAMES or c == "Division"]].to_csv()  # fmt: skip
        if stem in SKIPPED_WEEKS:
            continue
        year, week = map(int, stem.split("_"))
        start = week_start(stem, raw.StartDate[0])
        places = raw.Division.map(names)
        if places.isna().any() or len(raw) != 26:
            odd.append(stem)
        for title, disease in DISEASE_NAMES.items():
            if title not in raw:
                continue
            counts: Any = pd.to_numeric(raw[title], errors="coerce")
            by = counts.groupby(places).sum(min_count=1)  # Ampara and Kalmunai are one district
            values[disease, year, week, start] = {str(g): float(v) for g, v in by.items()}
    frames: list[pd.DataFrame] = []
    layers = {n.removesuffix("_week.csv"): layer_of(DISEASES, h) for n, h in files.items()}
    for (disease, year, week, start), by_place in sorted(values.items()):
        ids = sorted(by_place)
        out = Emitter(Hierarchy(ids, {}, {}), specs=SPECS)
        out.add(
            layers[f"{year}_{week}"], "notified_disease_cases_weekly",
            np.array([by_place[g] for g in ids]), period=f"{year}-W{week:02d}",
            start=str(start), end=str(start + dt.timedelta(days=6)), time_support="interval_total",
            collection_method="admin_register", data_nature="administrative_count",
            how="value as copied by the source", first=len(ids), breakdown={"disease": disease},
        )  # fmt: skip
        frames += out.frames
    frame: Any = pd.concat(frames)
    disease_of = pd.Series([b["disease"] for b in frame.breakdown], index=frame.index)
    totals = frame.groupby([disease_of.to_numpy(), frame.period.str[:4].to_numpy()]).value.sum()
    starts = sorted({k[3] for k in values})
    gaps = [str(a + dt.timedelta(days=7)) for a, b in pairwise(starts) if (b - a).days != 7]  # fmt: skip
    same = contents["2015_52"] == contents["2015_53"]
    agree, compared = _against_dengue(ctx, frame[disease_of.to_numpy() == "dengue"])
    peaks: Any = frame.assign(d=disease_of.to_numpy()).sort_values("value").groupby("d").tail(1)
    return Out(DISEASES, frame, [
        f"{len(starts)} weeks from {starts[0]} to {starts[-1]}. Weeks run Saturday to Friday.",
        "**Two repairs.** The source file dates every week of 2016 one week early; they are moved back. The file `2015_53` is a copy of `2015_52`, and `2016_53` then falls on a week that 2017 already covers, so neither is used. Weeks missing as a result: " + (", ".join(gaps) or "none") + ".",
        "Ampara is the sum of the Ampara and Kalmunai health areas, which together make up the district.",
        "Chickenpox, meningitis and leishmaniasis are reported from 2013 on (part of the year).",
        "Cases in 2019: " + ", ".join(f"{d} {totals[d, '2019']:,.0f}" for d in DISEASE_NAMES.values()) + ".",
        "Largest weekly figures, worth checking against the bulletins: " + "; ".join(f"{r['d']} {r['value']:,.0f} ({r['geography_id']}, {r['time_start']})" for r in peaks.to_dict("records")) + ".",
        "Only dengue is compared with another copy. The other diseases were copied by the same program from the same page.",
    ], [
        ("26 health areas in every week", not odd, f"odd: {odd or 'none'}"),
        ("the repeated week is an exact copy", same, "2015_52 and 2015_53"),
        ("dengue equals the weekly panel we hold, 2010 to 2020", agree >= 0.98 * compared > 0, f"{agree:,} of {compared:,} district-weeks identical"),
    ])  # fmt: skip


def _against_dengue(ctx: Context, frame: pd.DataFrame) -> tuple[int, int]:
    path = ctx.out_dir.parent / "research-panels" / "dengue-weekly-panel-2010-2026" / "observations.parquet"  # fmt: skip
    if not path.exists():
        return 0, 0
    old: Any = pd.read_parquet(path, columns=["indicator_id", "geography_id", "time_start", "value"])  # fmt: skip
    old = old[old.indicator_id == "dengue_cases_weekly_first_reported"]
    key = ["geography_id", "time_start"]
    both = frame[[*key, "value"]].merge(old[[*key, "value"]].dropna(), on=key)
    return int((both.value_x == both.value_y).sum()), len(both)


# --- Industry, schools, marriages ---------------------------------------------------------------


def industry(ctx: Context) -> Out:
    files = ctx.files("dcs", INDUSTRY)
    names = district_names(ctx.catalog)
    sizes = {"all": "5_or_more_workers", "large": "25_or_more_workers", "small": "5_to_24_workers"}
    sources = [
        *((y, f"asi-{y}-table-{t}", 1, s) for y in ("2006", "2007") for t, s in ((7, "all"), (8, "large"), (9, "small"))),
        *(("2008", "asi-2008-report", p, s) for p, s in ((42, "all"), (43, "large"), (44, "small"))),
    ]  # fmt: skip
    frames: list[pd.DataFrame] = []
    checks, joint, tables = [], [], {}
    for year, stem, page, size in sources:
        lines = pages_of(ctx, INDUSTRY, stem)[page]
        rows = table([x for x in lines if "&" not in text_of(x)], names, 8)
        # 2008 prints Mannar and Mullaitivu as one row: it counts in the total, in no district.
        together = [rows_in(text_of(x), names, 8) for x in lines if "&" in text_of(x)]
        extra = [r[1] for found in together for r in found]
        if extra:
            joint.append(f"{year} {size}")
        for i in (0, 1, 6):
            gap = rows["LK"][i] - sum(v[i] for g, v in rows.items() if g != "LK") - sum(v[i] for v in extra)  # fmt: skip
            if abs(gap) > max(5, 1e-6 * rows["LK"][i]):
                checks.append((f"{year} {size}, column {i + 1}", False, f"districts differ from the total by {gap:,.0f}"))  # fmt: skip
        checks.append((f"{year}, {sizes[size]}: read", len(rows) + len(extra) >= 20, f"{len(rows) - 1} districts"))  # fmt: skip
        tables[year, size] = rows
        for i, indicator in ((0, "manufacturing_establishments"), (1, "manufacturing_workers"), (6, "manufacturing_value_added")):  # fmt: skip
            frames += _emit(INDUSTRY, files[f"{stem}.pdf"], indicator, {year: column(rows, i)}, f"PDF p. {page}", {"size": sizes[size]}, collection_method="sample_survey", data_nature="survey_estimate")  # fmt: skip
    west = {y: tables[y, "all"]["LK11"][6] / 1e9 for y in ("2006", "2007", "2008")}
    return Out(INDUSTRY, pd.concat(frames), [
        "**Not a trend.** Value added in Colombo, billion rupees: " + ", ".join(f"{y} {v:,.0f}" for y, v in west.items()) + ". A fall like that in one year points to a change in who was surveyed or how answers were scaled up.",
        "Rows printed for Mannar and Mullaitivu together (in the country total, in no district): " + (", ".join(joint) or "none") + ".",
        "No margins of error are printed. Districts missing from a year were not surveyed.",
        "Held, not built: output, inputs, wages and additions to fixed assets.",
    ], checks)  # fmt: skip


SCHOOL_PAGES = {"2006": (25, 29, 45), "2007": (26, 30, 46), "2008": (29, 33, 48)}
TYPES = ("1ab", "1c", "type_2", "type_3")


def schools(ctx: Context) -> Out:
    files = ctx.files("dcs", SCHOOLS)
    names = district_names(ctx.catalog)
    frames: list[pd.DataFrame] = []
    checks: list[tuple[str, bool, str]] = []
    unread: list[str] = []
    damaged: list[str] = []
    last: dict[str, Any] = {}  # private schools: the districts the year before

    def test(what: str, rows: dict[str, list[float]], places: int, columns: tuple[int, ...]) -> None:  # fmt: skip
        absent = places - (len(rows) - 1)
        off = [i + 1 for i in columns if "LK" in rows and not abs(sum(v[i] for g, v in rows.items() if g != "LK") - rows["LK"][i]) < 1]  # fmt: skip
        checks.append((what, not absent and not off and "LK" in rows, f"{len(rows) - 1} of {places} districts" + (f"; columns {off} do not add up" if off else "")))  # fmt: skip
        if absent:
            every = {g for g in names.values() if len(g) == 4} if places == 25 else set(last)
            unread.append(f"{what} ({', '.join(sorted(every - set(rows)))})")
        if places == 18:
            last.update(rows)

    for year, (types, teachers, private) in SCHOOL_PAGES.items():
        stem = f"school-census-{year}"
        held = files[f"{stem}.pdf"]
        pages = pages_of(ctx, SCHOOLS, stem)
        rows = table(pages[types], names, 12)
        # Every row prints each type's share of its pupils: a misread figure breaks the shares.
        for place, v in rows.items():
            everyone = sum(v[i] for i in (1, 4, 7, 10))
            if any(abs(100 * v[i] / everyone - v[i + 1]) > 0.06 for i in (1, 4, 7, 10)):
                damaged.append(f"{year} {place}")
                rows[place] = [NAN] * 12
        test(f"{year} schools and pupils by type", rows, 25, (0, 1, 3, 4, 6, 7, 9, 10))
        for i, kind in enumerate(TYPES):
            frames += _emit(SCHOOLS, held, "government_schools_by_type", {year: column(rows, 3 * i)}, f"Table 9, PDF p. {types}", {"type": kind}, time_support="snapshot")  # fmt: skip
            frames += _emit(SCHOOLS, held, "government_school_pupils_by_type", {year: column(rows, 3 * i + 1)}, f"Table 9, PDF p. {types}", {"type": kind}, time_support="snapshot")  # fmt: skip
        rows = table(pages[teachers], names, 6)
        test(f"{year} teachers", rows, 25, (0, 1, 5))
        for i, kind in ((0, "graduate"), (1, "trained"), (5, "all")):
            frames += _emit(SCHOOLS, held, "government_school_teachers_by_training", {year: column(rows, i)}, f"Table 13, PDF p. {teachers}", {"training": kind}, time_support="snapshot")  # fmt: skip
        width, count, pupils = (10, 3, 6) if year == "2006" else (11, 4, 7)
        rows = table(pages[private], names, width)
        test(f"{year} private schools", rows, 18, (count, pupils))
        for i, indicator in ((count, "private_schools"), (pupils, "private_school_pupils")):
            frames += _emit(SCHOOLS, held, indicator, {year: column(rows, i)}, f"Table 28, PDF p. {private}", time_support="snapshot")  # fmt: skip
    held = files["school-census-2008.pdf"]
    pages = pages_of(ctx, SCHOOLS, "school-census-2008")
    high = 0
    for first, indicator in ((68, "primary_net_enrolment"), (72, "primary_survival_rate")):
        for page in (first, first + 1):
            years = _years_on(pages[page])
            rows = table(pages[page], names, 3 * len(years))
            checks.append((f"{indicator}, p. {page}", len(rows) == 26 and len(years) == 5, f"{len(rows) - 1} districts, {years[0]} to {years[-1]}"))  # fmt: skip
            for i, year in enumerate(years):
                for j, sex in enumerate(("male", "female", "all")):
                    by = column(rows, 3 * i + j)
                    high += sum(v > 110 for v in by.values())
                    frames += _emit(SCHOOLS, held, indicator, {year: by}, f"PDF p. {page}", {"sex": sex}, time_support="snapshot", data_nature="modelled_estimate")  # fmt: skip
    for page, level in ((76, "primary"), (77, "junior_secondary"), (78, "secondary")):
        years = _years_on(pages[page])
        rows = table(pages[page], names, len(years))
        checks.append((f"girls per 100 boys, {level}", len(rows) == 26 and len(years) == 16, f"{len(rows) - 1} districts, {len(years)} years"))  # fmt: skip
        for i, year in enumerate(years):
            frames += _emit(SCHOOLS, held, "school_gender_parity", {year: column(rows, i)}, f"PDF p. {page}", {"level": level}, time_support="snapshot")  # fmt: skip
    return Out(SCHOOLS, pd.concat(frames), [
        "All school counts are marked provisional by the source.",
        f"{high} enrolment and survival values are above 110 per 100. That is not possible as a true share: the population or intake figures behind them were wrong. Prefer the country and large districts.",
        "The 2007 report is a scan, and one 2008 row has an empty cell. Rows that could not be read: " + ("; ".join(unread) or "none") + ". Rows withheld because their printed shares do not fit: " + (", ".join(damaged) or "none") + ". One damaged figure leaves its column without a test.",
        "Newer schools, pupils and teachers by district (2018 to 2023) are in the Statistical Abstract datasets. Those count all types together.",
        "Held, not built: medium of instruction, school size, grade one entry, completion and gross enrolment rates.",
    ], checks)  # fmt: skip


def _years_on(lines: list[Any]) -> list[str]:
    for line in lines:
        years = re.findall(r"\b(?:19|20)\d\d\b", re.sub(r".*:.*", "", text_of(line)))
        if len(years) >= 5:
            return years
    raise ValueError("no line of years")


def marriages(ctx: Context) -> Out:
    held = ctx.files("dcs", MARRIAGES)["table-1-8.pdf"]
    rows = table(pages_of(ctx, MARRIAGES, "table-1-8")[1], district_names(ctx.catalog), 4)
    ok, said = adds_up(rows)
    across = [g for g, v in rows.items() if v[0] != sum(v[1:])]
    frames: list[pd.DataFrame] = []
    for i, law in enumerate(("all", "general", "kandyan", "muslim")):
        frames += _emit(MARRIAGES, held, "marriages_1993", {"1993": column(rows, i)}, "Table 1.8", {"law": law})  # fmt: skip
    return Out(MARRIAGES, pd.concat(frames), [
        "Counted where the marriage was registered, not where the couple lived.",
        "The type is the law it was registered under. It is not a count of people by religion or community (rule 12).",
        "Seven more tables (age, and whether married before) are held as pictures, not built. The archive has files for 1993 only; other years are listed without a file.",
    ], [("25 districts add up", ok and len(rows) == 26, said), ("types add up in each row", not across, f"differ: {across or 'none'}")])  # fmt: skip


# --- Elephants, spices, legal aid, pensions -----------------------------------------------------


def elephants(ctx: Context) -> Out:
    """Counts only. Many amounts of 2024 are damaged in the text of the PDF."""
    files = ctx.files("wildlife-department", ELEPHANTS)
    names = district_names(ctx.catalog)
    frames: list[pd.DataFrame] = []
    checks, notes = [], []
    for year, page in (("2023", 28), ("2024", 29)):
        rows: dict[str, list[float]] = {}
        short = []
        for line in pages_of(ctx, ELEPHANTS, f"report-{year}")[page]:
            text = text_of(line)
            for width in (7, 6):
                for place, v in rows_in(text, names, width):
                    if width == 7:
                        rows.setdefault(place, [v[0], v[2], v[4]])
                    elif place not in rows:
                        short.append((place, v))
        # Galle, Ratnapura and Colombo leave cells empty in 2024: placed by hand from the page.
        if year == "2024":
            rows["LK31"], rows["LK91"], rows["LK11"] = [0, 1, 0], [0, 0, 9], [1, 0, 0]
        total = rows.get("LK", [NAN] * 3)
        for i, kind in enumerate(("death", "injury", "property")):
            got = sum(v[i] for g, v in rows.items() if g != "LK")
            checks.append((f"{year} {kind}: districts add up", got == total[i], f"{total[i]:,.0f} printed, districts {got:,.0f}"))  # fmt: skip
            frames += _emit(ELEPHANTS, files[f"report-{year}.pdf"], "elephant_compensation_cases", {year: column(rows, i)}, f"PDF p. {page}", {"kind": kind})  # fmt: skip
        notes.append(f"{year}: {len(rows) - 1} districts, {total[0]:,.0f} deaths, {total[1]:,.0f} injuries, {total[2]:,.0f} property cases.")  # fmt: skip
        if short:
            notes.append(f"{year}: rows with an empty cell: {', '.join(g for g, _ in short)}.")
    return Out(ELEPHANTS, pd.concat(frames), [
        *notes,
        "**Payments, not incidents.** A case is counted when compensation was paid; some damage is never claimed. Two of the 2024 deaths were caused by crocodiles (Colombo and Kalutara).",
        "Rupee amounts are not built: in the 2024 text layer they are garbled.",
        "A district not in the table probably had no case paid. It has no value here, not zero.",
        "The 2024 rows of Colombo, Galle and Ratnapura have empty cells; their counts were placed by eye from the page.",
    ], checks)  # fmt: skip


CROPS_2014 = ("cinnamon", "pepper", "clove", "cardamom", "coffee", "cocoa", "nutmeg", "areca_nut", "betel", "citronella")  # fmt: skip


def spices(ctx: Context) -> Out:
    files = ctx.files("export-agriculture-department", SPICES)
    names = {k: v for k, v in district_names(ctx.catalog).items() if k != "Grand Total"}
    pages = pages_of(ctx, SPICES, "report-2014")
    rows = table(pages[74], names, 14)
    outside = [0.0] * 14
    for line in pages[74]:
        m = rows_in(text_of(line), {"Districts": "outside"}, 14)
        if m:
            outside = m[0][1]
    checks = []
    frames: list[pd.DataFrame] = []
    for i, crop in enumerate((*CROPS_2014, None, "ginger", "turmeric")):
        if crop is None:
            continue
        got = sum(v[i] for g, v in rows.items() if g != "LK") + outside[i]
        gap = rows["LK"][i] - got
        checks.append((f"2014 {crop}", abs(gap) <= 3, f"{rows['LK'][i]:,.0f} ha printed, districts and others {got:,.0f}"))  # fmt: skip
        frames += _emit(SPICES, files["report-2014.pdf"], "export_crop_area", {"2014": column(rows, i)}, "Annexure 1, PDF p. 74", {"crop": crop}, time_support="snapshot", data_nature="modelled_estimate", collection_method="model")  # fmt: skip
    old, said = _spices_2010(ctx, names)
    checks += said
    for crop, by in old.items():
        frames += _emit(SPICES, files["report-2010.pdf"], "export_crop_area", {"2010": by}, "Table 5.6.2.2, PDF p. 56", {"crop": crop}, time_support="snapshot", data_nature="modelled_estimate", collection_method="model")  # fmt: skip
    return Out(SPICES, pd.concat(frames), [
        "**An estimate, not a survey.** Both years start from the 2002 agriculture census and add new planting on record. Land that went out of use is probably missed, so growth from 2010 to 2014 is partly built in.",
        "14 districts are named; the rest are one row, 'other districts', which counts in the country total and in no district.",
        "A blank in the 2010 table is kept as no value, not as zero.",
    ], checks)  # fmt: skip


CROPS_2010 = ("cocoa", "coffee", "cinnamon", "cardamom", "pepper", "clove", "nutmeg", "areca_nut", "betel", "citronella", "total")  # fmt: skip


def _spices_2010(ctx: Context, names: dict[str, str]) -> tuple[dict[str, dict[str, float]], list[tuple[str, bool, str]]]:  # fmt: skip
    """Rows have blanks, so a cell belongs to the column whose full row lies closest to it."""
    path = ctx.held_dir / "words" / SPICES / "report-2010.tsv"
    cells: dict[str, list[tuple[float, float]]] = {}
    heights: dict[float, list[tuple[float, float, str]]] = defaultdict(list)
    for row in path.read_text(encoding="utf-8").splitlines():
        page, left, right, height, word = row.split("\t", 4)
        if page == "56":
            key = next((h for h in heights if abs(h - float(height)) <= 3), float(height))
            heights[key].append((float(left), float(right), word))
    for line in heights.values():
        words = sorted(line)
        label = " ".join(w for _, _, w in words if not re.fullmatch(r"[\d,]+", w))
        place = "outside" if label == "OtherDistricts" else names.get(label)
        numbers = [(float(r), float(w.replace(",", ""))) for _, r, w in words if re.fullmatch(r"[\d,]+", w)]  # fmt: skip
        if place and len(numbers) >= 4:
            cells.setdefault(place, numbers)
    edges = [r for r, _ in cells["LK"]]  # the total row has every column
    out: dict[str, dict[str, float]] = {c: {} for c in CROPS_2010}
    for place, numbers in cells.items():
        for edge, value in numbers:
            at = min(range(len(edges)), key=lambda i: abs(edges[i] - edge))
            out[CROPS_2010[at]][place] = value
    checks = []
    for place in list(cells):
        parts = sum(out[c].get(place, 0) for c in CROPS_2010[:-1])
        if abs(parts - out["total"].get(place, NAN)) > 3:
            checks.append((f"2010 row {place}", False, f"crops {parts:,.0f}, printed {out['total'].get(place, NAN):,.0f}"))  # fmt: skip
    for crop in CROPS_2010:
        by = out[crop]
        got = sum(v for g, v in by.items() if g != "LK")
        checks.append((f"2010 {crop}", abs(got - by["LK"]) <= 5, f"{by['LK']:,.0f} ha printed, rows {got:,.0f}"))  # fmt: skip
    kept = {c: {g: v for g, v in by.items() if g != "outside"} for c, by in out.items() if c != "total"}  # fmt: skip
    return kept, checks


def legal_aid(ctx: Context) -> Out:
    held = ctx.files("legal-aid-commission", LEGAL)["report-2024.pdf"]
    pages = pages_of(ctx, LEGAL, "report-2024")
    rows, total = [], [NAN] * 3
    for page in (21, 22):
        for line in pages[page]:
            text = text_of(line)
            m = re.fullmatch(r"(\d+) ([A-Z][A-Za-z. ]+?) (\d+) (\d+) (\d+)", text)
            t = re.search(r"Total Counselling (\d+) (\d+) (\d+)", text)
            if m:
                rows.append((int(m[1]), m[2], int(m[3]), int(m[4]), int(m[5]), page))
            if t:
                total = [float(t[i]) for i in (1, 2, 3)]
    centres: Any = pd.DataFrame(rows, columns=["number", "centre", "first_visits", "repeat_visits", "total", "page"])  # fmt: skip
    centres = centres.assign(period="2024", dataset_id=LEGAL, snapshot_sha256=held.sha256, verification="machine_extracted")  # fmt: skip
    centres.to_parquet(ctx.out_dir / LEGAL / "centres.parquet", index=False)
    across = centres[centres.first_visits + centres.repeat_visits != centres.total].centre.tolist()
    sums = [int(centres[c].sum()) for c in ("first_visits", "repeat_visits", "total")]
    absent = sorted(set(range(1, int(centres.number.max()) + 1)) - set(centres.number))
    frames: list[pd.DataFrame] = []
    for i, kind in enumerate(("first", "repeat", "all")):
        frames += _emit(LEGAL, held, "legal_aid_clients", {"2024": {"LK": total[i]}}, "Table 1.1.1 (A), PDF p. 22", {"visit": kind})  # fmt: skip
    return Out(LEGAL, pd.concat(frames), [
        f"{len(centres)} centres in `centres.parquet`, by name as printed. **Not by district:** people may use a centre in another district.",
        "Centres are not placed on the map yet: that needs a checked list of locations.",
        f"Rows where first and repeat visits do not add up: {', '.join(across) or 'none'}. Numbers missing from the list: {absent or 'none'}.",
    ], [("centres add up to the printed totals", sums == [int(t) for t in total], f"printed {[int(t) for t in total]}, centres {sums}")])  # fmt: skip


def pensions(ctx: Context) -> Out:
    files = ctx.files("pensions-department", PENSIONS)
    names = {**district_names(ctx.catalog), "Abroad": "outside", "Foreign": "outside"}
    frames: list[pd.DataFrame] = []
    checks, notes = [], []
    for year, page in (("2023", 18), ("2024", 17)):
        lines = pages_of(ctx, PENSIONS, f"report-{year}")[page]
        start = next(i for i, x in enumerate(lines) if text_of(x).startswith("Gampaha"))
        rows = table(lines[start:], names, 4)
        ok, said = adds_up({g: [v[0], round(v[1])] for g, v in rows.items()})
        gap = rows["LK"][1] - sum(v[1] for g, v in rows.items() if g != "LK")
        checks.append((f"{year}: districts and abroad add up", len(rows) == 27 and abs(gap) < 1 and (ok or abs(gap) < 1), f"{len(rows) - 2} districts, {rows['LK'][0]:,.0f} pensioners, Rs. {rows['LK'][1] / 1e9:,.1f} billion; {said}"))  # fmt: skip
        notes.append(f"{year}: {rows['outside'][0]:,.0f} pensioners are paid abroad: in the country total, in no district.")  # fmt: skip
        inside = {g: v for g, v in rows.items() if g != "outside"}
        for i, indicator in ((0, "pensioners_december"), (1, "pension_payments_monthly")):
            when: dict[str, Any] = {
                "start": f"{year}-12-01",
                "end": f"{year}-12-31",
                "period": f"{year}-12",
            }
            frames += _emit(PENSIONS, files[f"report-{year}.pdf"], indicator, {year: column(inside, i)}, f"PDF p. {page}", **when)  # fmt: skip
    return Out(PENSIONS, pd.concat(frames), [
        *notes,
        "Government pensions only, by the district that pays them. Most older people have no such pension.",
        "The district handbooks also count pensioners by division (`government_pensioners`), with other dates and rules.",
    ], checks)  # fmt: skip


# --- Map layers and points ----------------------------------------------------------------------

CAUSES = ("permanent_agriculture", "hard_commodities", "shifting_cultivation", "logging", "wildfire", "settlements_infrastructure", "other_natural")  # fmt: skip


def drivers(ctx: Context) -> Out:
    held = ctx.files("zenodo", DRIVERS)["drivers.tif"]
    lut = np.full(256, len(CAUSES) + 1, dtype=np.int64)
    lut[: len(CAUSES) + 1] = np.arange(len(CAUSES) + 1)
    reducer = zonal.ClassAreas(len(ctx.zones), lut, len(CAUSES) + 2)
    with rasterio.open(held.path) as src:
        empty = src.nodata
        if empty is not None and 0 <= empty < 256:
            lut[int(empty)] = 0
        tags = src.tags()
        zonal.walk([src], ctx.zones, reducer, upsample=20, block=128)
    areas = reducer.table() / 1e4
    em = Emitter(ctx.hierarchy, specs=SPECS)
    said, whole = [], 0.0
    for i, cause in enumerate(CAUSES, start=1):
        values = ctx.hierarchy.total(areas[:, i])
        country = _national(ctx, values)
        whole += country
        said.append((country, cause))
        em.add(
            Layer(DRIVERS, [held], "grid-1km", f"drivers.tif, class {i}"), "forest_loss_driver_area", values,
            period="2025", start="2001-01-01", end="2025-12-31", time_support="interval_total",
            collection_method="model", breakdown={"cause": cause}, how="area of 1 km cells by class",
        )  # fmt: skip
    return Out(DRIVERS, pd.concat(em.frames), [
        "Share of the cells that have a cause: " + ", ".join(f"{c} {100 * v / whole:.1f}%" for v, c in sorted(said, reverse=True)) + ".",
        "**A world model on 1 km cells.** GN divisions are often smaller than a cell: use districts or divisions. In a small area with little loss the cause may be wrong.",
        "It says what caused most of the loss in a cell, not how much forest was lost. For amounts use the yearly tree cover loss we hold.",
        f"`period` is the last year; the map covers 2001 to 2025. File notes: {str(tags)[:150]}.",
    ], [("only the seven causes and 'none' appear", float(areas[:, -1].sum()) == 0, f"{areas[:, -1].sum():,.0f} ha of other codes")])  # fmt: skip


def karainagar(ctx: Context) -> Out:
    held = ctx.files("ukceh", KARAINAGAR)["karainagar.zip"]
    archive = zipfile.ZipFile(held.path)

    def read(name: str) -> Any:
        return pd.read_csv(io.BytesIO(archive.read(f"data/karainagar_{name}.csv")), encoding="utf-8-sig", na_values=["N/A"])  # fmt: skip

    wells = read("k1_to_k36_dug_wells")
    points = pd.DataFrame({"well": wells.Dug_well_number, "latitude": wells.Latitude, "longitude": wells.Longitude, "ground_elevation_m": wells.iloc[:, 3]})  # fmt: skip
    readings = []
    for measure, name, unit in (("water_level", "k1_to_k36_dug_wells_groundwater_level_2019_2024", "m"), ("conductivity", "k1_to_k36_dug_wells_ec_2019_2024", "mS/cm"), ("acidity", "k1_to_k36_dug_wells_ph_2019_2024", "pH")):  # fmt: skip
        long = read(name).melt(id_vars="Date", var_name="well", value_name="value")
        long = long.assign(well=long.well.str.split("_").str[0], measure=measure, unit=unit)
        readings.append(long.assign(value=pd.to_numeric(long.value, errors="coerce")))
    table_ = pd.concat(readings).dropna(subset=["value"])
    table_ = table_.assign(date=pd.to_datetime(table_.Date, format="%d/%m/%Y").dt.strftime("%Y-%m-%d")).drop(columns="Date")  # fmt: skip
    rain = read("asc_rainfall_2019_2024")
    rain = pd.DataFrame({"date": pd.to_datetime(rain.Date, format="%d/%m/%Y").dt.strftime("%Y-%m-%d"), "rain_mm": pd.to_numeric(rain.iloc[:, 1], errors="coerce")}).dropna()  # fmt: skip
    points = points.assign(dataset_id=KARAINAGAR, snapshot_sha256=held.sha256, verification="machine_extracted")  # fmt: skip
    outside = _write_points(ctx, KARAINAGAR, points, {"readings": table_, "rain": rain})
    known = set(table_.well) <= set(points.well)
    salt: Any = table_[table_.measure == "conductivity"].groupby("well").value.median()
    ph: Any = table_[table_.measure == "acidity"].value
    return Out(KARAINAGAR, pd.DataFrame(), [
        f"{len(points)} wells in `points.parquet` ({outside} outside the divisions), {len(table_):,} readings from {table_.date.min()} to {table_.date.max()} in `readings.parquet`, {len(rain):,} days of rain in `rain.parquet`.",
        f"Median conductivity by well runs from {salt.min():.1f} to {salt.max():.1f} mS/cm. Higher means saltier.",
        "**Household wells.** Do not show their exact position: use the division or a rounded place (rule 11). The use and owner type in the source are left out of the table.",
        "One island of a few square kilometres. It says nothing about the rest of Jaffna.",
    ], [("every reading belongs to a known well", known, f"{table_.well.nunique()} wells"), ("acidity is possible", bool(ph.between(4, 11).all()), f"{ph.min():.1f} to {ph.max():.1f}")])  # fmt: skip


def water_risk(ctx: Context) -> Out:
    held = ctx.files("wri", WATER_RISK)["aqueduct-4-0.zip"]
    names = zipfile.ZipFile(held.path).namelist()
    inner = next(n for n in names if ".gdb/" in n)
    root = inner.split(".gdb/")[0] + ".gdb"
    source = f"/vsizip/{os.path.abspath(held.path)}/{root}"
    layers = [str(x) for x in gpd.list_layers(source).name]
    layer = next((x for x in layers if "annual" in x), layers[0])
    basins: Any = gpd.read_file(source, layer=layer, bbox=(79.4, 5.8, 82.0, 9.95))
    basins = basins[basins.gid_0 == "LKA"] if "gid_0" in basins else basins
    keep = [c for c in basins.columns if re.fullmatch(r"(string_id|aq30_id|pfaf_id|gid_1|name_1|area_km2|.+_(raw|score|cat|label))", c)]  # fmt: skip
    basins = basins[[*keep, "geometry"]].to_crs("EPSG:4326")
    basins.to_parquet(ctx.out_dir / WATER_RISK / "basins.parquet", index=False)
    stress = basins.groupby("bws_label").area_km2.sum().sort_values(ascending=False)
    land = float(basins.area_km2.sum())
    return Out(WATER_RISK, pd.DataFrame(), [
        f"{len(basins)} pieces of river basins in `basins.parquet`, {land:,.0f} km² in all, from layer `{layer}`.",
        "Yearly water stress by area: " + ", ".join(f"{k} {100 * v / land:.0f}%" for k, v in stress.items()) + ".",
        "**Too coarse for places.** The world model has only a few basins for the island and does not know village tanks or Mahaweli transfers. Kept as a map layer; no figures by place.",
        "Future scenarios are in the archive too: held, not built.",
    ], [("covers the island", 60_000 < land < 70_000, f"{land:,.0f} km², expected about 65,600")])  # fmt: skip


def chinese_projects(ctx: Context) -> Out:
    held = ctx.files("aiddata", CHINA)["all_combined_global.gpkg.zip"]
    source = f"/vsizip/{os.path.abspath(held.path)}/all_combined_global.gpkg"
    raw = gpd.read_file(source, where="Recipient = 'Sri Lanka'")
    raw = raw.rename(columns={c: re.sub(r"[^a-z0-9]+", "_", c.lower()).strip("_") for c in raw.columns if c != "geometry"})  # fmt: skip
    raw = raw.assign(dataset_id=CHINA, snapshot_sha256=held.sha256)
    raw.to_parquet(ctx.out_dir / CHINA / "projects.parquet", index=False)
    west, south, east, north = raw.total_bounds
    status = raw.status.value_counts()
    precise = raw.osm_precision_list.fillna("none").str.contains("precise").sum()
    return Out(CHINA, pd.DataFrame(), [
        f"{len(raw)} projects with a shape in `projects.parquet`, agreed {raw.commitment_year.min():.0f} to {raw.commitment_year.max():.0f}. Status: " + ", ".join(f"{k} {v}" for k, v in status.items()) + ".",
        f"{precise} are placed precisely; others are drawn as a whole town or district, so do not measure their area.",
        "Only projects AidData could place are here. Titles are AidData's own words: rewrite them neutrally before showing any (rule 12).",
        "Amounts are in 2021 US dollars and mix loans, grants and promises. **Do not add them up.**",
        "Shapes come from OpenStreetMap (ODbL): a published layer built on them must be shared under the same terms.",
    ], [("all shapes lie near Sri Lanka", bool(west > 79 and east < 82.5 and south > 5 and north < 10.5), f"box {west:.2f}, {south:.2f}, {east:.2f}, {north:.2f}")])  # fmt: skip


BUILDERS: dict[str, Callable[[Context], Out]] = {
    DISEASES: diseases,
    INCOME: surveys.incomes,
    LABOUR: surveys.labour,
    SCHOOLS: schools,
    HEALTH: surveys.health,
    INDUSTRY: industry,
    CHILDREN: surveys.children,
    FARMS: surveys.farms,
    MARRIAGES: marriages,
    ELEPHANTS: elephants,
    SPICES: spices,
    LEGAL: legal_aid,
    PENSIONS: pensions,
    DRIVERS: drivers,
    WATER_RISK: water_risk,
    CHINA: chinese_projects,
    KARAINAGAR: karainagar,
}


def build(
    *, raw_root: Path, catalog_root: Path, spine_dir: Path, out_dir: Path, only: Iterable[str] = ()
) -> list[tuple[Out, list[str]]]:
    return district_tables.build(
        raw_root=raw_root, catalog_root=catalog_root, spine_dir=spine_dir, out_dir=out_dir,
        only=only, builders=BUILDERS, needs_zones=NEEDS_ZONES, model_only=MODEL_ONLY,
    )  # fmt: skip


def write_indicators(catalog_root: Path) -> None:
    for spec in SPECS.values():
        text = indicator_yaml(spec).replace("docs/methods/landscape.md", METHOD)
        (catalog_root / "indicators" / f"{spec.id}.yaml").write_text(text, encoding="utf-8")
