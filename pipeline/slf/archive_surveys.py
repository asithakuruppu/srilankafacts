"""Household surveys from the statistics department's archive: incomes, labour, health, children.

Private build. Method: ``docs/methods/archive-tables.md``. Used by ``slf.archive_tables``.
"""

from __future__ import annotations

import csv
import re
from collections.abc import Iterable
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

from slf import vital_tables as vt
from slf.archive_tables_files import CHILDREN, FARMS, HEALTH, INCOME, LABOUR
from slf.new_sources import read_words
from slf.official_series import emit, layer_of
from slf.research_layers import Context, Out, _spec
from slf.sector_tables import text_of
from slf.spatial.layers import IndicatorSpec

NAN = float("nan")
Rows = dict[str, list[float]]
MATCHES = ("geographies", "name-matches", "archive-tables.csv")
SURVEY: dict[str, Any] = {"collection_method": "sample_survey", "data_nature": "survey_estimate", "time_support": "observed_around"}  # fmt: skip
_INCOME: dict[str, Any] = {"topic": ("economy", "poverty"), "universe": "households"}
_LABOUR: dict[str, Any] = {"topic": ("labour",), "aggregation": "none"}
_RUPEES = "Rupees of the survey year: adjust for prices before comparing years. 1990/91 and 1995/96 leave out the north and east."
_AGES = "Until 2013 the survey counts people aged 10 and over, from 2014 aged 15 and over (`ages`): do not join the two into one line."
_SPECS: list[IndicatorSpec] = [
    _spec("hies_household_income", "Household income a month", INCOME, "currency", "rupees a month", 0, f"Average (`mean`) and middle (`median`) household income a month, from the household income survey. {_RUPEES}", **_INCOME),
    _spec("hies_income_per_person", "Income per person a month", INCOME, "currency", "rupees a month", 0, f"Household income divided by the people in the household, average a month. {_RUPEES}", **_INCOME),
    _spec("hies_income_gini", "Income inequality (Gini)", INCOME, "index", "index", 2, "How unequal household incomes are inside the district, from 0 (all equal) to 1.", **_INCOME, aggregation="none", higher_is="worse"),
    _spec("hies_household_spending", "Household spending a month", INCOME, "currency", "rupees a month", 0, f"Average household spending a month: all, food and drink, and other. {_RUPEES}", **_INCOME),
    _spec("hies_poverty_headcount", "People below the poverty line, 2009/10", INCOME, "ratio", "percent", 1, "Share of people below the official poverty line of that time. The line was changed later: do not compare with 2019.", topic=("poverty",), universe="population", higher_is="worse"),
    _spec("hies_poverty_gap", "Poverty gap, 2009/10", INCOME, "index", "percent", 1, "How far below the poverty line people are on average, as a percent of the line, counting others as zero.", topic=("poverty",), universe="population", higher_is="worse", aggregation="none"),
    _spec("hies_welfare_households", "Households on food stamps, Janasaviya or Samurdhi, 1995/96", INCOME, "ratio", "percent", 1, "Share of households that received food stamps, Janasaviya or Samurdhi.", topic=("social_protection",), universe="households"),
    _spec("hies_households_with", "Households owning a phone, appliance or vehicle, 2009/10", INCOME, "ratio", "percent", 1, "Share of households that own the item (`item`).", topic=("housing",), universe="households"),
    _spec("hies_housing_conditions", "Drinking water, toilets, lighting and cooking fuel, 2009/10", INCOME, "ratio", "percent", 1, "Share of households with each kind of water, toilet, lighting or cooking fuel (`feature`).", topic=("housing",), universe="households"),
    _spec("lfs_series_population", "People of working age in the labour survey", LABOUR, "count", "persons", 0, f"Household population the labour survey covers, estimated. {_AGES}", **_LABOUR, universe="persons"),
    _spec("lfs_series_labour_force", "Labour force over time", LABOUR, "count", "persons", 0, f"People working or looking for work, estimated from a sample. {_AGES}", **_LABOUR, universe="persons"),
    _spec("lfs_series_employed", "Employed people over time", LABOUR, "count", "persons", 0, f"People with work, estimated from a sample. {_AGES}", **_LABOUR, universe="employed_population"),
    _spec("lfs_series_unemployed", "Unemployed people over time", LABOUR, "count", "persons", 0, f"People without work who look for it, estimated from a sample. Small districts are very uncertain. {_AGES}", **_LABOUR, universe="labour_force", higher_is="worse"),
    _spec("lfs_series_participation_rate", "Labour force participation over time", LABOUR, "ratio", "percent", 1, f"Labour force as a percent of the people covered. {_AGES}", topic=("labour",), universe="persons"),
    _spec("lfs_series_unemployment_rate", "Unemployment rate over time", LABOUR, "ratio", "percent", 1, f"Unemployed people as a percent of the labour force. Small districts are very uncertain. {_AGES}", topic=("labour",), universe="labour_force", higher_is="worse"),
    _spec("lfs_series_employed_by_sector", "Employed people by sector over time", LABOUR, "count", "persons", 0, f"People employed in farming, industry and services, estimated from a sample. {_AGES}", **_LABOUR, universe="employed_population"),
    _spec("dhs06_households_with", "Household conditions, 2006/07", HEALTH, "ratio", "percent", 1, "Share of households with the item (`item`): electricity, water-sealed toilet, phones and appliances. Provisional.", topic=("housing",), universe="households"),
    _spec("dhs06_household_size", "People per household, 2006/07", HEALTH, "mean", "persons", 1, "Average household size. Provisional.", topic=("population",), universe="households"),
    _spec("dhs06_low_birth_weight", "Low birth weight, 2006/07", HEALTH, "ratio", "percent", 1, "Children under five with a health record who weighed under 2.5 kg at birth. Provisional.", topic=("health",), universe="children_under_5", higher_is="worse"),
    _spec("dhs06_contraception", "Contraceptive use, 2006/07", HEALTH, "ratio", "percent", 1, "Married women aged 15 to 49 using any method, or a modern method (`method`). Provisional.", topic=("health",), universe="married_women_15_49"),
    _spec("dhs06_sample_households", "Households interviewed, 2006/07", HEALTH, "count", "households", 0, "Households interviewed in the district: how much the survey rests on.", topic=("health",), universe="households"),
    _spec("child_activity_2009", "Children by activity, 2009", CHILDREN, "count", "children", 0, "Children aged 5 to 17: all, working and in child labour. The country only; district figures rest on few children.", topic=("labour",), universe="children_5_17", aggregation="none"),
    _spec("farm_household_population", "People in farming households, 1988/89", FARMS, "count", "persons", 0, "People living in households with farming activity, estimated from a sample. The north and most of the east were not covered.", topic=("agriculture",), universe="farm_households"),
]  # fmt: skip
SPECS = {s.id: s for s in _SPECS}


# --- Reading rows -------------------------------------------------------------------------------


def district_names(catalog: Path) -> dict[str, str]:
    with catalog.joinpath(*MATCHES).open(encoding="utf-8") as f:
        own = {r["source_label"]: r["geography_id"] for r in csv.DictReader(f)}
    return {**vt.district_names(catalog), **own}


def cell(word: str) -> float | None:
    """A number; NaN if the cell is starred or damaged; None if the word is not a cell."""
    if word in ("*", "**", "#VALUE!"):
        return NAN
    word = word.strip("'\".,:;\u2018\u2019*\u2022\u00b7_")
    if re.fullmatch(r"\d+(,\d{3})*(\.\d+)?|\d+\.\d+|\.\d+", word):
        return float(word.replace(",", ""))
    if re.fullmatch(r"\d[\d.]*-", word):
        return cell(word[:-1])
    if word in ("-", "\u2013"):
        return 0.0
    return NAN if any(c.isdigit() for c in word) else None


@lru_cache(maxsize=64)
def _names_pattern(names: tuple[str, ...]) -> re.Pattern[str]:
    ends = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
    return re.compile(rf"(?<![A-Za-z\d])({ends})(?![A-Za-z\d])")


def rows_in(
    text: str, names: dict[str, str], width: int, loose: bool = False
) -> list[tuple[str, list[float]]]:
    """Every "name then exactly ``width`` cells" in a line; two tables may stand side by side.

    ``loose`` also takes a row with more cells, for a table with a chart to its right.
    """
    pattern = _names_pattern(tuple(names))
    found = []
    for m in pattern.finditer(text):
        cells: list[float] = []
        for word in text[m.end() :].split():
            value = cell(word)
            if value is None:
                if any(c.isalpha() for c in word):
                    break
                continue  # a speck of dirt on the scan
            cells.append(value)
        if len(cells) == width or (loose and len(cells) > width):
            found.append((names[m[1]], cells[:width]))
    return found


def table(lines: Iterable[Any], names: dict[str, str], width: int, loose: bool = False) -> Rows:
    rows: Rows = {}
    for line in lines:
        for place, cells in rows_in(text_of(line), names, width, loose):
            rows.setdefault(place, cells)
    return rows


def pages_of(ctx: Context, dataset: str, stem: str) -> dict[int, list[Any]]:
    path = ctx.held_dir / "words" / dataset / f"{stem}.tsv"
    if not path.exists():
        raise FileNotFoundError(f"{path}: run scripts/pdf_words.swift first")
    return read_words(path)


def plain_text(ctx: Context, dataset: str, stem: str) -> str:
    """Words in the order of the PDF's own text, which keeps sentences in columns together."""
    path = ctx.held_dir / "words" / dataset / f"{stem}.tsv"
    return " ".join(x.split("\t", 4)[4] for x in path.read_text(encoding="utf-8").splitlines())


def column(rows: Rows, i: int) -> dict[str, float]:
    return {g: v[i] for g, v in rows.items()}


def _emit(dataset: str, held: Any, indicator: str, values: dict[str, dict[str, float]], where: str, breakdown: dict[str, str] | None = None, **kw: Any) -> list[pd.DataFrame]:  # fmt: skip
    return emit(layer_of(dataset, held), indicator, values, where, breakdown, specs=SPECS, **{**SURVEY, **kw})  # fmt: skip


# --- Household income and expenditure survey ----------------------------------------------------

# Survey years cross two calendar years: the first stands for both, the dates cover both.
SPANS = {"1990": ("1990-01-01", "1991-12-31"), "1995": ("1995-01-01", "1996-12-31"), "2009": ("2009-01-01", "2010-12-31")}  # fmt: skip
_SOUTH = ["LK", "LK11", "LK12", "LK13", "LK21", "LK22", "LK23", "LK31", "LK32", "LK33", "LK61", "LK62", "LK71", "LK72", "LK81", "LK82", "LK91", "LK92"]  # fmt: skip
COVERED = {
    "1990": _SOUTH,
    "1995": _SOUTH,
    "2009": [*_SOUTH, "LK41", "LK43", "LK51", "LK52", "LK53"],
}
# (file, period, page, cells per row, [(column, indicator, breakdown)])
INCOME_TABLES: tuple[tuple[str, str, int, int, list[tuple[int, str, dict[str, str] | None]]], ...] = (
    ("hies-1990-91", "1990", 28, 6, [(0, "hies_household_income", {"measure": "mean"}), (1, "hies_income_per_person", None), (2, "hies_household_income", {"measure": "median"}), (5, "hies_income_gini", None)]),
    ("hies-1990-91", "1990", 33, 7, [(2, "hies_household_spending", {"kind": "all"}), (3, "hies_household_spending", {"kind": "food"}), (5, "hies_household_spending", {"kind": "other"})]),
    ("hies-1995-96", "1995", 19, 5, [(0, "hies_household_income", {"measure": "mean"}), (1, "hies_income_per_person", None), (2, "hies_household_income", {"measure": "median"}), (4, "hies_income_gini", None)]),
    ("hies-1995-96", "1995", 28, 4, [(0, "hies_welfare_households", None)]),
    ("hies-1995-96", "1995", 33, 5, [(0, "hies_household_spending", {"kind": "all"}), (1, "hies_household_spending", {"kind": "food"}), (3, "hies_household_spending", {"kind": "other"})]),
    ("hies-2009-10", "2009", 30, 2, [(0, "hies_household_income", {"measure": "mean"}), (1, "hies_household_income", {"measure": "median"})]),
    ("hies-2009-10", "2009", 33, 3, [(0, "hies_income_gini", None)]),
    ("hies-2009-10", "2009", 34, 2, [(0, "hies_income_per_person", None)]),
    ("hies-2009-10", "2009", 39, 5, [(0, "hies_household_spending", {"kind": "all"}), (1, "hies_household_spending", {"kind": "food"}), (3, "hies_household_spending", {"kind": "other"})]),
    ("hies-2009-10", "2009", 58, 2, [(0, "hies_poverty_headcount", None)]),
    ("hies-2009-10", "2009", 59, 2, [(0, "hies_poverty_gap", None)]),
    ("hies-2009-10", "2009", 104, 5, [(4, "hies_households_with", {"item": "no_phone"})]),
    ("hies-2009-10", "2009", 105, 5, [(i, "hies_households_with", {"item": n}) for i, n in enumerate(("radio", "television", "dvd_player", "computer"))]),
    ("hies-2009-10", "2009", 106, 6, [(i, "hies_households_with", {"item": n}) for i, n in enumerate(("sewing_machine", "washing_machine", "refrigerator", "cooker", "electric_fan"))]),
    ("hies-2009-10", "2009", 107, 6, [(i, "hies_households_with", {"item": n}) for i, n in enumerate(("bicycle", "motorcycle", "three_wheeler", "car_or_van", "bus_or_lorry", "no_vehicle"))]),
    ("hies-2009-10", "2009", 111, 3, [(1, "hies_housing_conditions", {"feature": "safe_drinking_water"})]),
    ("hies-2009-10", "2009", 114, 5, [(i, "hies_housing_conditions", {"feature": n}) for i, n in ((1, "own_toilet"), (4, "no_toilet"))]),
    ("hies-2009-10", "2009", 116, 4, [(i, "hies_housing_conditions", {"feature": n}) for i, n in ((1, "electric_light"), (2, "kerosene_light"), (3, "solar_light"))]),
    ("hies-2009-10", "2009", 117, 5, [(i, "hies_housing_conditions", {"feature": n}) for i, n in ((1, "cooks_with_firewood"), (2, "cooks_with_gas"), (3, "cooks_with_kerosene"))]),
)  # fmt: skip
WHOLES = {(111, 3): (1, 2), (114, 5): (1, 2, 3, 4), (116, 4): (1, 2, 3), (117, 5): (1, 2, 3, 4), (104, 5): (1, 2, 3, 4)}  # fmt: skip


def incomes(ctx: Context) -> Out:
    files = ctx.files("dcs", INCOME)
    names = district_names(ctx.catalog)
    held_pages: dict[str, dict[int, list[Any]]] = {}
    frames: list[pd.DataFrame] = []
    checks: list[tuple[str, bool, str]] = []
    missing, dropped = [], []
    means: dict[str, dict[str, float]] = {}
    for stem, period, page, width, wanted in INCOME_TABLES:
        pages = held_pages.setdefault(stem, pages_of(ctx, INCOME, stem))
        rows = table(pages[page], names, width)
        expected = len(COVERED[period])
        where = f"{stem}.pdf p. {page}"
        if len(rows) != expected:
            absent = set(COVERED[period]) - set(rows)
            missing.append(f"{where}: {len(rows)} of {expected} rows ({', '.join(sorted(absent)) or '?'} not readable)")  # fmt: skip
        spending = [i for i, name, _ in wanted if name == "hies_household_spending"]
        if spending:
            total, food, other = spending
            wrong = [
                g
                for g, v in rows.items()
                if not abs(v[total] - v[food] - v[other]) <= max(2, 0.0005 * v[total])
            ]
            for g in wrong:
                rows[g] = [NAN] * width
            dropped += [f"{where} {g}" for g in wrong]
            checks.append((f"{where}: spending = food + other", not wrong, f"{len(rows) - len(wrong)} rows agree"))  # fmt: skip
        if (page, width) in WHOLES and period == "2009":
            wrong = [g for g, v in rows.items() if abs(sum(v[i] for i in WHOLES[page, width]) - 100) > 0.45]  # fmt: skip
            checks.append((f"{where}: shares add up to 100", not wrong, f"{len(rows)} rows, off: {wrong or 'none'}"))  # fmt: skip
        start, end = SPANS[period]
        for i, indicator, part in wanted:
            values = column(rows, i)
            if indicator == "hies_household_income" and part == {"measure": "mean"}:
                means[period] = values
            frames += _emit(INCOME, files[f"{stem}.pdf"], indicator, {period: values}, f"p. {page}", part, start=start, end=end)  # fmt: skip
    frame = pd.concat(frames)
    middle = frame[(frame.indicator_id == "hies_household_income")].assign(m=lambda d: [b["measure"] for b in d.breakdown])  # fmt: skip
    both = middle.pivot_table(index=["period", "geography_id"], columns="m", values="value").dropna()  # fmt: skip
    checks.append(("the middle income is below the average everywhere", bool((both["median"] < both["mean"]).all()), f"{len(both)} pairs"))  # fmt: skip
    head: Any = frame[(frame.indicator_id == "hies_poverty_headcount") & (frame.geography_id != "LK")].set_index("geography_id").value  # fmt: skip
    checks.append(("2009/10 poverty: the report names Batticaloa 20.3 highest and Vavuniya 2.3 lowest", head.idxmax() == "LK51" and head.max() == 20.3 and head.idxmin() == "LK43", f"{head.idxmax()} {head.max()}, {head.idxmin()} {head.min()}"))  # fmt: skip
    return Out(INCOME, frame, [
        "**Rupees are not adjusted for prices.** Mean household income in the country: " + ", ".join(f"{SPANS[p][0][:4]}/{SPANS[p][1][2:4]} Rs. {v['LK']:,.0f}" for p, v in means.items()) + ".",
        "**1990/91 and 1995/96 cover 17 districts**, without the north and east; 2009/10 covers 22, without Mannar, Mullaitivu and Kilinochchi. The country figure means something different each time.",
        "`period` is the first year of the survey (1990, 1995, 2009); `time_start` and `time_end` cover both calendar years.",
        "Rows that could not be read from the old scans: " + ("; ".join(missing) or "none") + ".",
        "Rows withheld because the parts do not add up: " + ("; ".join(dropped) or "none") + ".",
        "Held, not built: calories, age and education tables of 1990/91 (badly scanned), 2005 (no district results in the report) and the 2012/13 preliminary report (its only table by district is the sample).",
    ], checks)  # fmt: skip


# --- Labour force survey ------------------------------------------------------------------------

HEADING = re.compile(r"(?i)^table\s*(\d+)\s?([AB]?)\s*[:\-\u2013]")
SEXES = {"": "all", "A": "male", "B": "female"}
SECTORS = ("agriculture", "industry", "services")


def by_heading(pages: dict[int, list[Any]], names: dict[str, str], widths: dict[str, int]) -> dict[str, tuple[int, Rows]]:  # fmt: skip
    """Rows of the numbered tables of the statistical appendix, e.g. 12, 12A, 12B."""
    out: dict[str, tuple[int, Rows]] = {}
    at = ""
    for page, lines in pages.items():
        for line in lines:
            text = text_of(line)
            m = HEADING.match(text)
            if m:
                at = m[1] + m[2].upper()
            if m and m[1] in widths and "district" not in text.lower() and "population" not in text.lower():  # fmt: skip
                at = ""  # the same number is used earlier in the report for another table
            number = re.sub(r"\D", "", at)
            if number in widths:
                for place, cells in rows_in(text, names, widths[number]):
                    out.setdefault(at, (page, {}))[1].setdefault(place, cells)
    return {k: v for k, v in out.items() if len(v[1]) >= 17}


def labour(ctx: Context) -> Out:
    files = ctx.files("dcs", LABOUR)
    names = district_names(ctx.catalog)
    frames: list[pd.DataFrame] = []
    checks: list[tuple[str, bool, str]] = []
    national: dict[str, float] = {}
    starred = 0
    for year in ("2006", "2008", "2009", "2011", "2014", "2020", "2021", "2022", "2023"):
        held = files[f"lfs-{year}.pdf"]
        found = by_heading(pages_of(ctx, LABOUR, f"lfs-{year}"), names, {"12": 8, "13": 8})
        ages = "15+" if int(year) >= 2014 else "10+"
        said, ok = [], "12" in found
        for key, (page, rows) in sorted(found.items()):
            sex = SEXES[key.lstrip("0123456789")]
            total = rows.get("LK")
            districts = {g: v for g, v in rows.items() if g != "LK"}
            part = {"ages": ages, "sex": sex}
            where = f"Table {key}, p. {page}"
            check = (0, 1, 3, 7) if key.startswith("12") else (0, 2, 4, 6)
            sums = {i: sum(v[i] for v in districts.values()) for i in check}
            off = [i for i in check if total and abs(sums[i] - total[i]) > len(districts)]
            open_ = [i for i in check if sums[i] != sums[i]]
            if key.startswith("12"):
                bad = [g for g, v in rows.items() if abs(100 * v[1] / v[0] - v[2]) > 0.06 or abs(v[1] + v[7] - v[0]) > 2]  # fmt: skip
                for name, i in (("population", 0), ("labour_force", 1), ("participation_rate", 2), ("employed", 3), ("unemployed", 5), ("unemployment_rate", 6)):  # fmt: skip
                    values = {g: NAN if g in bad else v[i] for g, v in rows.items()}
                    starred += sum(v != v for v in values.values())
                    frames += _emit(LABOUR, held, f"lfs_series_{name}", {year: values}, where, part)
                if sex == "all":
                    national[year] = total[6] if total else NAN
            else:
                bad = [g for g, v in rows.items() if abs(v[2] + v[4] + v[6] - v[0]) > 2]
                for i, sector in enumerate(SECTORS):
                    values = {g: NAN if g in bad else v[2 + 2 * i] for g, v in rows.items()}
                    frames += _emit(LABOUR, held, "lfs_series_employed_by_sector", {year: values}, where, {**part, "sector": sector})  # fmt: skip
            ok = ok and not off and not bad
            said.append(f"{key}: {len(districts)} districts" + (f", columns off {off}" if off else "") + (f", {len(open_)} columns not testable (starred cells)" if open_ else "") + (f", rows not adding up {bad}" if bad else ""))  # fmt: skip
        checks.append((f"{year}: districts add up to the country, rows add up", ok, "; ".join(said)))  # fmt: skip
    frames += _older_labour(ctx, files, names, national, checks)
    frame = pd.concat(frames)
    return Out(LABOUR, frame, [
        "Unemployment in the country, percent: " + ", ".join(f"{y} {v}" for y, v in sorted(national.items())) + ".",
        "**Two breaks in the series.** Ages change from 10 and over to 15 and over in 2014. The north joins in 2004 and from 2011; 2006 has 17 districts, 2008 and 2009 add the east.",
        "**Small districts jump from year to year by chance.** The reports print a warning about it. Where they print a star instead of a number, there is no value here: "
        f"{starred} cells.",
        "Years 2012 and 2013 give only rates in text tables; 2002 and 2004 give the labour force. 2005, 2007, 2010 and 2015 to 2019 have no report in the archive with these tables. 2024 is in `labour-force-survey`.",
    ], checks)  # fmt: skip


def _older_labour(ctx: Context, files: dict[str, Any], names: dict[str, str], national: dict[str, float], checks: list[tuple[str, bool, str]]) -> list[pd.DataFrame]:  # fmt: skip
    """2002, 2004, 2012 and 2013: tables inside the text of the report."""
    frames: list[pd.DataFrame] = []

    def put(year: str, page: int, width: int, wanted: list[tuple[int, str, str]], places: int, only: str = "", loose: bool = False) -> Rows:  # fmt: skip
        rows = table(pages_of(ctx, LABOUR, f"lfs-{year}")[page], names, width, loose)
        if only:
            rows = {g: v for g, v in rows.items() if g != only}
        for i, name, sex in wanted:
            frames.extend(_emit(LABOUR, files[f"lfs-{year}.pdf"], f"lfs_series_{name}", {year: column(rows, i)}, f"p. {page}", {"ages": "10+", "sex": sex}))  # fmt: skip
        checks.append((f"{year}, p. {page}: all districts read", len(rows) == places, f"{len(rows)} of {places} rows"))  # fmt: skip
        return rows

    force = put("2002", 8, 2, [(0, "labour_force", "all"), (1, "participation_rate", "all")], 18)
    parts = put("2002", 9, 4, [(0, "labour_force", "male"), (1, "participation_rate", "male"), (2, "labour_force", "female"), (3, "participation_rate", "female")], 18)  # fmt: skip
    both = [g for g in force if g in parts and abs(force[g][0] - parts[g][0] - parts[g][2]) > 2]
    checks.append(("2002: men and women add up", not both, f"differ: {both or 'none'}"))
    rates = put("2002", 29, 3, [(0, "unemployment_rate", "all"), (1, "unemployment_rate", "male"), (2, "unemployment_rate", "female")], 18)  # fmt: skip
    national["2002"] = rates["LK"][0]
    rows = put("2004", 7, 3, [(0, "population", "all"), (1, "labour_force", "all"), (2, "participation_rate", "all")], 26)  # fmt: skip
    share = [g for g, v in rows.items() if g not in ("LK44", "LK45") and abs(100 * v[1] / v[0] - v[2]) > 0.06]  # fmt: skip
    checks.append(("2004: rates follow from the counts", not share, f"differ: {share or 'none'}"))
    for year in ("2012", "2013"):
        put(year, 26, 3, [(0, "participation_rate", "all"), (1, "participation_rate", "male"), (2, "participation_rate", "female")], 26, loose=True)  # fmt: skip
        put(year, 36, 1, [(0, "unemployment_rate", "all")], 25, only="LK")
    return frames


# --- Demographic and Health Survey 2006/07 ------------------------------------------------------

PERCENT = r"(\d+(?:\.\d+)?)"
HEALTH_FACTS: tuple[tuple[str, dict[str, str] | None, str], ...] = (
    ("dhs06_sample_households", None, r"households interviewed: ([\d,]+)"),
    ("dhs06_household_size", None, rf"Average household size is {PERCENT} persons"),
    ("dhs06_households_with", {"item": "electricity"}, rf"{PERCENT} percents? (?:of )?(?:the )?households in [A-Z][A-Za-z\- ]+?(?: \d)? have (?:\d )?electricity"),
    ("dhs06_households_with", {"item": "water_sealed_toilet"}, rf"Water seal {PERCENT} ?%"),
    ("dhs06_households_with", {"item": "television"}, rf"Television {PERCENT}"),
    ("dhs06_households_with", {"item": "radio"}, rf"Radio {PERCENT}"),
    ("dhs06_households_with", {"item": "refrigerator"}, rf"Refrigerator {PERCENT}"),
    ("dhs06_households_with", {"item": "mobile_phone"}, rf"Mobile phones {PERCENT}"),
    ("dhs06_households_with", {"item": "land_phone"}, rf"Land phones {PERCENT}"),
    ("dhs06_low_birth_weight", None, rf"{PERCENT} percent of children have low birth weights?"),
    ("dhs06_contraception", {"method": "any"}, rf"Any method [\d,]+ {PERCENT}"),
    ("dhs06_contraception", {"method": "modern"}, rf"Any modern method [\d,]+ {PERCENT}"),
)  # fmt: skip


def health(ctx: Context) -> Out:
    files = ctx.files("dcs", HEALTH)
    names = district_names(ctx.catalog)
    values: dict[int, dict[str, float]] = {i: {} for i in range(len(HEALTH_FACTS))}
    wrong_name, odd = [], []
    for name in sorted(files):
        stem = name.removesuffix(".pdf")
        if stem == "ratnapura-second":
            continue
        text = plain_text(ctx, HEALTH, stem)
        lined = "\n".join(text_of(x) for v in pages_of(ctx, HEALTH, stem).values() for x in v)
        m = re.search(r"([A-Z][A-Za-z\- ]+?) District Bulletin", text)
        place = names.get(stem.replace("-", " ").title())
        if not m or place is None or names.get(m[1].split("2006/07")[-1].strip().replace("-", " ").title()) != place:  # fmt: skip
            wrong_name.append(f"{stem}: {m[1] if m else 'no title'}")
        if place is None:
            continue
        for i, (_, _, pattern) in enumerate(HEALTH_FACTS):
            hit = re.search(pattern, lined if "method" in pattern else text)
            if hit:
                values[i][place] = float(hit[1].replace(",", ""))
        used = re.search(rf"Not using \** ?[\d,]+ {PERCENT}", lined)
        any_use = values[10].get(place, NAN)
        if used and abs(float(used[1]) + any_use - 100) > 0.15:
            odd.append(f"{stem}: {any_use} using, {used[1]} not")
        if values[11].get(place, 0) > any_use:
            odd.append(f"{stem}: more modern than any")
    frames: list[pd.DataFrame] = []
    gaps = []
    places = {g for v in values.values() for g in v}
    for i, (indicator, part, _) in enumerate(HEALTH_FACTS):
        lost = sorted(places - set(values[i]))
        if lost:
            gaps.append(f"{indicator} {'/'.join((part or {}).values())}: {', '.join(lost)}")
        for place, value in values[i].items():
            stem = next(n for n in files if names.get(n.removesuffix(".pdf").replace("-", " ").title()) == place)  # fmt: skip
            kw = {"start": "2006-01-01", "end": "2007-12-31"}
            frames += _emit(HEALTH, files[stem], indicator, {"2006": {place: value}}, "district bulletin", part, **kw)  # fmt: skip
    interviewed = sum(values[0].values())
    return Out(HEALTH, pd.concat(frames), [
        f"{len(places)} districts, {interviewed:,.0f} households interviewed in them. **Provisional figures**, many rounded to whole numbers in the source.",
        "The Northern Province was not surveyed. The archive has no Gampaha bulletin and lists Ratnapura twice.",
        "Not stated in the bulletin, or not read: " + ("; ".join(gaps) or "nothing") + ".",
        "The 2016 survey is in `dhs-2016`. Compare the two only after checking that the questions match.",
    ], [
        ("each file is the bulletin of the district in its name", not wrong_name, "; ".join(wrong_name) or f"{len(places)} files"),
        ("contraception: users and non-users add up", not odd, "; ".join(odd) or "all districts that print both"),
    ])  # fmt: skip


# --- Child activity 2009, farm households 1988/89 -----------------------------------------------


def children(ctx: Context) -> Out:
    held = ctx.files("dcs", CHILDREN)["report-2009.pdf"]
    rows = table(pages_of(ctx, CHILDREN, "report-2009")[132], district_names(ctx.catalog), 4)
    total = rows["LK"]
    frames: list[pd.DataFrame] = []
    for i, kind in ((0, "all"), (1, "working"), (3, "child_labour")):
        frames += _emit(CHILDREN, held, "child_activity_2009", {"2009": {"LK": total[i]}}, "Table B19, PDF p. 132", {"activity": kind})  # fmt: skip
    gaps = [total[i] - sum(v[i] for g, v in rows.items() if g != "LK") for i in range(4)]
    return Out(CHILDREN, pd.concat(frames), [
        "**The country only, on purpose.** District counts of child labour rest on very few children. They stay in the raw file until a specialist has advised.",
        "The Northern Province is not in the table.",
    ], [("20 districts add up to the country in all four columns", len(rows) == 21 and max(map(abs, gaps)) <= 10, f"{len(rows) - 1} districts, gaps {[round(g) for g in gaps]}")])  # fmt: skip


def farms(ctx: Context) -> Out:
    """Only the total, men and women: here every row carries its own proof."""
    held = ctx.files("dcs", FARMS)["report-1988-89.pdf"]
    names = {k.upper(): v for k, v in district_names(ctx.catalog).items()}
    good: dict[str, list[float]] = {}
    bad = []
    for line in pages_of(ctx, FARMS, "report-1988-89")[54]:
        text = text_of(line).replace("*", "")
        for name in sorted(names, key=len, reverse=True):
            m = re.match(rf"{re.escape(name)}\b", text)
            if not m:
                continue
            counts = [float(x) for x in re.findall(r"\b\d{5,7}\b", text[m.end() :])[:3]]
            if len(counts) == 3 and counts[0] == counts[1] + counts[2]:
                good.setdefault(names[name], counts)
            else:
                bad.append(name.title())
            break
    frames: list[pd.DataFrame] = []
    for i, sex in enumerate(("all", "male", "female")):
        frames += _emit(FARMS, held, "farm_household_population", {"1988": column(good, i)}, "Table 2, PDF p. 54", {"sex": sex}, start="1988-01-01", end="1989-12-31")  # fmt: skip
    return Out(FARMS, pd.concat(frames), [
        f"{len(good)} places where men and women add up to the printed total. Withheld because the scan is damaged: {', '.join(bad) or 'none'}.",
        "The rest of the report (about 28 tables) is held, not built: the text of the scan is too damaged to trust without reading by eye.",
        "The survey left out the north and, in the east, all but Ampara.",
    ], [("every value kept is proved by its row", len(good) >= 12, f"{len(good)} rows")])  # fmt: skip
