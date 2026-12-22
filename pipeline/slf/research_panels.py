# ruff: noqa: E501
"""Four district and province panels deposited on Zenodo by researchers (private build).

- ``dengue-weekly-panel-2010-2026``: weekly dengue cases by district.
- ``paddy-district-panel-1979-2026``: paddy extent, yield and production by district and season.
- ``dengue-leptospirosis-monthly``: monthly dengue and leptospirosis cases by district.
- ``dose-provincial-gdp``: provincial GDP 2013-2020 from the DOSE database.

They are other people's compilations of official figures, so nothing here outranks a table we read
from the official source: the first three are stored with ``preferred`` false. Places join only
through reviewed files in ``catalog/geographies``. Values we do not trust are stored as
``not_available`` or left out, and always listed in the QA report. The deposits are CC BY 4.0 but the
rights in the underlying statistics are unclear, so no dataset has a publication decision.
See ``docs/methods/research-panels.md``.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import zipfile
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from pathlib import Path
from statistics import correlation

from slf.dataset import Row
from slf.snapshot import SnapshotRef, snapshot_url
from slf.stat_tables import (
    Result,
    Snap,
    _row,
    find_snapshot,
    load_matches,
    load_spine_ids,
    write_outputs,
)
from slf.storage import Storage

SOURCE_ID = "zenodo"
DENGUE_ID = "dengue-weekly-panel-2010-2026"
PADDY_ID = "paddy-district-panel-1979-2026"
LEPTO_ID = "dengue-leptospirosis-monthly"
GDP_ID = "dose-provincial-gdp"

MATCH_FILE = ("geographies", "name-matches", "research-panels-districts.csv")
GID_FILE = ("geographies", "codes", "dose-gid1.csv")
DENGUE_ZIP = "sl_dengue_dataset_v1.0.zip"
DENGUE_CSV = "data/sl_dengue_weather_weekly_district.csv"
PADDY_CSV = "dcs_panel.csv"
PADDY_SE_CSV = "yield_standard_errors.csv"
LEPTO_CSV = "data_Case_6.csv"
GDP_CSV = "DOSE_V2.18.csv"

# dataset -> (Zenodo version record, files)
DEPOSITS: dict[str, tuple[int, tuple[str, ...]]] = {
    DENGUE_ID: (25038295, (DENGUE_ZIP,)),
    PADDY_ID: (
        23039720,
        (
            PADDY_CSV,
            PADDY_SE_CSV,
            "panel_vs_dcs_qc.csv",
            "final_gross_net_published.csv",
            "final_gross_to_net.csv",
            "final_gross_to_net_crosscheck.csv",
        ),
    ),
    LEPTO_ID: (22556274, (LEPTO_CSV, "covariate_matrix_Full.csv")),
    GDP_ID: (24525752, (GDP_CSV, "DOSE_V2.18_changes.pdf")),
}
LICENCE_NOTE = (
    "Deposit licence CC BY 4.0 (Zenodo record); rights in the underlying statistics are separate"
)

# In the leptospirosis file every district has the same annual totals in 2015, 2019 and 2021, for
# both diseases: one year of data under three labels. 2015 fits the weekly panel; the others do not.
COPIED_YEARS = (2015, 2019, 2021)
WITHHELD_YEARS = (2019, 2021)

SCHEME_LABELS = ("MAHAWELI", "UDAWALAWE")
PADDY_COLUMNS: tuple[tuple[str, str, str], ...] = (
    # (column, indicator, unit)
    ("sown_extent_ha", "paddy_sown_extent_ha", "hectares"),
    ("harvested_extent_ha", "paddy_harvested_extent_ha", "hectares"),
    ("yield_kg_ha", "paddy_yield_kg_per_ha", "kg per hectare"),
    ("production_t", "paddy_production_tonnes", "tonnes"),
)
SCHEMES = ("major", "minor", "rainfed")
GDP_COLUMNS: tuple[tuple[str, str], ...] = (
    ("grp_lcu", "provincial_gdp_current"),
    ("grp_pc_lcu", "provincial_gdp_per_capita_current"),
    ("ag_grp_pc_lcu", "provincial_gdp_per_capita_agriculture"),
    ("man_grp_pc_lcu", "provincial_gdp_per_capita_industry"),
    ("serv_grp_pc_lcu", "provincial_gdp_per_capita_services"),
)


def snapshot(storage: Storage) -> list[SnapshotRef]:
    """Fetch the deposits into raw/ (never overwrites; identical files are reused)."""
    return [
        snapshot_url(
            storage,
            source=SOURCE_ID,
            dataset=dataset,
            url=f"https://zenodo.org/api/records/{record}/files/{name}/content",
            filename=name,
            licence_note=LICENCE_NOTE,
            timeout=120,
        )
        for dataset, (record, names) in DEPOSITS.items()
        for name in names
    ]


def read_rows(text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(text.removeprefix("\ufeff"))))


def _places(catalog_root: Path, dataset_id: str, spine: Mapping[str, str]) -> dict[str, str]:
    """Source label -> spine id. A target outside the spine stops the build."""
    matches = load_matches(catalog_root, dataset_id, MATCH_FILE)
    missing = sorted({m.geography_id for m in matches.values()} - set(spine))
    if missing:
        raise ValueError(f"{dataset_id}: match targets not in the spine: {missing}")
    return {label: m.geography_id for label, m in matches.items()}


def _value(text: str) -> float | None:
    return float(text) if text.strip() else None


# --- Weekly dengue --------------------------------------------------------------------------


def week_dates(end: dt.date, year: int, week: int, ndcu: bool) -> tuple[dt.date, dt.date]:
    """First and last day of a reporting week.

    WER weeks run Saturday to Friday, the file's ``week_end_date``. NDCU weeks (2025 on) run Monday
    to Sunday and are ISO weeks, as printed in the NDCU reports we hold.
    """
    if ndcu:
        if end.isocalendar()[:2] != (year, week):
            raise ValueError(f"NDCU week {year}-W{week:02d} does not contain {end}")
        return dt.date.fromisocalendar(year, week, 1), dt.date.fromisocalendar(year, week, 7)
    return end - dt.timedelta(days=6), end


def build_dengue(rows: list[dict[str, str]], places: Mapping[str, str], snap: Snap) -> Result:
    res = Result(DENGUE_ID)
    methods: Counter[str] = Counter()
    missing: Counter[str] = Counter()
    for i, r in enumerate(rows, start=2):
        geo = places.get(r["district"])
        year, week, method = int(r["year"]), int(r["week"]), r["dengue_cases_method"]
        if geo is None:
            res.unmatched.append(f"row {i}: {r['district']!r} {year}-W{week:02d}")
            continue
        start, end = week_dates(
            dt.date.fromisoformat(r["week_end_date"]), year, week, method.startswith("NDCU")
        )
        methods[method] += 1
        harmonised = _value(r["dengue_cases"])
        if harmonised is None:
            missing[f"{r['district']} {year}"] += 1
        adjusted = "scaled" in method or method == "interpolated"
        adjusted = adjusted or (harmonised is not None and not harmonised.is_integer())
        flag = " The printed district sum differs from the printed total by over 1%."
        note = f"Method: {method}." + (flag if r["qc_printed_total_mismatch"] == "True" else "")
        cells = (
            ("dengue_cases_weekly_harmonised", "dengue_cases", harmonised, adjusted, "revised"),
            (
                "dengue_cases_weekly_first_reported",
                "cases_first_reported",
                _value(r["cases_first_reported"]),
                False,
                "provisional",
            ),
        )
        for indicator, column, value, modelled, status in cells:
            if value is None and column == "cases_first_reported":
                continue  # counted in the notes
            res.rows.append(
                _row(
                    dataset_id=DENGUE_ID,
                    indicator=indicator,
                    geography_id=geo,
                    period=f"{year}-W{week:02d}",
                    time_start=start,
                    time_end=end,
                    time_support="interval_total",
                    value=value,
                    unit="cases",
                    universe="notified_cases",
                    collection_method="model" if modelled else "admin_register",
                    data_nature="modelled_estimate" if modelled else "administrative_count",
                    snap=snap,
                    locator=f"{DENGUE_ZIP}!{DENGUE_CSV} row {i}, column {column}",
                    note=note,
                    revision_status=status,
                )
            )
    modelled = sum(r["data_nature"] == "modelled_estimate" for r in res.rows)
    blank_first = sum(not r["cases_first_reported"].strip() for r in rows)
    res.notes += [
        "Methods named by the depositor: " + ", ".join(f"{m} {n:,}" for m, n in methods.items()),
        f"{modelled:,} harmonised values are rescaled, spread or interpolated and carry data_nature "
        "modelled_estimate; they can be fractions of a case.",
        f"{sum(missing.values())} harmonised values are missing in the source, stored not_available: "
        + ", ".join(f"{k} ({n} weeks)" for k, n in missing.items()),
        f"{blank_first:,} first-reported values are blank in the source and have no row.",
        "Reports before 2025 use Saturday-Friday weeks and later ones ISO weeks, so week n does not "
        "cover the same days in both. Use time_start and time_end.",
    ]
    res.checks.append(
        (
            "one row per district and week",
            len({(r["district"], r["year"], r["week"]) for r in rows}) == len(rows),
            f"{len(rows):,} rows",
        )
    )
    res.not_ingested.append(
        "Weather, NDVI, climate indices, population and incidence columns: covariates the depositor "
        "derived from other sources, not counts from the surveillance reports."
    )
    return res


# --- Paddy ----------------------------------------------------------------------------------


def paddy_period(season: str, year: int) -> tuple[str, dt.date, dt.date]:
    """The panel labels Maha by harvest year: Maha 2011 is the 2010/11 season."""
    if season == "Maha":
        return (
            f"{year - 1}/{year % 100:02d}-maha",
            dt.date(year - 1, 9, 1),
            dt.date(year, 3, 31),
        )
    if season == "Yala":
        return f"{year}-yala", dt.date(year, 4, 1), dt.date(year, 8, 31)
    raise ValueError(f"unknown season {season!r}")


def build_paddy(
    rows: list[dict[str, str]],
    se_rows: list[dict[str, str]],
    places: Mapping[str, str],
    snap: Snap,
    se_snap: Snap,
) -> Result:
    res = Result(PADDY_ID)
    # The panel splits Kilinochchi over four spellings, each carrying one column. Merge by cell.
    cells: dict[tuple[str, str, int, str], list[tuple[float, int, str]]] = defaultdict(list)
    blank: Counter[str] = Counter()
    unmatched: dict[str, list[int]] = defaultdict(list)
    scheme_seasons: set[tuple[str, int]] = set()
    columns = [c for c, _, _ in PADDY_COLUMNS]
    split_columns = [f"{c}_{s}" for c in columns if c != "production_t" for s in SCHEMES]
    for i, r in enumerate(rows, start=2):
        label, season, year = r["district"], r["season"], int(r["year"])
        geo = places.get(label)
        if geo is None:
            unmatched[label].append(year)
            if label.startswith(SCHEME_LABELS) and r["sown_extent_ha"].strip():
                scheme_seasons.add((season, year))
            continue
        for column in columns + split_columns:
            value = _value(r[column])
            if value is not None:
                cells[(geo, season, year, column)].append((value, i, label))
            elif column in columns:
                blank[f"{column} ({season})"] += 1
    for label, years in sorted(unmatched.items()):
        what = "a paddy scheme area" if label.startswith(SCHEME_LABELS) else "not a district"
        res.unmatched.append(
            f"{label!r}: {len(years)} rows, {min(years)}-{max(years)}; {what}, no spine place"
        )

    # Kilinochchi was part of Jaffna in the early seasons: that Jaffna is a different place.
    split_from = {
        s: min((y for g, ss, y, _ in cells if g == "LK45" and ss == s), default=0)
        for s in ("Maha", "Yala")
    }
    old_jaffna = {k for k in cells if k[0] == "LK41" and k[2] < split_from[k[1]]}
    if old_jaffna:
        res.unmatched.append(
            f"'JAFFNA' before Kilinochchi appears (Maha {split_from['Maha']}, Yala "
            f"{split_from['Yala']}): {len({k[1:3] for k in old_jaffna})} seasons, {len(old_jaffna)} "
            "cells; the older, larger district, not today's LK41"
        )

    info = {c: (ind, unit, None) for c, ind, unit in PADDY_COLUMNS}
    split_info = {
        f"{c}_{s}": (ind, unit, {"irrigation": s})
        for c, ind, unit in PADDY_COLUMNS
        if c != "production_t"
        for s in SCHEMES
    }
    lookup = {**info, **split_info}
    conflicts: list[str] = []
    zero_yield: list[str] = []
    yields: dict[tuple[str, str, int], float] = {}
    for (geo, season, year, column), found in sorted(cells.items()):
        if (geo, season, year, column) in old_jaffna:
            continue
        indicator, unit, breakdown = lookup[column]
        value: float | None = found[0][0]
        _, i, label = found[0]
        if len({v for v, _, _ in found}) > 1:
            conflicts.append(f"{label} {season} {year} {column}: {[v for v, _, _ in found]}")
            value = None
        is_yield = column.startswith("yield")
        if is_yield and value == 0:
            zero_yield.append(f"{label} {season} {year} {column}")
            value = None
        if column == "yield_kg_ha" and value is not None:
            yields[(geo, season, year)] = value
        folded = (season, year) not in scheme_seasons
        note = (
            "No separate Mahaweli 'H' or Uda Walawe rows this season; district figures may include them."
            if folded
            else "Mahaweli 'H' and/or Uda Walawe are listed separately this season, outside the districts."
        )
        res.rows.append(
            _paddy_row(
                indicator, unit, geo, season, year, value, breakdown, snap,
                f"{PADDY_CSV} row {i} ('{label}'), column {column}", note,
            )
        )  # fmt: skip

    apart: list[str] = []
    compared = 0
    for i, r in enumerate(se_rows, start=2):
        geo, year = places.get(r["district"]), int(r["year"])
        if geo is None:
            res.unmatched.append(f"{PADDY_SE_CSV} row {i}: {r['district']!r}")
            continue
        value = float(r["yield_kg_ha"])
        row = _paddy_row(
            "paddy_yield_kg_per_ha", "kg per hectare", geo, r["season"], year, value, None, se_snap,
            f"{PADDY_SE_CSV} row {i}, columns yield_kg_ha and se_kg_ha",
            "Yield with its printed standard error, from the DCS seasonal bulletin.",
        )  # fmt: skip
        row["claim_id"] += ":bulletin"
        row["se"] = float(r["se_kg_ha"])
        res.rows.append(row)
        panel = yields.get((geo, r["season"], year))
        if panel is not None:
            compared += 1
            if abs(panel - value) > 2:
                apart.append(
                    f"{r['district']} {r['season']} {year}: panel {panel:,.0f}, bulletin {value:,.0f}"
                )
    res.checks += [
        (
            "spellings of one district never disagree on a cell",
            not conflicts,
            "; ".join(conflicts[:5]) or "no conflicts",
        ),
    ]
    whole_zero = [z.removesuffix(" yield_kg_ha") for z in zero_yield if z.endswith(" yield_kg_ha")]
    over = [
        f"{found[0][2]} {s} {y} ({h[0][0]:,.0f} harvested, {found[0][0]:,.0f} sown)"
        for (g, s, y, c), found in sorted(cells.items())
        if c == "sown_extent_ha"
        and (h := cells.get((g, s, y, "harvested_extent_ha")))
        and h[0][0] > found[0][0] * 1.001
    ]
    listed = {s: sorted(y for ss, y in scheme_seasons if ss == s) for s in ("Maha", "Yala")}
    res.notes += [
        "SERIES BREAK. Schemes are listed apart from districts in some seasons and not in others, so "
        "district series jump for Hambantota, Kurunegala, Anuradhapura, Moneragala and Ratnapura. "
        + " ".join(
            f"Seasons with separate scheme rows, {s}: {_spans(y)}." for s, y in listed.items()
        ),
        "Blank cells with no row, by spelling of the district: "
        + ", ".join(f"{k} {n}" for k, n in sorted(blank.items())),
        f"Panel and bulletin yields agree within 2 kg/ha in {compared - len(apart)} of {compared} cases. "
        "Both are stored. Apart: " + ("; ".join(apart) or "none"),
        f"Yield printed as 0, stored not_available: {len(zero_yield)}, of which "
        f"{len(zero_yield) - len(whole_zero)} are irrigation splits. Whole districts: "
        + "; ".join(whole_zero),
        f"Harvested above sown, stored as printed ({len(over)}): " + "; ".join(over),
        "Season dates (Maha Sep-Mar, Yala Apr-Aug) are the conventional windows, an assumption.",
    ]
    res.not_ingested.append(
        "panel_vs_dcs_qc.csv and the gross-to-net files: the depositor's own checks and factors."
    )
    return res


def _spans(years: Iterable[int]) -> str:
    out: list[list[int]] = []
    for y in years:
        if out and y == out[-1][1] + 1:
            out[-1][1] = y
        else:
            out.append([y, y])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in out) or "none"


def _paddy_row(
    indicator: str,
    unit: str,
    geo: str,
    season: str,
    year: int,
    value: float | None,
    breakdown: dict[str, str] | None,
    snap: Snap,
    locator: str,
    note: str,
) -> Row:
    period, start, end = paddy_period(season, year)
    is_yield = indicator == "paddy_yield_kg_per_ha"
    row = _row(
        dataset_id=PADDY_ID,
        indicator=indicator,
        geography_id=geo,
        period=period,
        time_start=start,
        time_end=end,
        time_support="interval_mean" if is_yield else "interval_total",
        value=value,
        unit=unit,
        universe="paddy_fields",
        collection_method="sample_survey" if is_yield else "admin_register",
        data_nature="official_estimate",
        snap=snap,
        locator=locator,
        breakdown=breakdown,
        note=note,
    )
    return {**row, "support_type": "area_mean" if is_yield else "area_total", "se": None}


# --- Monthly dengue and leptospirosis ---------------------------------------------------------


def copied_years(rows: list[dict[str, str]], columns: tuple[str, ...]) -> list[tuple[int, ...]]:
    """Groups of years in which every district has the same annual totals in every column."""
    totals: dict[int, Counter[tuple[str, str]]] = defaultdict(Counter)
    for r in rows:
        for c in columns:
            totals[int(r["year"])][(r["district"], c)] += int(r[c])
    groups: dict[frozenset[tuple[tuple[str, str], int]], list[int]] = defaultdict(list)
    for year, t in totals.items():
        groups[frozenset(t.items())].append(year)
    return sorted(tuple(sorted(g)) for g in groups.values() if len(g) > 1)


def build_lepto(
    rows: list[dict[str, str]],
    places: Mapping[str, str],
    snap: Snap,
    weekly: list[dict[str, str]],
) -> Result:
    res = Result(LEPTO_ID)
    columns = (("Dengue", "dengue_cases_monthly"), ("Leptospirosis", "leptospirosis_cases_monthly"))
    groups = copied_years(rows, tuple(c for c, _ in columns))
    held: set[tuple[str, int, int]] = set()
    zeros: Counter[int] = Counter()
    codes_ok = True
    for i, r in enumerate(rows, start=2):
        geo, year, month = places.get(r["district"]), int(r["year"]), int(r["month"])
        if geo is None:
            res.unmatched.append(f"row {i}: {r['district']!r} {year}-{month:02d}")
            continue
        codes_ok = codes_ok and geo == r["pcode"]
        held.add((geo, year, month))
        zeros[year] += r["Leptospirosis"] == "0"
        start = dt.date(year, month, 1)
        end = dt.date(year + month // 12, month % 12 + 1, 1) - dt.timedelta(days=1)
        withheld = year in WITHHELD_YEARS
        note = (
            f"Withheld: the file repeats the 2015 annual totals of every district in {year}."
            if withheld
            else "Monthly count as deposited; how weeks were assigned to months is not documented."
        )
        for column, indicator in columns:
            res.rows.append(
                {
                    **_row(
                        dataset_id=LEPTO_ID,
                        indicator=indicator,
                        geography_id=geo,
                        period=f"{year}-{month:02d}",
                        time_start=start,
                        time_end=end,
                        time_support="interval_total",
                        value=None if withheld else float(r[column]),
                        unit="cases",
                        universe="notified_cases",
                        collection_method="admin_register",
                        data_nature="administrative_count",
                        snap=snap,
                        locator=f"{LEPTO_CSV} row {i}, column {column}",
                        note=note,
                    ),
                    "revision_status": None,
                }
            )
    years = sorted({y for _, y, _ in held})
    gaps: dict[str, list[int]] = defaultdict(list)
    for geo in sorted(set(places.values())):
        for y in years:
            if sum((geo, y, m) in held for m in range(1, 13)) < 12:
                gaps[geo].append(y)
    res.checks += [
        ("the file's own p-codes equal the match file", codes_ok, f"{len(rows):,} rows"),
        (
            "copied years are exactly the known ones",
            groups == [COPIED_YEARS],
            f"groups with identical district totals: {groups}",
        ),
    ]
    res.notes += [
        f"WITHHELD {', '.join(map(str, WITHHELD_YEARS))}: every district has the same annual totals "
        "in 2015, 2019 and 2021 for both diseases, with small shifts between months. The three are one "
        "year's data. 2015 is kept because it fits the weekly panel best (table below).",
        "District-years with no rows in the file: "
        + "; ".join(f"{g} {_spans(y)}" for g, y in gaps.items()),
        "Leptospirosis zeros by year (a zero may be a missing report): "
        + ", ".join(f"{y}: {n}" for y, n in sorted(zeros.items())),
        *compare_monthly(rows, weekly, places),
    ]
    res.not_ingested.append(
        "Climate and vegetation columns and covariate_matrix_Full.csv: covariates, not counts."
    )
    return res


def compare_monthly(
    rows: list[dict[str, str]], weekly: list[dict[str, str]], places: Mapping[str, str]
) -> list[str]:
    """Dengue in the monthly file against the weekly panel, on the district-months both have."""
    panel: Counter[tuple[str, int, int]] = Counter()
    for w in weekly:
        key = (places[w["district"]], int(w["year"]), int(w["month"]))
        panel[key] += float(w["dengue_cases"] or 0)  # type: ignore[assignment]
    pairs: dict[int, list[tuple[float, float]]] = defaultdict(list)
    for r in rows:
        key = (places[r["district"]], int(r["year"]), int(r["month"]))
        if key in panel:
            pairs[key[1]].append((float(r["Dengue"]), panel[key]))
    out = []
    for year, p in sorted(pairs.items()):
        a, b = [x for x, _ in p], [y for _, y in p]
        out.append(
            f"Dengue {year}: monthly file {sum(a):,.0f}, weekly panel {sum(b):,.0f} "
            f"({sum(a) / sum(b):.0%}); correlation over {len(p)} district-months {correlation(a, b):.2f}"
        )
    return out


# --- Provincial GDP ---------------------------------------------------------------------------


def load_gid(catalog_root: Path) -> dict[str, tuple[str, str]]:
    """DOSE region code -> (spine id, region name)."""
    with catalog_root.joinpath(*GID_FILE).open(newline="", encoding="utf-8") as f:
        return {
            r["external_code"]: (r["geography_id"], r["external_name"]) for r in csv.DictReader(f)
        }


def build_gdp(rows: list[dict[str, str]], gid: Mapping[str, tuple[str, str]], snap: Snap) -> Result:
    res = Result(GDP_ID)
    totals: Counter[int] = Counter()
    per_year: Counter[int] = Counter()
    worst = 0.0
    share: dict[int, list[float]] = defaultdict(list)
    for i, r in enumerate(rows, start=2):
        if r["GID_0"] != "LKA":
            continue
        geo, name = gid.get(r["GID_1"], ("", ""))
        if not geo or name != r["region"]:
            res.unmatched.append(f"row {i}: {r['GID_1']} {r['region']!r} {r['year']}")
            continue
        year = int(r["year"])
        per_year[year] += 1
        totals[year] += float(r["grp_lcu"])  # type: ignore[assignment]
        per_head = float(r["grp_pc_lcu"])
        worst = max(worst, abs(float(r["grp_lcu"]) / float(r["pop"]) / per_head - 1))
        share[year].append(
            sum(float(r[f"{s}_grp_pc_lcu"]) for s in ("ag", "man", "serv")) / per_head
        )
        for column, indicator in GDP_COLUMNS:
            total = column == "grp_lcu"
            res.rows.append(
                {
                    **_row(
                        dataset_id=GDP_ID,
                        indicator=indicator,
                        geography_id=geo,
                        period=str(year),
                        time_start=dt.date(year, 1, 1),
                        time_end=dt.date(year, 12, 31),
                        time_support="interval_total",
                        value=_value(r[column]),
                        unit="LKR" if total else "LKR per person",
                        universe="gross_regional_product",
                        collection_method="model",
                        data_nature="official_estimate",
                        snap=snap,
                        locator=f"{GDP_CSV} row {i}, column {column}",
                        note="Current market prices, as compiled by DOSE v2.18.",
                    ),
                    "support_type": "area_total" if total else "area_mean",
                }
            )
    res.checks += [
        (
            "nine provinces in every year",
            bool(per_year) and set(per_year.values()) == {9},
            ", ".join(f"{y}: {n}" for y, n in sorted(per_year.items())),
        ),
        ("GDP / population = GDP per person within 1%", worst < 0.01, f"largest gap {worst:.2%}"),
        (
            "the three sectors never exceed the total",
            all(s <= 1 for v in share.values() for s in v),
            "sector sum as a share of the total: "
            + ", ".join(f"{y} {min(v):.1%}-{max(v):.1%}" for y, v in sorted(share.items())),
        ),
    ]
    res.notes += [
        "Provincial sum, LKR billion: "
        + ", ".join(f"{y}: {t / 1e9:,.0f}" for y, t in sorted(totals.items())),
        "The sectors do not add up to the total. The gap is almost the same share in every province, "
        "which fits taxes less subsidies being spread evenly (our reading, not stated by DOSE).",
        "Not compared with the Central Bank's own tables, which we do not hold.",
    ]
    res.not_ingested.append(
        "US dollar, 2015-price, PPP, population, temperature and rainfall columns (derived by DOSE); "
        "spatial_data.zip (174 MB of boundaries) was not downloaded."
    )
    return res


# --- Comparison with the official tables we hold --------------------------------------------


def compare_held(res: Result, held_csv: Path, pairs: Mapping[str, tuple[str, float]]) -> None:
    """Note how a panel agrees with observations read from official tables.

    ``pairs``: held indicator -> (panel indicator, factor from the held unit to the panel's).
    """
    if not held_csv.exists():
        res.notes.append(f"Not compared with the official tables: {held_csv} not found.")
        return
    mine = {
        (r["indicator_id"], r["geography_id"], r["period"]): r["value"]
        for r in res.rows
        if r["breakdown"] is None and not r["claim_id"].endswith(":bulletin")
    }
    with held_csv.open(newline="", encoding="utf-8") as f:
        held = [r for r in csv.DictReader(f) if r["indicator_id"] in pairs and r["value"]]
    covered = {g for _, g, _ in mine}
    same = compared = 0
    differ: list[str] = []
    absent: Counter[str] = Counter()
    for r in held:
        indicator, factor = pairs[r["indicator_id"]]
        value = mine.get((indicator, r["geography_id"], r["period"]))
        want = float(r["value"]) * factor
        where = f"{indicator} {r['geography_id']} {r['period']}"
        if value is None:
            if r["geography_id"] in covered:
                absent[f"{indicator} {r['period']}"] += 1
            else:
                absent[f"{indicator}, places the panel does not cover ({r['geography_id']})"] += 1
            continue
        compared += 1
        if abs(value - want) <= max(0.5, 0.005 * abs(want)):
            same += 1
        else:
            differ.append(f"{where}: panel {value:,.0f}, official {want:,.0f}")
    res.notes.append(
        f"Against official tables we hold: {same} of {compared} values agree within 0.5%."
        + (f" Differ ({len(differ)}): " + "; ".join(differ) + "." if differ else "")
        + (
            f" Not in the panel ({absent.total()}): "
            + "; ".join(f"{k}: {n}" for k, n in absent.items())
            if absent
            else ""
        )
    )


# --- Build ----------------------------------------------------------------------------------


def _secondary(res: Result) -> Result:
    for r in res.rows:
        r["preferred"], r["preferred_reason"] = False, None
    return res


def build_all(
    *, raw_root: Path, catalog_root: Path, spine_dir: Path, held_dir: Path, out_dir: Path
) -> list[tuple[Result, str]]:
    spine = load_spine_ids(spine_dir)

    def snap(dataset: str, name: str) -> Snap:
        return find_snapshot(raw_root, SOURCE_ID, dataset, name)

    def text(s: Snap) -> str:
        return s.path.read_text(encoding="utf-8-sig")

    dengue_snap = snap(DENGUE_ID, DENGUE_ZIP)
    with zipfile.ZipFile(dengue_snap.path) as z:
        weekly = read_rows(z.read(DENGUE_CSV).decode("utf-8-sig"))
    dengue = _secondary(build_dengue(weekly, _places(catalog_root, DENGUE_ID, spine), dengue_snap))
    compare_held(
        dengue,
        held_dir / "dengue-weekly-district" / "observations.csv",
        {"dengue_cases_reported": ("dengue_cases_weekly_harmonised", 1.0)},
    )

    paddy_snap, se_snap = snap(PADDY_ID, PADDY_CSV), snap(PADDY_ID, PADDY_SE_CSV)
    paddy = _secondary(
        build_paddy(
            read_rows(text(paddy_snap)),
            read_rows(text(se_snap)),
            _places(catalog_root, PADDY_ID, spine),
            paddy_snap,
            se_snap,
        )
    )
    acre, bushel = 0.40468564224, 20.8652  # hectares; kg of paddy per bushel (46 lb)
    compare_held(
        paddy,
        held_dir / "paddy-statistics" / "observations.csv",
        {
            "paddy_gross_extent_sown": ("paddy_sown_extent_ha", acre),
            "paddy_gross_extent_harvested": ("paddy_harvested_extent_ha", acre),
            "paddy_average_yield": ("paddy_yield_kg_per_ha", bushel / acre),
            "paddy_production": ("paddy_production_tonnes", bushel),
        },
    )

    lepto_snap = snap(LEPTO_ID, LEPTO_CSV)
    lepto = _secondary(
        build_lepto(
            read_rows(text(lepto_snap)),
            _places(catalog_root, LEPTO_ID, spine),
            lepto_snap,
            weekly,
        )
    )

    gdp_snap = snap(GDP_ID, GDP_CSV)
    gdp = build_gdp(read_rows(text(gdp_snap)), load_gid(catalog_root), gdp_snap)

    results = [
        (dengue, "Weekly dengue cases by district, 2010-2026"),
        (paddy, "Paddy by district and season, 1979-2026"),
        (lepto, "Monthly dengue and leptospirosis by district, 2007-2025"),
        (gdp, "Provincial GDP, 2013-2020"),
    ]
    write_outputs(
        results,
        out_dir,
        "joined by reviewed files in catalog/geographies to spine ids (cod-ab-v03)",
    )
    return results
