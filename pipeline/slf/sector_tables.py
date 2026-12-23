"""Third December 2026 source scan: district tables and maps not covered before (private build).

Fisheries bulletins, tea smallholdings, remaining minefields, rubber planting, the 2001 and 1971
censuses, the 2002 agriculture census, displacement, ports, flood-marked buildings, oil palm and
agrarian service areas. Method and limits: ``docs/methods/sector-tables.md``.
"""

from __future__ import annotations

import csv
import json
import re
import zipfile
from collections.abc import Callable, Iterable
from html import unescape
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

from slf import official_series
from slf.new_sources import _CELL, Words, load_matches, national_gaps, split_line, table_rows
from slf.official_series import Newest, emit, layer_of
from slf.official_series import words as read_pdf_words
from slf.research_layers import METRIC, Context, Out, _count, _covers_sri_lanka, _spec, qa
from slf.sector_tables_files import (
    CENSUS_1971,
    CENSUS_2001,
    FISH_EDITIONS,
    FISHERIES,
    tables_2001,
)
from slf.spatial import zonal
from slf.spatial.build import Held, Hierarchy, Layer, check_frame, load_zones
from slf.spatial.layers import IndicatorSpec, indicator_yaml

METHOD = "docs/methods/sector-tables.md"
MATCHES = ("geographies", "name-matches", "sector-tables.csv")
NAN = float("nan")
_FISH: dict[str, Any] = {"topic": ("fisheries",)}
_AGRI: dict[str, Any] = {"topic": ("agriculture",)}
_POP: dict[str, Any] = {"topic": ("population",), "universe": "population"}

_SPECS = [
    _spec("marine_fishers", "People who fish at sea", FISHERIES, "count", "persons", 0,
          "Active sea fishers, women and men, full-time and part-time. The ministry estimates them from fisheries inspectors' yearly reports.", universe="fishers", **_FISH),
    _spec("marine_fishing_households", "Sea-fishing households", FISHERIES, "count", "households", 0,
          "Households that live from sea fishing, estimated from fisheries inspectors' yearly reports.", universe="fishing_households", **_FISH),
    _spec("fishing_boats", "Sea-fishing boats in use", FISHERIES, "count", "boats", 0,
          "Boats in use for sea fishing, by type. Estimated from fisheries inspectors' monthly reports and log books.", universe="fishing_boats", **_FISH),
    _spec("inland_fishing_boats", "Inland fishing boats", FISHERIES, "count", "boats", 0,
          "Canoes, rafts and similar craft used to fish in tanks, rivers and lagoons.", universe="fishing_boats", **_FISH),
    _spec("inland_fishers", "People who fish inland or farm fish", FISHERIES, "count", "persons", 0,
          "People active in inland fishing and in fish or shrimp farming, by sector and sex.", universe="fishers", **_FISH),
    _spec("fish_production", "Fish production", FISHERIES, "count", "tonnes", 0,
          "Fish landed or farmed in the district, sea and inland together. An estimate.", universe="fish_production", **_FISH),
    _spec("inland_fish_production", "Inland and farmed fish production", FISHERIES, "count", "tonnes", 0,
          "Fish from tanks, rivers and farms. An estimate by the aquaculture authority's field staff.", universe="fish_production", **_FISH),
    _spec("tea_smallholders", "Tea smallholders", "tea-smallholdings", "count", "growers", 0,
          "Growers with tea land of less than 10 acres. The 2005 figure is a census and the 2024 figure an updated land register, so the difference is not a trend.", universe="tea_smallholders", **_AGRI),
    _spec("tea_smallholding_area", "Tea smallholding area", "tea-smallholdings", "count", "hectares", 0,
          "Tea land in holdings of less than 10 acres. The 2005 figure is a census and the 2024 figure an updated land register, so the difference is not a trend.", universe="tea_smallholdings", **_AGRI),
    _spec("mine_contaminated_area", "Area still marked as mined or suspected", "mine-contamination", "count", "square metres", 0,
          "Area the National Mine Action Centre lists as confirmed or suspected to hold mines or explosives. Preliminary. A place that is not listed must not be read as safe.", topic=("hazard",), higher_is="worse"),
    _spec("mine_area_released", "Area released by mine clearance", "mine-contamination", "count", "square metres", 0,
          "Land released since clearance began, by clearance, survey or cancellation. Not a guarantee that a place is safe.", topic=("hazard",)),
    _spec("rubber_planting", "Rubber planted by smallholders", "rubber-planting", "count", "hectares", 2,
          "Rubber smallholders' land planted in the year under licence, as replanting or new planting. Plantation companies are not included.", universe="rubber_smallholdings", **_AGRI),
    _spec("paddy_target_extent", "Paddy sowing target", "crop-plan-2026", "count", "hectares", 0,
          "Area the Ministry of Agriculture plans to be sown with paddy in the season. A target, not what was sown.", universe="paddy_fields", **_AGRI),
    _spec("paddy_target_production", "Paddy production target", "crop-plan-2026", "count", "tonnes", 0,
          "Paddy the Ministry of Agriculture plans to be produced in the season. A target, not a harvest.", universe="paddy_fields", **_AGRI),
    _spec("estates", "Estates", "agriculture-census-2002", "count", "estates", 0,
          "Farm holdings of 20 acres or more in the 2002 agriculture census.", universe="estates", **_AGRI),
    _spec("estate_land", "Estate land by use", "agriculture-census-2002", "count", "acres", 0,
          "Land of holdings of 20 acres or more, by use, in the 2002 agriculture census.", universe="estates", **_AGRI),
    _spec("estate_crop_area", "Estate land by crop", "agriculture-census-2002", "count", "acres", 0,
          "Area under each permanent crop on holdings of 20 acres or more in the 2002 agriculture census.", universe="estates", **_AGRI),
    _spec("estate_livestock", "Cattle and buffaloes on estates", "agriculture-census-2002", "count", "animals", 0,
          "Cattle and buffaloes on holdings of 20 acres or more in the 2002 agriculture census.", universe="estates", **_AGRI),
    _spec("home_garden_plants", "Trees and bushes in very small holdings", "agriculture-census-2002", "count", "plants", 0,
          "Trees, bushes and creepers in land holdings below 40 perches in the 2002 agriculture census.", universe="home_gardens", **_AGRI),
    _spec("home_garden_livestock", "Animals in very small holdings", "agriculture-census-2002", "count", "animals", 0,
          "Farm animals in land holdings below 40 perches in the 2002 agriculture census.", universe="home_gardens", **_AGRI),
    _spec("home_gardens", "Home gardens", "agriculture-census-2002", "count", "home gardens", 0,
          "Home gardens in land holdings below 40 perches in the 2002 agriculture census.", universe="home_gardens", **_AGRI),
    _spec("disaster_displacements", "People displaced by disasters", "disaster-displacement", "count", "displacements", 0,
          "Movements forced by disasters in the year, by hazard, counted by IDMC. A person displaced twice counts twice. Recording has improved, so recent years hold more small events.", topic=("hazard",), universe="displacements", higher_is="worse"),
    _spec("conflict_displaced_people", "People still displaced by conflict", "disaster-displacement", "count", "persons", 0,
          "People still internally displaced by conflict and violence at the end of the year, as estimated by IDMC.", topic=("population",), universe="displaced_people", higher_is="worse"),
    _spec("flood_marked_buildings", "Buildings marked as affected by the 2025 flood (AI)", "colombo-flood-buildings-2025", "count", "buildings", 0,
          "Buildings a Microsoft model marked as affected, on a satellite image of the Colombo area of 30 November 2025, and all buildings it looked at. Not checked on the ground.", topic=("hazard",), universe="mapped_features", higher_is="worse"),
    _spec("oil_palm_area", "Oil palm seen by satellite", "oil-palm-2019", "count", "hectares", 1,
          "Closed-canopy oil palm in 2019 on a 10 m satellite map, on industrial and smallholder plots. Young palms are missed.", topic=("landscape",)),
    _spec("census71_population", "Population on the districts of 1971", CENSUS_1971, "count", "persons", 0,
          "People counted in the censuses of 1946 to 1971, in the 22 districts of 1971.", **_POP),
    _spec("census71_urban_population", "Urban population, 1971", CENSUS_1971, "count", "persons", 0,
          "People in municipal, urban and town council areas, in the districts of 1971.", **_POP),
    _spec("census71_net_migration", "Net migration between censuses", CENSUS_1971, "count", "persons", 0,
          "People gained or lost by migration since the census before (1946 to 1953, 1953 to 1963, 1963 to 1971), in the districts of 1971. Worked out by the census office from births, deaths and counts.", **_POP),
    _spec("census71_lifetime_migrants", "Lifetime migrants, 1971", CENSUS_1971, "count", "persons", 0,
          "Sri Lanka-born people living in 1971 outside the district of their birth, by district left and district entered.", **_POP),
    _spec("census71_ethnicity_share", "Ethnic groups, 1971", CENSUS_1971, "ratio", "percent", 1,
          "Share of the district's people in each ethnic group, with the names the 1971 census used.", **_POP),
    _spec("census71_religion_share", "Religions, 1971", CENSUS_1971, "ratio", "percent", 1,
          "Share of the district's people of each religion, 1971 census.", **_POP),
    _spec("census71_literacy_rate", "Literacy, 1963 and 1971", CENSUS_1971, "ratio", "percent", 1,
          "Share of people aged 10 and over who could read and write, censuses of 1963 and 1971.", topic=("education",), universe="population_10_plus"),
    _spec("census71_school_attendance", "Children aged 6 to 14 at school, 1971", CENSUS_1971, "ratio", "percent", 1,
          "Share of children aged 6 to 14 attending school, 1971 census.", topic=("education",), universe="children_6_14"),
]  # fmt: skip

# The 2001 census. Counts and shares of one table have separate indicators. A share is left out where
# the same column is given as a count. name -> (short title, unit of the counts, topic, universe)
HOUSING = ("households", "housing", "occupied_housing_units")
PEOPLE = ("persons", "population", "population")
WORK = ("persons", "labour", "employed_population")
SCHOOL = ("persons", "education", "population")
TOPICS_2001: dict[str, tuple[str, tuple[str, str, str]]] = {
    "agricultural-occupations": ("Farm and fishery workers by kind of work", WORK),
    "construction-materials": ("Homes with permanent walls, floor and roof", HOUSING),
    "cooking-fuel": ("Cooking fuel", HOUSING),
    "dependency-ratios": ("Age groups and dependency", PEOPLE),
    "disability-prevalence": ("Disabled people by type", PEOPLE),
    "district-age-distribution": ("People by five-year age group", PEOPLE),
    "economically-not-active": ("People not in the labour force", WORK),
    "educational-attainment": ("Highest schooling completed", SCHOOL),
    "educational-enrollment": ("People aged 5 to 34 in education", SCHOOL),
    "electricity-access": ("Homes lit by electricity", HOUSING),
    "employment-by-industry": ("Workers by industry", WORK),
    "employment-sectors": ("Farm and other workers", WORK),
    "employment-status": ("Workers by employment status", WORK),
    "ethnicity": ("Ethnic groups", PEOPLE),
    "fertility-rates": ("Children born per married woman", PEOPLE),
    "household-structure": ("Households, size and female heads", HOUSING),
    "housing-tenure": ("Home ownership", HOUSING),
    "housing-types": ("Permanent and other homes", HOUSING),
    "housing-units": ("Occupied homes by sector", HOUSING),
    "informal-housing": ("Huts and shanties", HOUSING),
    "laborforce-participation": ("Labour force participation", WORK),
    "literacy-rates": ("Literacy", SCHOOL),
    "marital-status": ("Marital status", PEOPLE),
    "migration-patterns": ("Migrants by length of stay", PEOPLE),
    "non-agricultural-employment": ("Other workers by kind of work", WORK),
    "occupations": ("Workers by occupation", WORK),
    "population-overview": ("Population by sex", PEOPLE),
    "religion": ("Religions", PEOPLE),
    "room-count": ("Rooms per home", HOUSING),
    "school-attendance": ("Children and youth at school", SCHOOL),
    "school-not-attending": ("Children aged 6 to 14 not at school", SCHOOL),
    "sectoral-distribution": ("Urban, rural and estate people", PEOPLE),
    "speaking-capacity": ("Speaking a second language", SCHOOL),
    "toilets": ("Toilets", HOUSING),
    "unemployment-education": ("Unemployment by schooling", WORK),
    "water-access": ("Piped and safe drinking water", HOUSING),
}
# Tables whose numbers are averages, not counts or percentages.
AVERAGES_2001 = {"fertility-rates": "children per woman", "room-count": "rooms per home"}
SKIP_2001 = {"density", "sex-ratio", "average-household-size", "total-pct", "total-population-pct",
             "dependency-ratio-total", "dependency-ratio-young", "dependency-ratio-old"}  # fmt: skip
# Seven northern and eastern districts could not be fully counted in 2001. Their totals in the
# population table are estimates; the few people in the migration table are not usable.
PARTLY_COUNTED = frozenset({"LK41", "LK42", "LK43", "LK44", "LK45", "LK51", "LK53"})


def id_2001(table: str, kind: str) -> str:
    return f"census01_{table.replace('-', '_')}" + {"count": "", "share": "_share", "mean": "_mean"}[kind]  # fmt: skip


def _specs_2001() -> list[IndicatorSpec]:
    out = []
    note = "18 districts only; the other seven were not fully counted."
    for table, (title, (unit, topic, universe)) in TOPICS_2001.items():
        kw: dict[str, Any] = {"topic": (topic,), "universe": universe}
        if table in AVERAGES_2001:
            out.append(_spec(id_2001(table, "mean"), f"{title}, 2001", CENSUS_2001, "mean", AVERAGES_2001[table], 2, f"{title}, 2001 census. {note}", **kw))  # fmt: skip
            continue
        out.append(_spec(id_2001(table, "count"), f"{title}, 2001", CENSUS_2001, "count", unit, 0, f"{title}: numbers, 2001 census. {note}", **kw))  # fmt: skip
        out.append(_spec(id_2001(table, "share"), f"{title}, 2001 (share)", CENSUS_2001, "ratio", "percent", 1, f"{title}: percentages as printed, 2001 census. {note}", **kw))  # fmt: skip
    return out


ALL_2001 = {s.id: s for s in _specs_2001()}
SPECS = {s.id: s for s in _SPECS}
EVERY = {**official_series.ALL_SPECS, **SPECS, **ALL_2001}
MODEL_ONLY = frozenset({"colombo-flood-buildings-2025", "oil-palm-2019", "seagrass-mapping-2026"})


def names(catalog: Path, scheme: str) -> dict[str, str]:
    with catalog.joinpath(*MATCHES).open(encoding="utf-8") as f:
        own = {r["source_label"]: r["geography_id"] for r in csv.DictReader(f) if r["scheme"] == scheme}  # fmt: skip
    if scheme == "admin-1971":
        return own
    return {**load_matches(catalog, scheme), **official_series.matches(catalog, scheme), **own}


def district_names(catalog: Path) -> dict[str, str]:
    found = {k: v for k, v in names(catalog, "admin").items() if v == "LK" or len(v) == 4}
    return {**found, "Total": "LK", "Grand Total": "LK"}


def lines_of(ctx: Context, dataset: str, stem: str) -> list[list[Words]]:
    return [page for _, page in sorted(read_pdf_words(ctx, dataset, stem).items())]


def text_of(line: Words) -> str:
    return " ".join(w for _, w in line)


def table_at(pages: list[list[Words]], title: str, skip: int = 5) -> tuple[str, list[Words]] | None:
    """(heading, lines) of the first table with that title; the contents pages are skipped."""
    for page in pages[skip:]:
        for i, line in enumerate(page):
            if re.match(title, text_of(line)):
                rest = page[i + 1 :]
                end = next((j for j, x in enumerate(rest) if re.match(r"Table \d|Source", text_of(x))), len(rest))  # fmt: skip
                return text_of(line), rest[:end]
    return None


def years_in(lines: list[Words]) -> list[str]:
    """The printed years over the columns: the first line that holds at least three."""
    for line in lines[:8]:
        found = [w for _, w in line if re.fullmatch(r"(19|20)\d\d", w)]
        if len(found) >= 3:
            return found
    return []


def cleaned(lines: list[Words]) -> list[Words]:
    """'ne' (negligible) and 'na' become n.a.; footnote stars and row numbers go."""
    out = []
    for line in lines:
        kept = [(x, "n.a." if w in ("ne", "na") else w) for x, w in line if w != "**"]
        if len(kept) > 1 and re.fullmatch(r"\d{1,2}", kept[0][1]) and re.match(r"[A-Z]", kept[1][1]):  # fmt: skip
            kept = kept[1:]
        out.append(kept)
    return out


def fill_blanks(lines: list[Words], width: int) -> list[Words]:
    """Put n.a. in every empty cell, judged by the left edges of the complete rows.

    Each number must stand nearest to its own column, in order; else the row is left alone and the
    caller reports it. Totals across and down are checked afterwards.
    """
    edges = [[x for x, w in line if _CELL.fullmatch(w) or w == "n.a."] for line in lines]
    full = [e for e in edges if len(e) == width]
    if len(full) < 3:
        return lines
    columns = np.median(np.array(full), axis=0)
    out = []
    for line, e in zip(lines, edges, strict=True):
        if 0 < len(e) < width and len(e) == len(split_line(line)[1]) and line[0][1][:1].isalpha():
            near = [int(np.abs(columns - x).argmin()) for x in e]
            if near == sorted(set(near)):
                blanks = [(float(columns[i]), "n.a.") for i in range(width) if i not in near]
                line = sorted([*line, *blanks])
        out.append(line)
    return out


# --- Fisheries ----------------------------------------------------------------------------------

BOATS = ("multi_day", "single_day_inboard", "fibreglass_outboard", "motorised_traditional",
         "traditional", "beach_seine")  # fmt: skip
FISH_TABLES = {
    # series: (title, scheme, places with the total, first period kept)
    "marine_fishers": (r"Table 1\.5", "fisheries", 16),
    "marine_fishing_households": (r"Table 1\.6", "fisheries", 16),
    "inland_fishing_boats": (r"Table 3\.4", "admin", 26),
    "fish_production": (r"Table 4\.[23] ?: National Fish Production\*\* by Administrative Districts \(Mt\)$", "admin", 26),
    "marine_fish_catch": (r"Table 4\.4", "fisheries", 16),
    "inland_fish_production": (r"Table 4\.\d ?: Inland and Aquaculture Fish Production by District", "admin", 26),
}  # fmt: skip


def fisheries(ctx: Context) -> Out:
    files = ctx.files("mof-fisheries", FISHERIES)
    labels = {"fisheries": {**names(ctx.catalog, "fisheries"), "Total": "LK"}, "admin": district_names(ctx.catalog)}  # fmt: skip
    newest, notes, checks = Newest(), [], []
    withheld: list[str] = []
    for edition in FISH_EDITIONS:
        held = files[f"fisheries-{edition}.pdf"]
        pages = lines_of(ctx, FISHERIES, f"fisheries-{edition}")
        for series, (title, scheme, places) in FISH_TABLES.items():
            found = table_at(pages, title)
            years = years_in(found[1]) if found else []
            if not found or not years:
                checks.append((f"{edition} {series}: table found", False, "no table with that title or no years"))  # fmt: skip
                continue
            body = fill_blanks(cleaned(found[1]), len(years))
            rows, odd = table_rows(body, labels[scheme], len(years))
            checks.append((f"{edition} {series}: {places - 1} places and a total", len(rows) == places, f"{len(rows)} rows, {len(years)} years; {odd or 'none odd'}"))  # fmt: skip
            if "LK" not in rows or len(rows) < places - 2:
                notes.append(f"{edition} {series}: too few rows; table not used.")
                continue
            withheld += _totals(rows, years, f"{edition} {series}")
            if series in ("marine_fishers", "marine_fishing_households"):
                rows = _without_merged_north(rows, years)
            table = found[0].split(":")[0].strip()
            for i, year in enumerate(years):
                newest.put(series, year, {g: v[i] for g, v in rows.items()}, edition, held, f"Fisheries statistics for {edition}, {table}")  # fmt: skip
        for title in (r"Table 3\.2", r"Table 3\.3"):
            found = table_at(pages, title)
            year = re.search(r"(20\d\d)$", found[0]) if found else None
            if not found or not year:
                checks.append((f"{edition} boats {title}: table found", False, "no table"))
                continue
            width = 7 if "NBSB" in " ".join(text_of(x) for x in found[1][:4]) else 6
            rows, odd = table_rows(fill_blanks(cleaned(found[1]), width), labels["fisheries"], width)  # fmt: skip
            across = [g for g, v in rows.items() if abs(np.nansum(v[:-1]) - v[-1]) > 1]
            checks.append((f"{edition} boats in {year[1]}: 15 places, each adding up across", len(rows) == 16 and not across, f"{len(rows)} rows; adding up wrongly: {across or 'none'}; {odd or 'none odd'}"))  # fmt: skip
            kinds: list[str] = list(BOATS[: width - 1])
            if width == 6 and "LK" in rows:
                # Traditional boats include beach seine craft here, and each district's printed
                # total counts those craft twice (1,688 in all). The columns themselves are right.
                kinds[4] = "traditional_and_beach_seine"
                for g in across:
                    rows[g][-1] = NAN
                notes.append(f"{edition} boats in {year[1]}: the printed totals of {len(across)} districts count beach seine craft twice and are withheld.")  # fmt: skip
                across = []
            for g in across:
                rows[g] = [NAN] * width
            withheld += _totals(rows, [*kinds, "all"], f"{edition} boats {year[1]}") if "LK" in rows else []  # fmt: skip
            for i, kind in enumerate((*kinds, "all")):
                newest.put(f"fishing_boats:{kind}", year[1], {g: v[i] for g, v in rows.items()}, edition, held, f"Fisheries statistics for {edition}, {found[0].split(':')[0].strip()}")  # fmt: skip
    _inland_fishers(ctx, files, labels["admin"], newest, checks)

    frames: list[pd.DataFrame] = []
    for series in sorted({s for s, _ in newest.held}):
        indicator, _, part = series.partition(":")
        kw: dict[str, Any] = {"specs": EVERY, "data_nature": "official_estimate"}
        if indicator in ("marine_fishers", "marine_fishing_households", "marine_fish_catch", "fishing_boats"):  # fmt: skip
            kw["vintage"] = "fisheries-2024"
        if indicator not in ("fish_production", "inland_fish_production", "marine_fish_catch"):
            kw["time_support"] = "snapshot"
        if indicator == "inland_fishers":
            sector, sex = part.split("|")
            kw["breakdown"] = {"sector": sector, "sex": sex}
        elif part:
            kw["breakdown"] = {"type": part}
        frames += newest.frames(FISHERIES, series, indicator, **kw)
    notes += [
        newest.note("Fisheries, nine editions"),
        "Printed totals withheld because the places do not add up: " + ("; ".join(withheld) or "none") + ".",
        "The 1996 figures of Kilinochchi (35,000 fishers, 25,000 households) stand in for the whole north, whose other districts are blank. They are withheld; the national totals stand.",
        "Read from a community copy: the ministry's own links did not answer on 2026-12-24.",
        "'na' and 'ne' (negligible) are kept as not available. In 1972 Chilaw and Kilinochchi have a dash, kept as not available: they were probably counted with Puttalam and Jaffna.",
        "Held but not built: tanks (1.2), ice plants (2.x), and catch by kind of fish and district (4.6 to 4.8, printed sideways).",
    ]  # fmt: skip
    return Out(FISHERIES, pd.concat(frames), notes, checks)


def _without_merged_north(rows: dict[str, list[float]], years: list[str]) -> dict[str, list[float]]:
    """The 1996 cell that stands for the whole north goes, and a dash is no zero in these tables."""
    if "1996" in years and "LK-FD-KILINOCHCHI" in rows:
        rows["LK-FD-KILINOCHCHI"][years.index("1996")] = NAN
    return {g: [x if x > 0 else NAN for x in v] for g, v in rows.items()}


def _totals(rows: dict[str, list[float]], columns: list[str], what: str) -> list[str]:
    """Blank the national figure of each column that the places do not add up to."""
    before = list(rows["LK"])
    gaps = national_gaps(rows, lambda t: max(15, 0.001 * abs(t)))
    return [f"{what} {columns[i]} ({before[i]:,.0f} printed, places give {g:,.0f})" for i, g in gaps.items()]  # fmt: skip


def _inland_fishers(ctx: Context, files: dict[str, Held], labels: dict[str, str], newest: Newest, checks: list[Any]) -> None:  # fmt: skip
    for edition in FISH_EDITIONS:
        found = table_at(lines_of(ctx, FISHERIES, f"fisheries-{edition}"), r"Table 1\.8 ?: Active Fishers in Inland")  # fmt: skip
        if not found:
            continue
        rows, odd = table_rows(fill_blanks(cleaned(found[1]), 9), labels, 9)
        wrong = [g for g, v in rows.items() if not (abs(v[0] + v[1] - v[2]) <= 1 and abs(v[3] + v[4] - v[5]) <= 1)]  # fmt: skip
        for g in wrong:
            rows[g] = [NAN] * 9
        gaps = national_gaps(rows, lambda t: 15) if "LK" in rows else {0: 0.0}
        ok = len(rows) == 26 and len(wrong) <= 1
        checks.append((f"{edition} inland fishers: 25 districts, men and women add up", ok, f"{len(rows)} rows, not adding up and withheld: {wrong or "none"}, with {len(gaps)} totals; {odd or 'none odd'}"))  # fmt: skip
        if not ok:
            continue
        for i, part in enumerate(("fishing|male", "fishing|female", "fishing|both", "farming|male", "farming|female", "farming|both")):  # fmt: skip
            newest.put(f"inland_fishers:{part}", str(edition), {g: v[i] for g, v in rows.items()}, edition, files[f"fisheries-{edition}.pdf"], f"Fisheries statistics for {edition}, Table 1.8")  # fmt: skip


# --- Tea, mines, rubber, crop plan ---------------------------------------------------------------


def tea(ctx: Context) -> Out:
    name = "tea-smallholdings"
    held = ctx.files("tshda", name)["tshda-annual-report-2024.pdf"]
    page = next(p for p in lines_of(ctx, name, "tshda-annual-report-2024") if any("5.1.3 Number" in text_of(x) for x in p))  # fmt: skip
    rows, odd = table_rows(page, district_names(ctx.catalog), 4)
    gaps = national_gaps(rows, lambda t: 5)
    # A dash beside a printed area means the growers were not counted, not that there were none.
    rows["LK61"] = [NAN, rows["LK61"][1], NAN, NAN]
    frames: list[pd.DataFrame] = []
    for i, (indicator, year, nature) in enumerate((
        ("tea_smallholders", "2005", "census_count"), ("tea_smallholding_area", "2005", "census_count"),
        ("tea_smallholders", "2024", "administrative_count"), ("tea_smallholding_area", "2024", "administrative_count"),
    )):  # fmt: skip
        frames += emit(layer_of(name, held), indicator, {year: {g: v[i] for g, v in rows.items()}}, "Annual Report 2024, Table 29", specs=EVERY, data_nature=nature, time_support="snapshot", collection_method="enumeration" if year == "2005" else "admin_register")  # fmt: skip
    return Out(name, pd.concat(frames), [
        "**2005 and 2024 must not be shown as a trend.** 2005 is a census; 2024 is a land register of 2016, updated.",
        "The report contradicts itself for 2005: Table 29 adds up to 462,365 growers, its text says 370,842. The table's figures are used.",
        "Gampaha 2005 is printed as 319 growers on 2 hectares. That is hard to believe, but is kept as printed.",
        "Kurunegala has an area for 2005 and dashes elsewhere; the dashes are kept as not available.",
        "The report doubts its own district figures for tea production, because leaf is sold across districts. They are not built.",
    ], [("14 districts and a total", len(rows) == 15, f"{len(rows)} rows; {odd or 'none odd'}"),
        ("the districts add up to every printed total", not gaps, f"{len(gaps)} gaps")])  # fmt: skip


def mines(ctx: Context) -> Out:
    name = "mine-contamination"
    held = ctx.files("nmac", name)["status-2025-11-15.pdf"]
    pages = lines_of(ctx, name, "status-2025-11-15")
    labels = district_names(ctx.catalog)
    left, odd = table_rows(pages[1], labels, 9)
    released: dict[str, list[float]] = {}
    for line in pages[3]:
        text, cells = split_line(line)
        place = labels.get(text)
        if place and cells and place not in released:
            released[place] = [cells[-1]]
    gaps = national_gaps(left, lambda t: 5), national_gaps(released, lambda t: 5)
    frames: list[pd.DataFrame] = []
    when = {"period": "2025-11-15", "start": "2025-11-15", "end": "2025-11-15", "time_support": "snapshot", "specs": EVERY}  # fmt: skip
    for i, status in ((1, "confirmed"), (4, "suspected"), (7, "all")):
        frames += emit(layer_of(name, held), "mine_contaminated_area", {"2025": {g: v[i] for g, v in left.items()}}, "Status report, table I", {"status": status}, **when)  # fmt: skip
    frames += emit(layer_of(name, held), "mine_area_released", {"2025": {g: v[0] for g, v in released.items()}}, "Status report, table V, last column", **when)  # fmt: skip
    frame = pd.concat(frames).assign(revision_status="provisional")
    whole = all(abs(v[1] + v[4] - v[7]) <= 2 for v in left.values())
    return Out(name, frame, [
        "**Safety: a place without a row must never be shown as safe, clear or zero.** It is only not listed in this report.",
        "Any display must link to the National Mine Action Centre and say that the figures are preliminary, as the source does.",
        "District totals only. The report gives no locations and none may be inferred.",
        "The same report's other tables (by clearance body, items found) are held, not built.",
    ], [("10 districts and a total still contaminated", len(left) == 11, f"{len(left)} rows; {odd or 'none odd'}"),
        ("12 districts and a total with land released", len(released) == 13, f"{len(released)} rows"),
        ("confirmed and suspected add up to all", whole, "within 2 square metres"),
        ("the districts add up to every printed total", not any(gaps), f"{len(gaps[0]) + len(gaps[1])} gaps")])  # fmt: skip


def rubber(ctx: Context) -> Out:
    name = "rubber-planting"
    held = ctx.files("rdd", name)["rdd-annual-report-2024.pdf"]
    pages = lines_of(ctx, name, "rdd-annual-report-2024")
    labels = district_names(ctx.catalog)
    frames: list[pd.DataFrame] = []
    checks = []
    # The two tables order their columns differently, and the wrong column adds up too. So the total
    # must be the one that the report's text gives: 249.24 ha replanted, 489.10 ha newly planted.
    for kind, target, column, count, area in (("replanting", 295, 7, 13, 249.24), ("new_planting", 540, 6, 16, 489.10)):  # fmt: skip
        tables = (table_rows(page, labels, 10)[0] for page in pages)
        rows = next(r for r in tables if r.get("LK", [0])[0] == target)
        gaps = national_gaps(rows, lambda t: 1)
        right = abs(rows["LK"][column] - area) < 0.01
        checks.append((f"{kind}: {count - 1} districts add up to the {area} ha given in the text", len(rows) == count and right, f"{len(rows)} rows, total {rows['LK'][column]:g} ha; columns not adding up: {sorted(gaps) or 'none'}"))  # fmt: skip
        frames += emit(layer_of(name, held), "rubber_planting", {"2024": {g: v[column] for g, v in rows.items()}}, f"Annual Report 2024, {kind} table", {"kind": kind}, specs=EVERY)  # fmt: skip
    return Out(name, pd.concat(frames), [
        "Smallholders only. A district without a row had no licensed planting listed.",
        "The national rubber area (98,393 ha for 2023, 84,002 ha for 2024) is not built: 2024 is a new survey, so the fall is not a one-year loss.",
    ], checks)  # fmt: skip


def crop_plan(ctx: Context) -> Out:
    name = "crop-plan-2026"
    held = ctx.files("ministry-of-agriculture", name)["crop-plan-2026.pdf"]
    page = lines_of(ctx, name, "crop-plan-2026")[0]
    left = [[(x, w) for x, w in line if x < 450] for line in page]  # another table stands at right
    rows, odd = table_rows(left, district_names(ctx.catalog), 6)
    seasons = all(abs(v[0] + v[2] - v[4]) <= 1 and abs(v[1] + v[3] - v[5]) <= 2 for v in rows.values())  # fmt: skip
    gaps = national_gaps(rows, lambda t: 15)
    frames: list[pd.DataFrame] = []
    for i, (indicator, season) in enumerate((("paddy_target_extent", "2025/26-maha"), ("paddy_target_production", "2025/26-maha"), ("paddy_target_extent", "2026-yala"), ("paddy_target_production", "2026-yala"))):  # fmt: skip
        frames += emit(layer_of(name, held), indicator, {season: {g: v[i] for g, v in rows.items()}}, "Crop plan 2026, page 1", specs=EVERY, data_nature="official_estimate", collection_method="admin_register")  # fmt: skip
    return Out(name, pd.concat(frames), [
        "**These are targets, not harvests.** Never show them beside paddy production without saying so.",
        "Held but not built: about 70 pages of targets for vegetables, fruit and other field crops, with seed and fertilizer needs.",
    ], [("25 districts and a total", len(rows) == 26, f"{len(rows)} rows; {odd or 'none odd'}"),
        ("Maha and Yala add up to the year", seasons, "within 2"),
        ("the districts add up to every printed total", not gaps, f"{len(gaps)} gaps")])  # fmt: skip


# --- Censuses ------------------------------------------------------------------------------------


def _number(text: str) -> float:
    text = text.strip().replace(",", "")
    return float(text) if re.fullmatch(r"-?\d*\.?\d+", text) else NAN


def split_columns(table: str, keys: list[str]) -> list[tuple[int, str, str]]:
    """(column, kind of figure, category) of the 2001 columns that are built."""
    out = []
    for i, key in enumerate(keys):
        base = re.sub(r"-(pct|rate|average)$", "", key)
        if key in SKIP_2001 or (table == "disability-prevalence" and key.endswith("-rate")):
            continue
        if base != key and base in keys:
            continue  # the count is given
        kind = "count" if base == key else "share"
        if table in AVERAGES_2001:
            kind = "mean"
        out.append((i, kind, "total" if base.startswith("total") and kind != "count" else base.replace("-", "_")))  # fmt: skip
    return out


def census_2001(ctx: Context) -> Out:
    files = ctx.files("dcs", CENSUS_2001)
    counted = {k: v for k, v in district_names(ctx.catalog).items() if v != "LK"}
    labels = {**counted, "Sri Lanka": "LK", "Total 18 districts": "T18", "Districts": "T18",
              "Total 18 Districts": "T18", "Total": "T18", "Another Country": "abroad", "Not stated": "unknown"}  # fmt: skip
    frames: list[pd.DataFrame] = []
    notes, checks, differ, unread = [], [], [], []
    held_back = []
    for row in tables_2001(ctx.catalog):
        table = row["table"]
        if row["use"] != "build":
            held_back.append(table)
            continue
        if table not in TOPICS_2001:
            held_back.append(f"{table} (repeats figures already held)")
            continue
        held = files[f"{table}.pdf"]
        copy = json.loads(files[f"{table}.copy.json"].path.read_text(encoding="utf-8"))
        keys = list(copy[0]["values"])
        lines = [_plain(x) for page in lines_of(ctx, CENSUS_2001, table) for x in page]
        if table == "disability-prevalence":
            sections = _by_sex(lines, labels, len(keys))
        else:
            rows, _ = table_rows(fill_blanks(lines, len(keys)), labels, len(keys))
            sections = {"both": rows}
            theirs = {("T18" if r["region_id"] == "total" else r["region_id"].replace("-", "")): r["values"] for r in copy if r.get("region_id")}  # fmt: skip
            for g, v in rows.items():
                if g in PARTLY_COUNTED:
                    continue  # the copy gives several of these rows to the wrong district
                other = [theirs.get(g, {}).get(k) for k in keys]
                differ += [f"{table} {g} {k}: PDF {a:g}, copy {b}" for k, a, b in zip(keys, v, other, strict=True) if b is not None and not np.isnan(a) and abs(a - float(b)) > 1e-6]  # fmt: skip
        whole = sections["both"]
        full = {g for g in whole if g.startswith("LK") and g != "LK" and g not in PARTLY_COUNTED}
        columns = split_columns(table, keys)
        wrong = [c for i, kind, c in columns if kind == "count" and "T18" in whole and abs(np.nansum([whole[g][i] for g in (whole.keys() - {"LK", "T18"} if table == "migration-patterns" else full)]) - whole["T18"][i]) > 18]  # fmt: skip
        checks.append((f"{table}: 18 districts" + (", adding up to the printed total" if any(k == "count" for _, k, _ in columns) else ""), len(full) == 18 and "T18" in whole and not wrong, f"{len(full)} districts; not adding up: {wrong or 'none'}"))  # fmt: skip
        if len(full) < 18:
            unread.append(table)
            continue
        for sex, rows in sections.items():
            for i, kind, category in columns:
                if category in wrong:
                    continue
                values = {g: v[i] for g, v in rows.items() if g in full}
                part = {"category": category, **({"sex": sex} if len(sections) > 1 else {})}
                kw: dict[str, Any] = {"specs": EVERY, "data_nature": "census_count", "collection_method": "enumeration", "time_support": "snapshot"}  # fmt: skip
                indicator, where = id_2001(table, kind), f"2001 census, {held.path.name}"
                frames += emit(layer_of(CENSUS_2001, held), indicator, {"2001": values}, where, part, **kw)  # fmt: skip
                if table == "population-overview":
                    rest = {g: v[i] for g, v in rows.items() if g in PARTLY_COUNTED | {"LK"}}
                    frames += emit(layer_of(CENSUS_2001, held), indicator, {"2001": rest}, f"{where}, note (a): estimated", part, **{**kw, "data_nature": "official_estimate"})  # fmt: skip
    checks.append(("every figure read from the official PDF equals the community copy", not differ, f"{len(differ)} differ" + (": " + "; ".join(differ[:8]) if differ else "")))  # fmt: skip
    checks.append(_against_history(ctx, pd.concat(frames)))
    notes += [
        "**18 districts only.** Jaffna, Mannar, Vavuniya, Mullaitivu, Kilinochchi, Batticaloa and Trincomalee were not fully counted. The printed total is for the 18 districts and is **not** stored as Sri Lanka.",
        "Only the population table covers all 25 districts; for the seven it prints estimates, marked `official_estimate` here.",
        "The migration table prints a few people for the seven districts (1,721 in Jaffna). These are left out.",
        "The official PDFs were read. The community copy gave the column names and a second reading of the 18 districts. **The copy has northern districts mixed up** (it gives Kilinochchi's figures to Mannar), so do not use it for them.",
        "A printed percentage is left out where the same column is given as a count.",
        "Held but not built: " + ", ".join(held_back) + ".",
        "Tables that could not be read: " + (", ".join(unread) or "none") + ".",
    ]  # fmt: skip
    return Out(CENSUS_2001, pd.concat(frames), notes, checks)


def _plain(line: Words) -> Words:
    """Footnote marks, brackets and the dash of 'Total - 18 Districts' go."""
    if text_of(line).startswith("Total - 18") and len(line) == 3:
        return []  # the name runs on to the next line, which holds the numbers
    out = []
    for i, (x, w) in enumerate(line):
        w = re.sub(r"\([ab]\)$", "", w).strip("()")
        if w and not (w == "-" and i == 1 and line[0][1] == "Total"):
            out.append((x, w))
    return out


def _by_sex(lines: list[Words], labels: dict[str, str], width: int) -> dict[str, dict[str, list[float]]]:  # fmt: skip
    """The disability table: a line with the district, then one for each sex."""
    out: dict[str, dict[str, list[float]]] = {"both": {}, "male": {}, "female": {}}
    place = None
    for line in lines:
        text, cells = split_line(line)
        whole = re.sub(r"[^A-Za-z]+$", "", text_of(line))
        if whole in labels:
            place = labels[whole]
        sex = {"Both sexes": "both", "Male": "male", "Female": "female"}.get(text)
        if place and sex and len(cells) == width:
            out[sex].setdefault(place, cells)
    return out


def _against_history(ctx: Context, frame: pd.DataFrame) -> tuple[str, bool, str]:
    """2001 population against Statistical Abstract table 2.1 (thousands), held for the history."""
    path = ctx.catalog / "references" / "dcs-abstract2024-table2.1-transcription.csv"
    known: Any = pd.read_csv(path, na_values="..").set_index("district")["2001"]
    labels = district_names(ctx.catalog)
    part = frame[(frame.indicator_id == "census01_population_overview") & frame.breakdown.map(lambda b: b["category"] == "total")]  # fmt: skip
    ours = part.set_index("geography_id").value
    gaps = [f"{n}: {ours[labels[n]]:,.0f} against {v * 1000:,.0f}" for n, v in known.dropna().items() if labels.get(str(n)) in ours.index and abs(ours[labels[str(n)]] - v * 1000) > 100]  # fmt: skip
    return "2001 population agrees with Statistical Abstract 2024, table 2.1", not gaps, f"{len(ours)} places; differing: {gaps or 'none'}"  # fmt: skip


def census_1971(ctx: Context) -> Out:
    files = ctx.files("dcs", CENSUS_1971)
    labels = names(ctx.catalog, "admin-1971")
    tables: dict[str, tuple[Held, pd.DataFrame]] = {}
    checks: list[tuple[str, bool, str]] = []
    for held in files.values():
        if held.path.name.endswith(".data.tsv"):
            t = pd.read_csv(held.path, sep="\t", dtype=str, keep_default_na=False)
            label = t.iloc[:, 0].str.replace(r"^\d+\. |\(1\)$", "", regex=True).str.strip()
            place = label.map(labels).fillna(label.str.title().map(labels))
            key = held.path.name[:4]
            data = t.iloc[:, 1:].apply(lambda c: c.map(_number)).set_axis(list(place), axis=0)
            districts_read = int(place.str.startswith("LK-D71").sum())
            checks.append((f"table {key}: 22 districts, all names known", districts_read == 22 and place.notna().all(), f"{districts_read} districts"))  # fmt: skip
            tables[key] = held, data
    frames: list[pd.DataFrame] = []

    def put(key: str, indicator: str, column: int, when_: str, part: dict[str, str] | None = None, scale: float = 1, **kw: Any) -> None:  # fmt: skip
        held, data = tables[key]
        values = {str(g): float(v) * scale for g, v in data.iloc[:, column].items()}
        when = {"specs": EVERY, "vintage": "districts-1971", "data_nature": "census_count", "collection_method": "enumeration", "time_support": "snapshot"}  # fmt: skip
        frames.extend(emit(layer_of(CENSUS_1971, held), indicator, {when_: values}, f"1971 census, General Report, table {key.replace('-0', '.').replace('-', '.')}", part, **{**when, **kw}))  # fmt: skip

    def adds_up(key: str, column: int, slack: float) -> bool:
        data = tables[key][1].iloc[:, column]
        return abs(data.drop("LK").sum() - data["LK"]) <= slack

    people = tables["2-09"][1]
    checks.append(("population adds up to Sri Lanka in all four censuses", all(adds_up("2-09", i, 0) for i in range(4)), "gaps: " + ", ".join(f"{people.iloc[:, i].drop('LK').sum() - people.iloc[:, i]['LK']:,.0f}" for i in range(4))))  # fmt: skip
    for i, year in enumerate(("1946", "1953", "1963", "1971")):
        put("2-09", "census71_population", i, year)

    urban = tables["3-07"][1]
    parts = urban.iloc[:, [1, 3, 5]].sum(axis=1)
    bad = [str(g) for g in urban.index if abs(parts[g] - urban.iloc[:, 6][g]) > 0]
    urban.loc[bad, urban.columns[6]] = NAN
    checks.append(("urban population: the council areas add up in each district", bad == ["LK-D71-TRINCOMALEE"], f"wrong in {bad or 'none'}"))  # fmt: skip
    put("3-07", "census71_urban_population", 6, "1971")

    for i, (start, end) in enumerate((("1946", "1953"), ("1953", "1963"), ("1963", "1971"))):
        put("4-01", "census71_net_migration", i, end, start=f"{start}-01-01", end=f"{end}-12-31", time_support="interval_total", data_nature="official_estimate")  # fmt: skip
    moved = tables["4-03"][1]
    left_in = abs(moved.iloc[:, 0] - moved.iloc[:, 3] - moved.iloc[:, 1]).max(), abs(moved.iloc[:, 4] - moved.iloc[:, 3] - moved.iloc[:, 5]).max()  # fmt: skip
    off = [str(g) for g, x in (moved.iloc[:, 0] - moved.iloc[:, 3] - moved.iloc[:, 1]).items() if abs(x) > 0.15]  # fmt: skip
    moved.loc[off, moved.columns[1]] = NAN
    checks.append(("lifetime migrants: born, stayed, left and entered agree in each district", off == ["LK-D71-KALUTARA"] and left_in[1] <= 0.15, f"wrong in {off or 'none'}"))  # fmt: skip
    put("4-03", "census71_lifetime_migrants", 1, "1971", {"direction": "left"}, 1000)
    put("4-03", "census71_lifetime_migrants", 5, "1971", {"direction": "entered"}, 1000)

    for key, indicator, groups in (
        ("6-05", "census71_ethnicity_share", ("low_country_sinhalese", "kandyan_sinhalese", "sri_lanka_tamil", "indian_tamil", "sri_lanka_moor", "indian_moor", "burgher_and_eurasian", "malay", "other")),
        ("6-12", "census71_religion_share", ("buddhist", "hindu", "muslim", "roman_catholic", "other_christian", "other")),
    ):  # fmt: skip
        sums = tables[key][1].iloc[:, 1:].sum(axis=1)
        checks.append((f"table {key}: shares add up to 100 in every row", bool((abs(sums - 100) <= 0.55).all()), f"from {sums.min():.1f} to {sums.max():.1f}"))  # fmt: skip
        for i, group in enumerate(groups):
            put(key, indicator, i + 1, "1971", {"group": group})
    literate = tables["8-05"][1]
    inside = all(bool(((literate.iloc[:, a + 2] <= literate.iloc[:, a]) & (literate.iloc[:, a] <= literate.iloc[:, a + 1])).all()) for a in (0, 3))  # fmt: skip
    checks.append(("literacy: both sexes between women and men", inside, "46 rows"))
    for i, (year, sex) in enumerate((y, s) for y in ("1963", "1971") for s in ("both", "male", "female")):  # fmt: skip
        put("8-05", "census71_literacy_rate", i, year, {"sex": sex}, 0.1)
    for i, sex in enumerate(("both", "male", "female")):
        put("8-08", "census71_school_attendance", i, "1971", {"sex": sex})
    return Out(CENSUS_1971, pd.concat(frames), [
        "The figures were read from page scans by an AI model (in the community copy). On 2026-12-24 an AI agent compared all eight tables built here with the page images by eye and found no difference. No person has checked them.",
        "**Districts are those of 1971** and have their own ids (`LK-D71-...`). Gampaha, Mullaitivu and Kilinochchi did not exist. Never join them to today's districts of the same name.",
        "Before 1963, Ampara was part of Batticaloa, Polonnaruwa of Anuradhapura, and Monaragala of Badulla (the report's own note). Their earlier cells are blank.",
        "Trincomalee's urban population is printed as 1,960, but its council areas add up to 71,960. The printed value is withheld.",
        "Kalutara's lifetime leavers are printed as 137.5 thousand, but those born there less those who stayed is 127.5 thousand. The printed value is withheld.",
        "Statistical Abstract 2024 rounds Matale 1971 to 314.4 thousand; this report prints 314,841.",
        "Table 4.1 prints no national line. Table 4.2 (moves between each pair of districts) is held but not built: the copy has 10 of 22 columns.",
    ], checks)  # fmt: skip


def html_tables(content: str) -> list[list[list[str]]]:
    out = []
    for table in re.findall(r"<table.*?</table>", content, flags=re.S | re.I):
        rows = [
            [re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", c))).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, flags=re.S | re.I)]
            for r in re.findall(r"<tr.*?</tr>", table, flags=re.S | re.I)
        ]  # fmt: skip
        out.append([r for r in rows if any(r)])
    return out


PLANTS = ("coconut", "king_coconut", "coffee", "pepper", "cashew", "cloves", "arecanut", "mango",
          "orange", "lime", "jak", "plantain", "papaya")  # fmt: skip
# (file, words in the heading, numbers in a row, [(column, indicator, breakdown)])
AGRI_TABLES: list[tuple[str, str, int, list[tuple[int, str, dict[str, str] | None]]]] = [
    ("estates.html", "Temporary Crops", 9, [(0, "estates", None), *((i + 1, "estate_land", {"use": u}) for i, u in enumerate(("all", "paddy", "other_temporary_crops", "permanent_crops", "forest_and_pasture", "rocky_or_marshy", "buildings_and_roads", "other")))]),
    ("estates.html", "Total Extent Tea Rubber Coconut", 4, [(i + 1, "estate_crop_area", {"crop": c}) for i, c in enumerate(("tea", "rubber", "coconut"))]),
    ("estates.html", "Cardamom", 8, [(i + 1, "estate_crop_area", {"crop": c}) for i, c in enumerate(("cashew", "cardamom", "pepper", "cinnamon", "cocoa", "coffee", "cloves"))]),
    ("estates.html", "Number of Cattle", 9, [(0, "estate_livestock", {"kind": "cattle"})]),
    ("estates.html", "Number of Buffaloes", 9, [(0, "estate_livestock", {"kind": "buffaloes"})]),
    ("home-gardens.html", "King Coconut", 13, [(i, "home_garden_plants", {"plant": p}) for i, p in enumerate(PLANTS)]),
    ("home-gardens.html", "Neat Cattle", 6, [(i, "home_garden_livestock", {"kind": k}) for i, k in enumerate(("cattle", "buffaloes", "goats_and_sheep", "pigs", "chickens", "ducks_and_turkeys"))]),
    ("home-gardens.html", "Homegardens", 4, [(2, "home_gardens", None)]),
]  # fmt: skip


def agriculture_2002(ctx: Context) -> Out:
    name = "agriculture-census-2002"
    files = ctx.files("dcs", name)
    labels = district_names(ctx.catalog)
    frames: list[pd.DataFrame] = []
    checks, notes, unknown = [], [], set()
    for file, mark, width, columns in AGRI_TABLES:
        content = files[file].path.read_text(encoding="utf-8", errors="replace")
        table = next(t for t in html_tables(content) if len(t) > 12 and mark in " ".join(c for r in t[:3] for c in r if len(c) < 200))  # fmt: skip
        rows: dict[str, list[float]] = {}
        for row in table:
            label = re.sub(r"^\d+\. ?", "", row[0])
            if len(row) == width + 1 and _number(row[1].replace("-", "0")) >= 0:
                if label in labels:
                    rows[labels[label]] = [0.0 if c == "-" else _number(c) for c in row[1:]]
                else:
                    unknown.add(label)
        printed = list(rows.get("LK", []))
        gaps = national_gaps(rows, lambda t: max(3, 0.0005 * t)) if printed else {}
        used = {i for i, _, _ in columns}
        checks.append((f"{file}, '{mark}': districts add up to the printed total", bool(printed) and not used & set(gaps), f"{len(rows) - 1} districts; wrong: " + (", ".join(f"column {i + 1} {printed[i]:,.0f} against {g:,.0f}" for i, g in gaps.items() if i in used) or "none")))  # fmt: skip
        for i, indicator, part in columns:
            frames += emit(layer_of(name, files[file]), indicator, {"2002": {g: v[i] for g, v in rows.items()}}, f"Census of Agriculture 2002, web table with '{mark}'", part, specs=EVERY, data_nature="census_count", collection_method="enumeration", time_support="snapshot")  # fmt: skip
    checks.append(("every district name is known", not unknown, f"unknown: {sorted(unknown) or 'none'}"))  # fmt: skip
    notes += [
        "Estates are holdings of 20 acres or more. Areas stay in acres, as printed. The home-garden page gives plants and animals in holdings below 40 perches only.",
        "**The middle is missing:** the links to the main smallholding tables are broken, so these figures must not be added up to a district total.",
        "A district with no row reported none of that kind, or was not listed. The source does not say which.",
        "Held but not built: tea by age, rubber by clone and coconut by pattern of planting.",
        "Totals that the districts do not add up to are withheld.",
    ]  # fmt: skip
    return Out(name, pd.concat(frames), notes, checks)


# --- Openly licensed and global sources -----------------------------------------------------------


def displacement(ctx: Context) -> Out:
    name = "disaster-displacement"
    files = ctx.files("idmc", name)
    events: Any = pd.read_csv(files["events.csv"].path)
    years: Any = pd.read_csv(files["years.csv"].path)
    frames: list[pd.DataFrame] = []
    for hazard, rows in [("all", events), *events.groupby("hazard_type_name")]:
        by = rows.groupby("year").new_displacement.sum()
        values = {str(y): {"LK": float(v)} for y, v in by.items()}
        frames += emit(layer_of(name, files["events.csv"]), "disaster_displacements", values, "events.csv, new_displacement summed over the year", {"hazard": str(hazard).lower().replace(" ", "_")}, specs=EVERY, data_nature="official_estimate", collection_method="admin_register", how="events added up by year")  # fmt: skip
    still = {str(r.year): {"LK": float(r.total_displacement)} for r in years.itertuples()}
    frames += emit(layer_of(name, files["years.csv"]), "conflict_displaced_people", still, "years.csv, total_displacement", specs=EVERY, data_nature="official_estimate", collection_method="admin_register", time_support="snapshot")  # fmt: skip
    table = events.drop(columns=["iso3", "country_name"]).assign(snapshot_sha256=files["events.csv"].sha256)  # fmt: skip
    table.to_parquet(ctx.out_dir / name / "events.parquet", index=False)
    backwards = int((pd.to_datetime(events.end_date) < pd.to_datetime(events.start_date)).sum())
    per_year = events.groupby("year").size()
    return Out(name, pd.concat(frames), [
        f"{len(events)} events, {events.year.min()} to {events.year.max()}, kept in `events.parquet`. National only: the source gives no district.",
        f"**Not a clean trend in the number of events:** {per_year.iloc[0]} in {per_year.index[0]}, {per_year.iloc[-1]} in {per_year.index[-1]}. Small events are recorded more fully in recent years.",
        "Displacements are movements, not people. One person can be counted twice.",
        f"{backwards} events end before they start in the source (a wrong year). Their dates are kept as given; the year column is used.",
    ], [("event years and dates agree", bool((pd.to_datetime(events.start_date).dt.year == events.year).all()), f"{len(events)} events"),
        ("no event without a figure", int(events.new_displacement.isna().sum()) == 0, f"{int(events.new_displacement.isna().sum())} blank")])  # fmt: skip


def ports(ctx: Context) -> Out:
    name = "port-activity"
    held = ctx.files("imf-portwatch", name)["daily-ports.csv"]
    d: Any = pd.read_csv(held.path)
    d["day"] = d.pop("date").str[:10]
    twice = int(d.duplicated(["portid", "day"]).sum())
    kinds = ["container", "dry_bulk", "general_cargo", "roro", "tanker"]
    gap = int((d[[f"portcalls_{k}" for k in kinds]].sum(axis=1) != d.portcalls).sum())
    measures = [c for c in d.columns if c.startswith(("portcalls", "import", "export"))]
    d = d[["portid", "portname", "day", "year", *measures]].assign(snapshot_sha256=held.sha256)
    d.to_parquet(ctx.out_dir / name / "daily.parquet", index=False)
    grouped = d.groupby(["portid", "portname", "year"])
    yearly = grouped[measures].sum().assign(days=grouped.size()).reset_index()
    yearly.assign(snapshot_sha256=held.sha256).to_parquet(ctx.out_dir / name / "yearly.parquet", index=False)  # fmt: skip
    calls = yearly.pivot(index="portname", columns="year", values="portcalls")
    lines = "; ".join(f"{p}: " + ", ".join(f"{y} {int(v):,}" for y, v in r.items() if pd.notna(v)) for p, r in calls.iterrows())  # fmt: skip
    span = d.groupby("portid").day.agg(["min", "max", "count"])
    whole = all((pd.Timestamp(r["max"]) - pd.Timestamp(r["min"])).days + 1 == r["count"] for _, r in span.iterrows())  # fmt: skip
    return Out(name, pd.DataFrame(), [
        f"Ship calls a year. {lines}. {d.year.max()} runs to {d.day.max()} only.",
        "Kept as tables by port (`daily.parquet`, `yearly.parquet`), not as values of a district.",
        "Ship calls come from ships' position signals. Import and export tonnes are model estimates, not customs figures.",
        "The IMF's own terms apply and could not be opened. Private until they are read.",
    ], [("one row for each port and day, no day missing", twice == 0 and whole, f"{len(d):,} rows, {twice} repeated"),
        ("ship types add up to all calls", gap == 0, f"{gap} days differ")])  # fmt: skip


def flood_buildings(ctx: Context) -> Out:
    name = "colombo-flood-buildings-2025"
    held = ctx.files("microsoft-ai-for-good", name)["buildings-2025-11-30.gpkg"]
    d = gpd.read_file(held.path, columns=["damaged", "unknown_pct"], engine="pyogrio")
    points = gpd.GeoDataFrame(d.drop(columns=d.geometry.name), geometry=d.geometry.to_crs(METRIC).centroid, crs=METRIC)  # fmt: skip
    seen = points.unknown_pct.fillna(1) < 0.5
    flagged = seen & (points.damaged == 1)
    examined, _, outside = _count(ctx, gpd.GeoDataFrame(points[seen].reset_index(drop=True)))
    marked, _, _ = _count(ctx, gpd.GeoDataFrame(points[flagged].reset_index(drop=True)))
    totals = ctx.hierarchy.total(examined), ctx.hierarchy.total(marked)
    # A single building must never be singled out: small divisions are left out.
    use = [i for i, v in enumerate(totals[0]) if v >= 10 and ctx.hierarchy.ids[i] != "LK" and len(ctx.hierarchy.ids[i]) > 4]  # fmt: skip
    small = sum(1 for i, v in enumerate(totals[0]) if 0 < v < 10)
    ids = [ctx.hierarchy.ids[i] for i in use]
    frames: list[pd.DataFrame] = []
    for status, values in (("examined", totals[0]), ("marked_affected", totals[1])):
        frames += emit(Layer(name, [held], "building", held.path.name), "flood_marked_buildings", {"2025": dict(zip(ids, values[use], strict=True))}, held.path.name, {"status": status}, specs=EVERY, period="2025-11-30", start="2025-11-30", end="2025-11-30", time_support="observed_around", collection_method="satellite_observation", data_nature="modelled_estimate", how="building centres in GN divisions")  # fmt: skip
    return Out(name, pd.concat(frames), [
        f"{len(d):,} buildings in the file; {int((~seen).sum()):,} mostly hidden (by cloud or missing image) and left out; {int(flagged.sum()):,} of {int(seen.sum()):,} marked as affected; {outside:,} outside every GN division.",
        "An AI prediction from one image. The authors say it needs checking on the ground. Being marked does not mean damaged, and not being marked does not mean dry.",
        f"GN divisions and larger only, never a building. {small} places with fewer than 10 examined buildings are left out.",
        "No district or national figure: the image covers only part of them. A DS division may also be covered only in part, so read the two counts together.",
    ], [("marks are only 0 or 1", set(d.damaged.dropna().unique()) <= {0, 1}, str(sorted(d.damaged.dropna().unique()))),
        ("under 1% of examined buildings outside every division", outside < 0.01 * seen.sum(), f"{outside:,}")])  # fmt: skip


def oil_palm(ctx: Context) -> Out:
    name = "oil-palm-2019"
    held = ctx.files("zenodo", name)["oil-palm-2019.zip"]
    folder = ctx.out_dir / name / "cache"  # the tiles sit in a zip inside the zip
    inner = folder / f"{held.sha256[:12]}.zip"
    if not inner.exists():
        folder.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(held.path) as z:
            inner.write_bytes(z.read("oil_palm_map.zip"))
    reducer = zonal.ClassAreas(len(ctx.zones), np.arange(256).clip(0, 4), 5)
    tiles = []
    for tile in sorted(zipfile.ZipFile(inner).namelist()):
        if tile.endswith(".tif"):
            with rasterio.open(f"zip://{inner}!{tile}") as src:
                if _covers_sri_lanka(src):
                    zonal.walk([src], ctx.zones, reducer)
                    tiles.append(tile.rsplit("/", 1)[-1])
    table = reducer.table() / 1e4
    frames: list[pd.DataFrame] = []
    kinds = {"industrial": ctx.hierarchy.total(table[:, 1]), "smallholder": ctx.hierarchy.total(table[:, 2])}  # fmt: skip
    kinds["all"] = kinds["industrial"] + kinds["smallholder"]
    for kind, values in kinds.items():
        frames += emit(Layer(name, [held], "grid-10m", held.path.name), "oil_palm_area", {"2019": dict(zip(ctx.hierarchy.ids, values, strict=True))}, f"oil_palm_map, tiles {', '.join(tiles)}", {"kind": kind}, specs=EVERY, time_support="snapshot", collection_method="satellite_observation", data_nature="modelled_estimate", how="zonal sum over GN divisions")  # fmt: skip
    k = ctx.hierarchy.ids.index("LK")
    at = {i: float(v) for i, v in zip(ctx.hierarchy.ids, kinds["all"], strict=True) if len(i) == 4 and v >= 1}  # fmt: skip
    return Out(name, pd.concat(frames), [
        f"Sri Lanka: {kinds['all'][k]:,.0f} ha, of which industrial {kinds['industrial'][k]:,.0f} ha. By district: " + ", ".join(f"{g} {v:,.0f}" for g, v in sorted(at.items(), key=lambda x: -x[1])) + ".",
        "Closed canopy only: palms younger than about three years are missed. Places without a mapped tile show zero because the authors found no oil palm in that tile.",
        "**Do not use by district.** About half of the area falls in the coconut districts (Puttalam, Kurunegala, Gampaha), which suggests that coconut was mistaken for oil palm. No official oil palm area by district is held to test this.",
    ], [("tiles over Sri Lanka were found", bool(tiles), ", ".join(tiles) or "none"),
        ("only classes 1, 2 and 3 appear", float(table[:, 4].sum()) == 0, f"other codes: {table[:, 4].sum():,.0f} ha")])  # fmt: skip


def seagrass_report(ctx: Context) -> Out:
    name = "seagrass-mapping-2026"
    held = ctx.files("jncc", name)["seagrass-mapping-2026.pdf"]
    text = " ".join(text_of(x) for page in lines_of(ctx, name, "seagrass-mapping-2026") for x in page)  # fmt: skip
    found = re.search(r"best performing model was (\d+) ?km", text)
    checks = [("the report states 540 square kilometres", bool(found) and found is not None and found[1] == "540", found[0] if found else "not found")]  # fmt: skip
    value = float(found[1]) * 100 if found else NAN
    frames = emit(layer_of(name, held), "seagrass_area", {"2025": {"LK": value}}, "Report, summary: total seagrass extent", specs=EVERY, period="2025", start="2020-01-01", end="2025-05-01", time_support="observed_around", collection_method="satellite_observation", data_nature="modelled_estimate")  # fmt: skip
    return Out(name, pd.concat(frames), [
        "One national figure from the report. The map file itself was not found, so there is nothing by district.",
        "Images of 2020 to 2025 were combined, down to 20 m depth. The report gives an overall accuracy of 69.6%.",
        "The global 10 m map held as `global-seagrass-10m` gives about 480 square kilometres. The two differ in method, so the gap is not change.",
    ], checks)  # fmt: skip


def service_areas(ctx: Context) -> Out:
    name = "agrarian-service-areas"
    files = ctx.files("agrarian-development", name)
    parts = [gpd.read_file(h.path, engine="pyogrio") for _, h in sorted(files.items())]
    areas = gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), crs="EPSG:4326")
    areas["area_id"] = [f"LK-ASC-{i:04d}" for i in areas.FID]
    shapes = gpd.GeoDataFrame(areas[["area_id"]], geometry=areas.geometry.make_valid().to_crs(METRIC))  # fmt: skip
    gn = ctx.gn()
    pairs = gpd.sjoin(gn, shapes, predicate="intersects")[["geography_id", "area_id", "index_right"]]  # fmt: skip
    left = gn.geometry.loc[pairs.index].reset_index(drop=True)
    right = shapes.geometry.loc[pairs.index_right].reset_index(drop=True)
    size = gn.geometry.area.loc[pairs.index].to_numpy()
    pairs = pairs.drop(columns="index_right").assign(share=left.intersection(right).area.to_numpy() / size)  # fmt: skip
    pairs = pd.DataFrame(pairs[pairs.share > 0.01])
    best = pairs.sort_values("share", ascending=False).drop_duplicates("geography_id")
    clean = int((best.share >= 0.95).sum())
    folder = ctx.out_dir / name
    pairs.assign(method="overlay_area").to_parquet(folder / "gn_overlap.parquet", index=False)
    kept = areas[["area_id", "FID", "ASC_NAME", "ASC_NO", "ADM2_EN", "ADM2_PCODE", "geometry"]]
    kept.assign(snapshot_sha256=files["areas-1.geojson"].sha256).to_parquet(folder / "areas.parquet", index=False)  # fmt: skip
    double = areas.ASC_NO[areas.ASC_NO.duplicated()].tolist()
    blank = int(areas.ASC_NAME.fillna("").str.strip().eq("").sum())
    missing = len(gn) - len(best)
    return Out(name, pd.DataFrame(), [
        f"{len(areas)} areas in {areas.ADM2_PCODE.nunique()} districts, in `areas.parquet`. Ids (`LK-ASC-...`) come from the layer's row number, because the source's own numbers repeat: {double or 'none'}.",
        f"`gn_overlap.parquet` gives the share of each GN division in each area. {clean:,} of {len(gn):,} divisions lie at least 95% inside one area; {missing} touch none.",
        "Who published the layer and on what terms is not known. It looks like the Department of Agrarian Development. Not an official crosswalk, and not in `catalog/geographies/relations/`.",
        "Outlines are simplified to about 10 m by the server, because the full layer could not be fetched whole.",
    ], [("565 areas", len(areas) == 565, f"{len(areas)}"), ("every area has a name", blank == 0, f"{blank} blank"),
        ("95% of GN divisions lie almost wholly in one area", clean >= 0.95 * len(gn), f"{clean / len(gn):.1%}")])  # fmt: skip


BUILDERS: dict[str, Callable[[Context], Out]] = {
    FISHERIES: fisheries,
    "tea-smallholdings": tea,
    "mine-contamination": mines,
    "rubber-planting": rubber,
    "crop-plan-2026": crop_plan,
    CENSUS_2001: census_2001,
    CENSUS_1971: census_1971,
    "agriculture-census-2002": agriculture_2002,
    "disaster-displacement": displacement,
    "port-activity": ports,
    "seagrass-mapping-2026": seagrass_report,
    "colombo-flood-buildings-2025": flood_buildings,
    "oil-palm-2019": oil_palm,
    "agrarian-service-areas": service_areas,
}
NEED_SHAPES = frozenset({"colombo-flood-buildings-2025", "oil-palm-2019", "agrarian-service-areas"})


def build(
    *, raw_root: Path, catalog_root: Path, spine_dir: Path, text_dir: Path, out_dir: Path,
    only: Iterable[str] = (),
) -> list[tuple[Out, list[str]]]:  # fmt: skip
    """``text_dir`` holds ``words/<dataset>/<pdf>.tsv`` from ``scripts/pdf_words.swift``."""
    chosen = list(only) or list(BUILDERS)
    zones: Any = None  # slow to load, and only the maps need the shapes
    hierarchy = Hierarchy([], {}, {})
    if NEED_SHAPES & set(chosen):
        zones = load_zones(spine_dir)
        hierarchy = Hierarchy.from_spine(zones, spine_dir)
    ctx = Context([raw_root.parent], catalog_root, zones, hierarchy, text_dir, out_dir)
    done = []
    for name in chosen:
        folder = out_dir / name
        folder.mkdir(parents=True, exist_ok=True)
        table = folder / "observations.parquet"
        table.unlink(missing_ok=True)  # an earlier build may hold values that are now withheld
        out = BUILDERS[name](ctx)
        errors = check_frame(out.frame) if len(out.frame) else []
        if len(out.frame):
            frame = out.frame
            if name in MODEL_ONLY:
                frame = frame.assign(preferred=False, preferred_reason="Model output; not a fact about the place.")  # fmt: skip
            frame = frame.assign(breakdown=[json.dumps(b) if isinstance(b, dict) else None for b in frame["breakdown"]])  # fmt: skip
            frame.to_parquet(table, index=False)
        (folder / "qa.md").write_text(qa(out, errors), encoding="utf-8")
        done.append((out, errors))
    return done


def write_indicators(catalog_root: Path) -> None:
    for spec in (*SPECS.values(), *ALL_2001.values()):
        text = indicator_yaml(spec).replace("docs/methods/landscape.md", METHOD)
        (catalog_root / "indicators" / f"{spec.id}.yaml").write_text(text, encoding="utf-8")
