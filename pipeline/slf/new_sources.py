# ruff: noqa: E501
"""Official tables, global layers and point series from the 2026-12-23 source scan (private build).

Places join through the spine or through files in ``catalog/geographies``. Police divisions and
fishing districts are not administrative districts, so they keep their own ids and are never added
to a district. Gauges, weather stations and markets are points: they are written as point tables
with the GN division they stand in, never as values for that division. PDF tables are read from word
positions (``scripts/pdf_words.swift``) and every printed total is recomputed.
Method and limits: ``docs/methods/new-sources.md``.
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import zipfile
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

from slf.new_sources_files import GAUGES, PM25_YEARS, WORLDPOP_YEARS
from slf.research_layers import METRIC, Context, Out, _count, _mean, _spec, _year, qa
from slf.spatial import zonal
from slf.spatial.build import Held, Hierarchy, Layer, check_frame, load_zones
from slf.spatial.layers import indicator_yaml

METHOD = "docs/methods/new-sources.md"
MATCHES = ("geographies", "name-matches", "new-sources.csv")
Words = list[tuple[float, str]]
Values = dict[str, dict[str, float]]  # period -> place -> value
YEARS_1419 = ("2019", "2020", "2021", "2022", "2023")
CRIMES = (
    "abduction", "kidnapping", "arson", "mischief", "house_breaking", "grievous_hurt",
    "hurt_by_weapon", "murder", "attempted_murder", "rape_over_16",
    "statutory_rape_with_consent", "statutory_rape_without_consent", "unlawful_assembly",
    "robbery", "unnatural_offence_grave_sexual_abuse", "extortion", "cheating_breach_of_trust",
    "praedial_theft", "cattle_theft", "property_theft", "counterfeiting",
    "offences_against_the_state", "cruelty_to_children", "sexual_exploitation_of_children",
    "procuration_trafficking", "offensive_weapons", "automatic_guns",
    "dangerous_drugs", "obstructing_police",
)  # fmt: skip
CROPS = (
    ("kurakkan", "maize", "sorghum", "meneri", "green_gram", "cowpea", "gingelly", "groundnut"),
    ("manioc", "sweet_potato", "potato", "red_onion", "big_onion", "green_chilli", "mustard", "ginger", "turmeric"),
)  # fmt: skip
CROP_SEASONS = ("2021/22-maha", "2022-yala", "2022/23-maha", "2023-yala")
LIBRARIES = (
    "department",
    "university",
    "school",
    "public",
    "piriven",
    "teacher_training",
    "technical_college",
    "special",
)
VEHICLES = (
    "car", "three_wheeler", "motor_tricycle_van", "commercial", "motor_cycle", "motor_lorry", "prime_mover",
    "lorry_trailer", "ambulance", "motor_hearse", "special_purpose", "dual_purpose", "single_cab",
    "land_vehicle", "land_vehicle_small", "tractor_trailer", "quadricycle", "other_special_purpose",
)  # fmt: skip
FLOOD = {
    "flood_exposed_area": "flooded_area_sqkm",
    "flood_exposed_cropland": "flooded_cropland_sqkm",
    "flood_exposed_people": "flooded_pop_n",
}
ANIMALS = ("buffalo", "cattle", "chicken", "goats", "pigs", "sheep")

_AGRI: dict[str, Any] = {"topic": ("agriculture",)}
_SPECS = [
    _spec("recorded_grave_crimes", "Grave crimes recorded by police", "police-grave-crimes", "count", "cases", 0,
          "Grave crimes recorded in the year, by crime type and police division. Recorded crime depends on reporting and recording, and is not all crime.", topic=("safety",), universe="recorded_crimes", higher_is="neutral"),
    _spec("government_schools", "Government schools", "dcs-statistical-abstract-2024", "count", "schools", 0,
          "Government schools in the district.", topic=("education",), universe="government_schools"),
    _spec("government_school_pupils", "Pupils in government schools", "dcs-statistical-abstract-2024", "count", "pupils", 0,
          "Pupils in government schools in the district.", topic=("education",), universe="government_schools"),
    _spec("government_school_teachers", "Teachers in government schools", "dcs-statistical-abstract-2024", "count", "teachers", 0,
          "Teachers in government schools in the district.", topic=("education",), universe="government_schools"),
    _spec("literacy_rate_10plus", "Literacy rate, 10 years and over", "dcs-statistical-abstract-2024", "share", "percent", 1,
          "People aged 10 and over who are literate, census 2012, by sex.", topic=("education",), universe="population_10plus", aggregation="none"),
    _spec("marine_fish_catch", "Marine fish production", "dcs-statistical-abstract-2024", "count", "tonnes", 0,
          "Marine fish production of the fishing district in the year. Fishing districts are not administrative districts.", universe="marine_fisheries", topic=("economy",)),
    _spec("highland_crop_extent", "Highland crop extent", "dcs-statistical-abstract-2024", "count", "hectares", 1,
          "Area sown with each highland crop in the season.", universe="highland_crops", **_AGRI),
    _spec("paddy_farm_gate_price_samba", "Farm-gate price of paddy (Samba)", "dcs-statistical-abstract-2024", "currency", "rupees per kg", 2,
          "Yearly average price paid to farmers for Samba paddy. Blank where the source prints n.a.", universe="paddy_sales", **_AGRI),
    _spec("new_buildings", "New buildings and additions", "dcs-statistical-abstract-2024", "count", "buildings", 0,
          "Buildings completed in the year: new homes, other new buildings, and additions or alterations.", topic=("housing",), universe="buildings_completed"),
    _spec("new_building_floor_space", "Floor space of new buildings and additions", "dcs-statistical-abstract-2024", "count", "square feet", 0,
          "Floor space of buildings completed in the year, by kind.", topic=("housing",), universe="buildings_completed"),
    _spec("libraries", "Libraries", "dcs-statistical-abstract-2024", "count", "libraries", 0,
          "Libraries of each type.", topic=("education",), universe="libraries"),
    _spec("registered_electors", "Registered electors", "dcs-statistical-abstract-2024", "count", "electors", 0,
          "People on the register of electors, by electoral district and polling division.", topic=("elections",), universe="registered_electors"),
    _spec("municipal_council_employees", "Municipal council employees", "dcs-statistical-abstract-2024", "count", "employees", 0,
          "Employees of the municipal council, provisional, by kind of work.", topic=("government",), universe="local_authority_staff"),
    _spec("municipal_council_members", "Municipal council members", "dcs-statistical-abstract-2024", "count", "members", 0,
          "Members of the municipal council, provisional.", topic=("government",), universe="local_authority_members"),
    _spec("tourist_rooms", "Rooms in registered tourist accommodation", "sltda-tourist-rooms", "count", "rooms", 0,
          "Rooms in accommodation registered with the Sri Lanka Tourism Development Authority. Unregistered places are not counted.", topic=("economy",), universe="registered_tourist_accommodation"),
    _spec("road_length", "Road length by class", "ntc-transport-statistics", "count", "kilometres", 0,
          "Length of class A, B, C and D roads and expressways in the province.", topic=("transport",), universe="classified_roads"),
    _spec("new_vehicle_registrations", "New vehicle registrations", "ntc-transport-statistics", "count", "vehicles", 0,
          "Vehicles registered for the first time in the year, by type. Not vehicles in use.", topic=("transport",), universe="new_vehicle_registrations"),
    _spec("flood_exposed_area", "Flooded area seen by satellite (FAO)", "fao-eve-flood-exposure", "count", "square kilometres", 1,
          "Area estimated as flooded in the ten days, split into seasonal and exceptional water. Clouds hide floods, so read it with the cloud share.", topic=("hazard",), higher_is="worse"),
    _spec("flood_exposed_cropland", "Flooded cropland (FAO)", "fao-eve-flood-exposure", "count", "square kilometres", 1,
          "Cropland estimated as flooded in the ten days.", topic=("hazard",), higher_is="worse"),
    _spec("flood_exposed_people", "People living in flooded areas (FAO estimate)", "fao-eve-flood-exposure", "count", "persons", 0,
          "Modelled number of people whose location was estimated as flooded in the ten days. Not a count of people affected.", topic=("hazard",), universe="population", higher_is="worse"),
    _spec("flood_exposed_livestock", "Livestock in flooded areas (FAO estimate)", "fao-eve-flood-exposure", "count", "animals", 0,
          "Modelled number of animals in areas estimated as flooded in the ten days, by kind.", topic=("hazard",), universe="livestock", higher_is="worse"),
    _spec("flood_cloud_share", "Share of the district hidden by cloud (FAO)", "fao-eve-flood-exposure", "share", "percent", 1,
          "Share of the district the satellite could not see in the ten days because of cloud.", topic=("hazard",), aggregation="none"),
    _spec("road_length_by_surface", "Road length by surface", "heigit-road-surface", "count", "kilometres", 2,
          "Length of OpenStreetMap roads that are paved, unpaved or of unknown surface. Tagged by mappers first, otherwise predicted from street photos.", topic=("transport",), universe="mapped_roads"),
    _spec("species_records_open", "Species records (open licence)", "gbif-occurrence-counts", "count", "records", 0,
          "Located species records under CC0 or CC BY held by GBIF, by class. Shows where observers go, not where species live.", topic=("environment",), universe="species_records"),
    _spec("power_plants_listed", "Power plants listed", "wri-power-plants", "count", "plants", 0,
          "Power plants in the WRI database, by main fuel. An old list: later plants are missing.", topic=("energy",), universe="mapped_features"),
    _spec("power_plant_capacity_listed", "Capacity of listed power plants", "wri-power-plants", "count", "megawatts", 1,
          "Capacity of the power plants in the WRI database, by main fuel.", topic=("energy",), universe="mapped_features"),
    _spec("population_age_sex_modelled", "Population by age and sex (modelled)", "worldpop-age-sex", "count", "persons", 0,
          "WorldPop estimate of people by age group and sex. Modelled from censuses and projections; not a count.", topic=("population",), universe="population"),
    _spec("pm25_satellite", "Fine particles in air, PM2.5 (satellite model)", "satpm-pm25-annual", "mean", "micrograms per cubic metre", 1,
          "Yearly mean PM2.5 near the ground, mean over the place, from satellites, a chemistry model and ground stations.", topic=("environment",), universe="ambient_air", higher_is="worse"),
]  # fmt: skip
SPECS = {s.id: s for s in _SPECS}
MODEL_ONLY = frozenset({"fao-eve-flood-exposure", "worldpop-age-sex", "satpm-pm25-annual"})
POINT_ONLY = frozenset(
    {GAUGES, "worldbank-real-time-prices", "ghcn-daily-stations", "hydroatlas-lka"}
)


# --- PDF tables -----------------------------------------------------------------------------


def read_words(path: Path, tolerance: float = 3) -> dict[int, list[Words]]:
    """Page -> lines from top to bottom, each a list of (left edge, word) from left to right."""
    pages: dict[int, list[tuple[float, float, str]]] = defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        page, left, _, height, word = line.split("\t", 4)
        pages[int(page)].append((float(height), float(left), word))
    out: dict[int, list[Words]] = {}
    for page, words in pages.items():
        lines: list[Words] = []
        last = -1e9
        for height, left, word in sorted(words):
            if height - last > tolerance:
                lines.append([])
            lines[-1].append((left, word))
            last = height
        out[page] = [sorted(line) for line in lines]
    return out


DASHES = "-\u2013"
_CELL = re.compile(r"~|\d[\d,]*\.?\d*|[-\u2013]")


def split_line(line: Words) -> tuple[str, list[float]]:
    """(text before the numbers, the numbers). A dash is zero; n.a. is NaN."""
    text = " ".join(
        w for _, w in line if any((c.isascii() and c.isalnum()) or c in DASHES for c in w)
    )
    text = re.sub(r"\bn\.?a\b\.?", "~", text)
    text = re.sub(r"(?<=\d)\(\d\)", "", text)  # footnote marks such as 7,137(2)
    end = max(
        (
            m.end()
            for m in re.finditer(r"[A-Za-z)©.;]+(?=[\s\d~\u2013-]|$)", text)
            if re.search(r"[A-Za-z)©;]", m[0])
        ),
        default=0,
    )
    cells = [
        float("nan") if c == "~" else 0.0 if c in DASHES else float(c.replace(",", ""))
        for c in _CELL.findall(text[end:])
    ]
    return text[:end].strip(), cells


def label_of(text: str, labels: Mapping[str, str]) -> str | None:
    """The longest known label that the text ends with (Sinhala and Tamil names come first)."""
    hits = [x for x in labels if text == x or text.endswith((" " + x, ";" + x))]
    return max(hits, key=len) if hits else None


def load_matches(catalog: Path, scheme: str) -> dict[str, str]:
    with catalog.joinpath(*MATCHES).open(encoding="utf-8") as f:
        return {r["source_label"]: r["geography_id"] for r in csv.DictReader(f) if r["scheme"] == scheme}  # fmt: skip


def table_rows(
    lines: Iterable[Words], labels: Mapping[str, str], width: int
) -> tuple[dict[str, list[float]], list[str]]:
    """Place -> its last ``width`` numbers, and lines with a known label but another width."""
    rows: dict[str, list[float]] = {}
    odd = []
    for line in lines:
        text, cells = split_line(line)
        label = label_of(text, labels)
        if label is None or not cells:
            continue
        if len(cells) != width or labels[label] in rows:
            odd.append(f"{label}: {len(cells)} numbers")
        else:
            rows[labels[label]] = cells
    return rows, odd


def _emit(
    ctx: Context, layer: Layer, indicator: str, values: Values, locator: str,
    breakdown: dict[str, str] | None = None, vintage: str | None = None, **kw: Any,
) -> list[pd.DataFrame]:  # fmt: skip
    frames = []
    for period, by_place in sorted(values.items()):
        ids = sorted(by_place)
        em = Hierarchy(ids, {}, {})
        from slf.spatial.build import Emitter

        out = Emitter(em, specs=SPECS)
        when = _season(period) if period.endswith(("maha", "yala")) else _year(period)
        out.add(
            layer, indicator, np.array([by_place[g] for g in ids], dtype=float),
            **{
                **when, "time_support": "interval_total", "collection_method": "admin_register",
                "data_nature": "administrative_count", "how": "value as published",
                "locator": locator, "first": len(ids), "breakdown": breakdown, **kw,
            },
        )  # fmt: skip
        frames += [f.assign(geography_vintage=vintage) if vintage else f for f in out.frames]
    return frames


def _season(period: str) -> dict[str, str]:
    year = int(period[:4])
    if period.endswith("maha"):
        return {"period": period, "start": f"{year}-09-01", "end": f"{year + 1}-03-31"}
    return {"period": period, "start": f"{year}-04-01", "end": f"{year}-08-31"}


def _admin_layer(dataset: str, held: Held) -> Layer:
    return Layer(dataset, [held], "admin-as-published", held.path.name)


def words_of(ctx: Context, dataset: str, name: str) -> dict[int, list[Words]]:
    path = ctx.held_dir / dataset / f"{Path(name).stem}.tsv"
    if not path.exists():
        raise FileNotFoundError(f"{path}: run scripts/pdf_words.swift first (see {METHOD})")
    return read_words(path)


def fill_blanks(lines: list[Words], width: int) -> list[Words]:
    """Put n.a. where a cell is empty, judged by the left edges of the complete rows."""
    edges = [[x for x, w in line if _CELL.fullmatch(w)] for line in lines]
    full = [e for e in edges if len(e) == width]
    if not full:
        return lines
    columns = np.median(np.array(full), axis=0)
    out = []
    for line, e in zip(lines, edges, strict=True):
        if len(e) == width - 1 == len(split_line(line)[1]):
            near = {int(np.abs(columns - x).argmin()) for x in e}
            if len(near) == width - 1:
                gap = next(i for i in range(width) if i not in near)
                line = sorted([*line, (float(columns[gap]), "n.a.")])
        out.append(line)
    return out


def national_gaps(
    rows: dict[str, list[float]], slack: Callable[[float], float]
) -> dict[int, float]:
    """Columns where the places do not add up to the printed total. Blanks the total there."""
    total = rows["LK"]
    parts = np.nansum([v for g, v in rows.items() if g != "LK"], axis=0)
    gaps = {i: float(p) for i, (p, t) in enumerate(zip(parts, total, strict=True)) if abs(p - t) > slack(t)}  # fmt: skip
    rows["LK"] = [float("nan") if i in gaps else t for i, t in enumerate(total)]
    return gaps


def _adds_up(rows: dict[str, list[float]], total: str, tolerance: float) -> tuple[bool, str]:
    """Whether the columns of the places add up to the printed total row."""
    parts = np.nansum([v for g, v in rows.items() if g != total], axis=0)
    gap = parts - np.array(rows[total])
    worst = float(np.abs(gap).max())
    return worst <= tolerance, f"{len(rows) - 1} places; largest gap {worst:g}"


# --- Official tables ------------------------------------------------------------------------


def police(ctx: Context) -> Out:
    files = ctx.files("sri-lanka-police", "police-grave-crimes")
    labels = load_matches(ctx.catalog, "police")
    frames, notes, checks = [], [], []
    for year in ("2022", "2023"):
        held = files[f"grave-crimes-{year}.pdf"]
        pages = words_of(ctx, "police-grave-crimes", held.path.name)
        rows, odd, unknown = {}, [], []
        for lines in pages.values():
            pending = ""
            for line in lines:
                text, cells = split_line(line)
                if len(cells) == len(CRIMES) + 1:
                    label = label_of(text or pending, labels)
                    if label:
                        rows[labels[label]] = cells
                    else:
                        unknown.append(text or pending)
                elif len(cells) > 20:
                    odd.append(f"{text}: {len(cells)} numbers")
                pending = text
        total = rows.pop("LK")
        width = len(CRIMES)
        across = [g for g, v in rows.items() if sum(v[:width]) != v[width]]
        down = np.array(list(rows.values())).sum(axis=0) - np.array(total)
        checks += [
            (f"{year}: 52 rows read", len(rows) == 52 and not odd and not unknown, f"{len(rows)} rows; other widths {odd or 'none'}; unknown names {unknown or 'none'}"),
            (f"{year}: crime types add up in every row", not across, f"differs in {across or 'none'}"),
            (f"{year}: divisions add up to the printed total", not down.any(), f"{total[width]:,.0f} crimes"),
        ]  # fmt: skip
        layer = _admin_layer("police-grave-crimes", held)
        for i, crime in enumerate(CRIMES):
            frames += _emit(ctx, layer, "recorded_grave_crimes", {year: {g: v[i] for g, v in rows.items()}},
                            f"{held.path.name}, column {i + 1} of 29", {"crime": crime}, "police-2023")  # fmt: skip
        notes.append(
            f"{year}: {total[width]:,.0f} grave crimes in {len(rows)} divisions and units."
        )
    notes += [
        "Seven rows are special units (such as CID and Narcotics), not areas; the match file says which.",
        "Cheating and breach of trust counts cases over Rs 500,000 in 2022 and over Rs 300,000 in 2023, so the two years are not comparable for that type or, strictly, for the total.",
        "No boundary is held, so nothing is shown on a map or joined to a district.",
    ]
    return Out("police-grave-crimes", pd.concat(frames), notes, checks)


def abstract(ctx: Context) -> Out:
    name = "dcs-statistical-abstract-2024"
    files = ctx.files("dcs", name)
    district = load_matches(ctx.catalog, "admin")
    frames: list[pd.DataFrame] = []
    notes: list[str] = []
    checks: list[tuple[str, bool, str]] = []

    def pages(table: str) -> dict[int, list[Words]]:
        return words_of(ctx, name, f"{table}.pdf")

    def lines(table: str) -> list[Words]:
        return [line for page in pages(table).values() for line in page]

    def only(rows: dict[str, list[float]]) -> dict[str, list[float]]:
        return {g: v for g, v in rows.items() if g == "LK" or len(g) == 4}

    def put(table: str, indicator: str, values: Values, column: str, **kw: Any) -> None:
        held = files[f"{table}.pdf"]
        frames.extend(_emit(ctx, _admin_layer(name, held), indicator, values, f"Statistical Abstract 2024, table {table}, {column}", **kw))  # fmt: skip

    # 14.11: a district name, then one line each for schools, pupils and teachers
    years = [str(y) for y in range(2018, 2024)]
    school: dict[str, dict[str, list[float]]] = defaultdict(dict)
    place = None
    for line in lines("14.11"):
        text, cells = split_line(line)
        kind = next((k for k in ("Schools", "Pupils", "Teachers") if text.endswith(k)), None)
        if kind and place and len(cells) == 6:
            school[kind][place] = cells
        elif not cells:
            label = "Sri Lanka" if text.endswith("Total") else label_of(text, district)
            place = district[label] if label else place
    for kind, indicator in (("Schools", "government_schools"), ("Pupils", "government_school_pupils"), ("Teachers", "government_school_teachers")):  # fmt: skip
        printed = school[kind]["LK"]
        gaps = national_gaps(school[kind], lambda t: 0)
        checks.append((f"14.11 {kind.lower()}: 25 districts", len(school[kind]) == 26, f"{len(gaps)} of 6 years do not add up"))  # fmt: skip
        for i, parts in gaps.items():
            notes.append(f"14.11 {kind.lower()}, {years[i]}: districts add up to {parts:,.0f}, the printed total is {printed[i]:,.0f}. National value withheld.")  # fmt: skip
        put("14.11", indicator, {y: {g: v[i] for g, v in school[kind].items()} for i, y in enumerate(years)}, kind)  # fmt: skip

    # 14.2: both sexes, male, female; census 2012 (table 14.1 is on the same page)
    rows, odd = table_rows(lines("14.2"), district, 3)
    checks.append(("14.2: 25 districts and the country", len(rows) == 26, f"{len(rows)} rows; {odd or 'no odd rows'}"))  # fmt: skip
    for i, sex in enumerate(("both", "male", "female")):
        put("14.2", "literacy_rate_10plus", {"2012": {g: v[i] for g, v in rows.items()}}, sex, breakdown={"sex": sex}, data_nature="census_count", collection_method="enumeration", time_support="snapshot")  # fmt: skip
    between = all(min(v[1:]) <= v[0] <= max(v[1:]) for v in rows.values())
    checks.append(("14.2: the rate for both sexes lies between male and female", between, "all rows" if between else "not all rows"))  # fmt: skip

    # 5.34: fishing districts
    fishing = load_matches(ctx.catalog, "fisheries")
    rows, odd = table_rows(lines("5.34"), fishing, 8)
    ok, text = _adds_up(rows, "LK", 6)
    checks.append(("5.34: fishing districts add up to the total", ok and len(rows) == 16, text))
    put("5.34", "marine_fish_catch", {str(2016 + i): {g: v[i] for g, v in rows.items() if g != "LK"} for i in range(8)}, "all columns", vintage="fisheries-2024")  # fmt: skip

    # 5.17: eight pages, two crop groups for each season
    crop_gaps = []
    seen = 0
    for page, page_lines in sorted(pages("5.17").items()):
        season = CROP_SEASONS[(page - 1) // 2]
        head = " ".join(split_line(x)[0] + " " + " ".join(w for _, w in x) for x in page_lines[:14])
        if season.split("-")[1].title() not in head:
            raise ValueError(f"5.17 page {page}: expected {season}")
        group = CROPS[(page - 1) % 2]
        width = next(len(c) for t, c in map(split_line, page_lines) if t.endswith("Sri Lanka"))
        rows, odd = table_rows(fill_blanks(page_lines, width), district, width)
        seen += len(rows)
        if len(rows) != 26 or odd:
            crop_gaps.append(f"page {page}: {len(rows)} rows, {odd}")
        printed = rows["LK"]
        gaps = national_gaps(rows, lambda t: max(15, 0.01 * t))
        for i, crop in enumerate(group[:width]):
            if i in gaps:
                notes.append(f"5.17 {crop}, {season}: districts add up to {gaps[i]:,.0f} ha, the printed total is {printed[i]:,.0f}. National value withheld.")  # fmt: skip
            put("5.17", "highland_crop_extent", {season: {g: v[i] for g, v in rows.items()}}, f"page {page}, {crop}", breakdown={"crop": crop}, data_nature="official_estimate")  # fmt: skip
    checks.append(("5.17: 26 rows on each of 8 pages", seen == 208 and not crop_gaps, f"{seen} rows; {crop_gaps or 'none odd'}"))  # fmt: skip

    # 6.7
    rows, odd = table_rows(lines("6.7"), district, 6)
    total = rows["LK"]
    gaps = national_gaps(rows, lambda t: 0)
    checks.append(("6.7: 25 districts read", len(rows) == 26 and not odd, f"{len(rows)} rows; {odd or 'none odd'}"))  # fmt: skip
    kinds = ("residential", "non_residential", "additions")
    for i, kind in enumerate(kinds):
        for j, indicator in enumerate(("new_buildings", "new_building_floor_space")):
            k = 2 * i + j
            values = {g: v[k] for g, v in rows.items()}
            if k in gaps:
                notes.append(f"6.7 {kind}, {indicator}: districts add up to {gaps[k]:,.0f}, the printed total is {total[k]:,.0f}. National value withheld.")  # fmt: skip
            put("6.7", indicator, {"2023": values}, f"{kind}", breakdown={"kind": kind})
    same = [i for i in range(6) if rows["LK31"][i] == rows["LK32"][i]]
    notes.append(f"6.7: Galle and Matara print identical figures in {len(same)} of 6 columns, which may be a copying error in the source.")  # fmt: skip

    # 7.20: pairs of years for each type, then the total
    rows, odd = table_rows(lines("7.20"), district, 18)
    rows = only(rows)
    printed = rows["LK"]
    across = [g for g, v in rows.items() if sum(v[0:16:2]) != v[16]]
    notes.append(f"7.20: the types do not add up to the printed total in {len(across)} of 26 rows, by up to 10. The total is not used.")  # fmt: skip
    gaps = national_gaps(rows, lambda t: 0)
    checks.append(
        ("7.20: 25 districts", len(rows) == 26, f"{len(gaps)} of 18 columns do not add up")
    )
    for k, parts in gaps.items():
        if k < 16:
            notes.append(f"7.20 {LIBRARIES[k // 2]}: districts add up to {parts:,.0f}, the printed total is {printed[k]:,.0f}. National value withheld.")  # fmt: skip
    if all(v[j] == v[j + 1] for g, v in rows.items() if g != "LK" for j in range(0, 18, 2)):
        notes.append("7.20: the source prints the same figure for 2022 and 2023 in every cell, so the two years are one count, not a trend.")  # fmt: skip
    for i, kind in enumerate(LIBRARIES):
        put("7.20", "libraries", {y: {g: v[2 * i + j] for g, v in rows.items()} for j, y in enumerate(("2022", "2023"))}, kind, breakdown={"type": kind}, time_support="snapshot")  # fmt: skip

    # 8.5
    rows, odd = table_rows(lines("8.5"), district, 5)
    rows = only(rows)
    national = next(c for t, c in map(split_line, lines("8.5")) if t.endswith("Average"))
    held_out = [g for g, v in rows.items() if np.nanmax([*v, 0]) > 200]
    checks.append(("8.5: 25 districts, prices in a believable range", len(rows) == 25 and not held_out and not odd, f"{len(rows)} rows; {int(np.isnan(list(rows.values())).sum())} blanks"))  # fmt: skip
    put("8.5", "paddy_farm_gate_price_samba", {y: {"LK": national[i], **{g: v[i] for g, v in rows.items()}} for i, y in enumerate(YEARS_1419)}, "all columns", time_support="interval_mean", data_nature="survey_estimate", collection_method="sample_survey")  # fmt: skip

    # 15.1: municipal councils
    council = load_matches(ctx.catalog, "la")
    rows, odd = table_rows(_joined(lines("15.1")), council, 7)
    total = rows.pop("LK")
    checks.append(("15.1: 24 councils read", len(rows) == 24 and not odd, f"{len(rows)} rows; {odd or 'none odd'}"))  # fmt: skip
    gaps = np.sum(list(rows.values()), axis=0) - np.array(total)
    notes.append("15.1: sum of councils minus printed total: " + ", ".join(f"{n} {g:+,.0f}" for n, g in zip(("area", "voters", "members", "clerical", "technical", "other", "all staff"), gaps, strict=True)) + ".")  # fmt: skip
    across = [g for g, v in rows.items() if sum(v[3:6]) != v[6]]
    for i, work in enumerate(("administrative", "technical", "other", "all"), start=3):
        put("15.1", "municipal_council_employees", {"2023": {g: float("nan") if g in across else v[i] for g, v in rows.items()}}, work, breakdown={"work": work}, vintage="gig-2026-11", time_support="snapshot")  # fmt: skip
    if across:
        notes.append(f"15.1: staff kinds do not add up for {', '.join(across)}; those staff figures are withheld.")  # fmt: skip
    put("15.1", "municipal_council_members", {"2023": {g: v[2] for g, v in rows.items()}}, "members", vintage="gig-2026-11", time_support="snapshot")  # fmt: skip

    _electors(ctx, lines("16.5"), put, notes, checks)
    notes.append("Held but not built: 14.4 to 14.7 (schools by type and grade), 15.3 and 15.4 (provincial and national council totals).")  # fmt: skip
    return Out(name, pd.concat(frames), notes, checks)


def _joined(lines: list[Words]) -> list[Words]:
    """Put a council name printed just above its numbers onto the line with the numbers."""
    out = []
    before = ""
    for line in lines:
        text, cells = split_line(line)
        if cells and len(cells) == 7 and before.endswith("Sri"):
            line = [(0.0, "Sri"), *line]
        out.append(line)
        before = text
    return out


def _electors(
    ctx: Context, lines: list[Words], put: Any, notes: list[str], checks: list[Any]
) -> None:
    """Table 16.5 lists every district, then its polling divisions, in the Commission's own order.

    Names repeat (Matale is a district and a division), so each line must match the unit expected
    at its position, by name or by a reviewed spelling.
    """
    with (ctx.catalog / "geographies/codes/electoral-ec-2024.csv").open(encoding="utf-8") as f:
        codes = {r["geography_id"]: r["external_name"] for r in csv.DictReader(f) if r["code_system"] == "election-commission"}  # fmt: skip
    expected = sorted(codes, key=lambda g: (g[6:8], g.startswith("LK-PD-"), g))
    spelling = {g: name for name, g in load_matches(ctx.catalog, "electoral").items()}
    read = [(t, c) for t, c in map(split_line, lines) if len(c) == 5 and min(c) > 10_000]
    total = next(c for t, c in read if t.endswith("Total"))
    read = [(t, c) for t, c in read if not t.endswith("Total")]
    wrong = [
        f"{t} is not {codes[g]}"
        for (t, _), g in zip(read, expected, strict=False)
        if not _key(t).endswith((_key(codes[g]), _key(spelling.get(g, codes[g]))))
    ]
    rows = {g: c for (_, c), g in zip(read, expected, strict=False)}
    eds = {g: v for g, v in rows.items() if g.startswith("LK-ED-")}
    for g, v in eds.items():
        parts = np.sum([c for p, c in rows.items() if p.startswith(f"LK-PD-{g[6:8]}")], axis=0)
        gap = parts - np.array(v)
        if gap.any():
            notes.append(f"16.5: polling divisions of {codes[g]} minus the district, 2019 to 2023: {', '.join(f'{x:+,.0f}' for x in gap)}.")  # fmt: skip
    checks.append(("16.5: 22 districts and 160 polling divisions, every name as expected", len(read) == len(expected) == 182 and not wrong, f"{len(read)} lines; {wrong or 'no mismatch'}"))  # fmt: skip
    checks.append(("16.5: electoral districts add up to the total", bool((np.sum(list(eds.values()), axis=0) == np.array(total)).all()), f"{total[-1]:,.0f} electors in 2023"))  # fmt: skip
    put("16.5", "registered_electors", {y: {"LK": total[i], **{g: v[i] for g, v in rows.items()}} for i, y in enumerate(YEARS_1419)}, "all columns", vintage="ec-2024", time_support="snapshot")  # fmt: skip


def _key(name: str) -> str:
    return re.sub(r"[^a-z]", "", name.lower())


def tourist_rooms(ctx: Context) -> Out:
    name = "sltda-tourist-rooms"
    files = ctx.files("sltda", name)
    labels = {**load_matches(ctx.catalog, "admin"), "Total": "LK", "Grand Total": "LK"}
    frames, checks, notes = [], [], []
    for year, file, page, width in (
        ("2024", "Annual_Statistical_Report_2024.pdf", 21, 2),
        ("2025", "Year_in_Review_2025_Final_updated_Report_2026_04_02.pdf", 36, 1),
    ):
        lines = words_of(ctx, name, file)[page]
        if year == "2024":  # Table 10, below the province table
            start = next(i for i, line in enumerate(lines) if "10:" in [w for _, w in line])
            lines = lines[start:]
            lines = [[*line, (999.0, "0")] if line and line[0][1] == "Total" else line for line in lines]  # fmt: skip
        rows, odd = table_rows(lines, labels, width)
        rows = {g: v for g, v in rows.items() if g == "LK" or len(g) == 4}
        rooms = {g: v[:1] for g, v in rows.items()}
        ok, text = _adds_up(rooms, "LK", 0)
        checks.append((f"{year}: 25 districts add up to the total", ok and len(rooms) == 26, f"{text}; total {rooms['LK'][0]:,.0f}; {odd or 'no odd rows'}"))  # fmt: skip
        held = files[file]
        frames += _emit(ctx, _admin_layer(name, held), "tourist_rooms", {year: {g: v[0] for g, v in rooms.items()}}, f"{file}, PDF page {page}", time_support="snapshot")  # fmt: skip
    notes.append("The 2025 report prints 55,455 rooms for 2024 in its province table and 53,378 in its category table. The 2024 report's 53,378 is used.")  # fmt: skip
    return Out(name, pd.concat(frames), notes, checks)


def transport(ctx: Context) -> Out:
    name = "ntc-transport-statistics"
    held = ctx.files("ntc", name)["Stat2025-EN.pdf"]
    pages = words_of(ctx, name, held.path.name)
    layer = _admin_layer(name, held)
    frames, notes = [], []
    # Table 3.3: a year on its own line, then one line per class: nine provinces and the island
    roads: dict[str, dict[str, list[float]]] = defaultdict(dict)
    year = ""
    names = {"Class A": "a", "Class B": "b", "Class C": "c", "Class D": "d", "Class E1": "expressway", "ways": "expressway", "Total": "total"}  # fmt: skip
    for page in (38, 39):
        for line in pages[page]:
            words = " ".join(w for _, w in line)
            if re.fullmatch(r"20[12]\d", words):
                year = words
                continue
            if "3.4" in words:
                break
            text, cells = split_line([(x, "E1.") if w == "E1" else (x, w) for x, w in line])
            road = names.get(text.replace("E1.", "E1").replace("Express ways", "ways"))
            if year and road and len(cells) == 10:
                roads[year][road] = cells
            elif year and road:
                notes.append(f"Road length {year}, {road}: {len(cells)} of 10 cells printed; the line is not used.")  # fmt: skip
    held_back = 0
    for y, rows in sorted(roads.items()):
        classes = {k: v for k, v in rows.items() if k != "total"}
        keep = np.zeros(10, dtype=bool)
        if "total" in rows:
            keep = np.abs(np.sum(list(classes.values()), axis=0) - np.array(rows["total"])) <= 3
        held_back += int((~keep).sum())
        for road, cells in classes.items():
            across = abs(sum(cells[:9]) - cells[9]) <= 3
            values = {g: c if keep[i] or across else float("nan") for i, (g, c) in enumerate(zip((*PROVINCES_PRINTED, "LK"), cells, strict=True))}  # fmt: skip
            frames += _emit(ctx, layer, "road_length", {y: values}, f"{held.path.name}, table 3.3, {road}", {"road_class": road}, time_support="snapshot")  # fmt: skip
    notes.append(f"Road length: {held_back} of {10 * len(roads)} year-province columns do not add up to the printed total within 3 km. A figure is kept only if its column or its row adds up; the rest are not_available.")  # fmt: skip
    # Table 4.4
    labels = {**load_matches(ctx.catalog, "admin"), "Grand Total": "LK", "North west": "LK6"}
    rows, odd = table_rows(pages[56], labels, len(VEHICLES) + 1)
    ok, text = _adds_up(rows, "LK", 0)
    bad = [g for g, v in rows.items() if sum(v[:-1]) != v[-1]]
    checks = [
        ("roads: 15 years from 2010 read", len(roads) == 15, f"{len(roads)} years"),
        ("vehicles: provinces add up to the total", len(rows) == 10 and ok, f"{text}; {odd or 'no odd rows'}"),
        ("vehicles: types add up in every row", not bad, f"differs in {bad or 'none'}; {rows['LK'][-1]:,.0f} vehicles"),
    ]  # fmt: skip
    for i, vehicle in enumerate(VEHICLES):
        frames += _emit(ctx, layer, "new_vehicle_registrations", {"2024": {g: v[i] for g, v in rows.items()}}, f"{held.path.name}, table 4.4, column {i + 1}", {"vehicle": vehicle})  # fmt: skip
    notes.append("Not built: bus depots and fleet by SLTB region (table 5.1), because the regions are not provinces or districts.")  # fmt: skip
    return Out(name, pd.concat(frames), notes, checks)


PROVINCES_PRINTED = ("LK1", "LK2", "LK3", "LK4", "LK5", "LK6", "LK7", "LK8", "LK9")


# --- Global layers --------------------------------------------------------------------------


def flood(ctx: Context) -> Out:
    name = "fao-eve-flood-exposure"
    held = ctx.files("fao", name)["global_fao_eve_flood_exposure_adm2.csv"]
    d = pd.concat(c[c.iso3_code == "LKA"] for c in pd.read_csv(held.path, chunksize=100_000, low_memory=False))  # fmt: skip
    spine = _districts(ctx)
    known = d.admin2_pcode.isin(list(spine))
    wrong = sorted({f"{p} {n}" for p, n in zip(d.admin2_pcode, d.gaul2_name, strict=True) if p in spine and _key(str(n)) != _key(spine[p])})  # fmt: skip
    layer = Layer(name, [held], "satellite-10-day", held.path.name)
    frames = []
    d = pd.DataFrame(d[known])
    kinds = ("seasonal", "exceptional")
    columns = [(i, f"{c}_{k}", {"water": k}) for i, c in FLOOD.items() for k in kinds]
    columns += [("flood_exposed_livestock", f"flooded_{a}_n_{k}", {"animal": a, "water": k}) for a in ANIMALS for k in kinds]  # fmt: skip
    columns.append(("flood_cloud_share", "cloud_area_perc", {}))
    for start, end in sorted(set(zip(d.dekad_start, d.dekad_end, strict=True))):
        g = pd.DataFrame(d[d.dekad_start == start])
        for indicator, column, breakdown in columns:
            values = {str(start): dict(zip(g.admin2_pcode, g[column].astype(float), strict=True))}
            frames += _emit(ctx, layer, indicator, values, f"{held.path.name}, column {column}", breakdown or None,
                            period=str(start), start=str(start), end=str(end), time_support="interval_mean",
                            collection_method="satellite_observation", data_nature="modelled_estimate")  # fmt: skip
    dekads = d.dekad_start.nunique()
    total = d.assign(gap=(d.flooded_area_sqkm_seasonal + d.flooded_area_sqkm_exceptional - d.flooded_area_sqkm_total).abs())  # fmt: skip
    worst = d.groupby("dekad_start").flooded_area_sqkm_exceptional.sum().sort_values()
    return Out(name, pd.concat(frames), [
        f"{dekads} ten-day periods, {d.dekad_start.min()} to {d.dekad_end.max()}.",
        f"Most exceptional flooding: {worst.iloc[-1]:,.0f} km² in the ten days from {worst.index[-1]}.",
        f"Cloud hid more than half the district in {int((d.cloud_area_perc > 50).sum())} of {len(d)} district-periods.",
        f"District names spelled differently from the spine (codes are used, not names): {', '.join(wrong) or 'none'}.",
        "People and animals are modelled from population maps. They are not counts of anyone affected.",
    ], [
        ("every row has a spine district code", bool(known.all()) and d.admin2_pcode.nunique() == 25, f"{d.admin2_pcode.nunique()} districts, {int((~known).sum())} rows dropped"),
        ("each district appears once in every period", len(d) == 25 * dekads, f"{len(d)} rows"),
        ("seasonal and exceptional area add up", float(total.gap.max()) <= 0.11, f"largest gap {total.gap.max():.2f} km²"),
    ])  # fmt: skip


def _districts(ctx: Context) -> dict[str, str]:
    names = load_matches(ctx.catalog, "admin")
    first: dict[str, str] = {}
    for label, g in names.items():
        if len(g) == 4:
            first.setdefault(g, label)
    return first


def road_surface(ctx: Context) -> Out:
    import pyogrio

    name = "heigit-road-surface"
    held = ctx.files("heigit", name)["heigit_lka_roadsurface_lines.gpkg"]
    lines = pyogrio.read_dataframe(held.path, columns=["osm_id", "combined_surface_osm_priority"])
    lines = lines.set_geometry(lines.geometry.force_2d()).to_crs(METRIC)
    whole = float(lines.length.sum()) / 1000
    gn = ctx.gn()
    pairs = gpd.sjoin(lines, gn, predicate="intersects")
    parts = lines.geometry.loc[pairs.index].reset_index(drop=True).intersection(gn.geometry.loc[pairs.index_right].reset_index(drop=True)).length.to_numpy() / 1000  # fmt: skip
    surface = pairs.combined_surface_osm_priority.fillna("unknown").to_numpy()
    layer = Layer(name, [held], "line-osm", f"{held.path.name}, combined_surface_osm_priority")
    em = _emitter(ctx)
    totals = {}
    for kind in ("paved", "unpaved", "unknown"):
        chosen = surface == kind
        per_gn = np.bincount(pairs.index_right[chosen], weights=parts[chosen], minlength=len(gn))
        values = ctx.hierarchy.total(per_gn)
        totals[kind] = float(values[ctx.hierarchy.ids.index("LK")])
        em.add(layer, "road_length_by_surface", values, **_year(2024), time_support="snapshot",
               collection_method="crowd_mapped", breakdown={"surface": kind}, how="length inside GN divisions")  # fmt: skip
    inside = sum(totals.values())
    return Out(name, pd.concat(em.frames), [
        f"{len(lines):,} road pieces, {whole:,.0f} km; {inside:,.0f} km inside GN divisions.",
        "Length, km: " + ", ".join(f"{k} {v:,.0f}" for k, v in totals.items()) + f". The surface is unknown for {totals['unknown'] / inside:.0%}, so do not quote a paved share without saying so.",
        "OpenStreetMap includes tracks and private roads, so the length is far more than the official classified network.",
    ], [("almost all length falls in a GN division", 0.97 <= inside / whole <= 1.001, f"{inside / whole:.2%}")])  # fmt: skip


def _emitter(ctx: Context) -> Any:
    from slf.spatial.build import Emitter

    return Emitter(ctx.hierarchy, specs=SPECS)


def species(ctx: Context) -> Out:
    name = "gbif-occurrence-counts"
    held = ctx.files("gbif", name)["counts-by-district.json"]
    data = json.loads(held.path.read_text())
    with (ctx.catalog / "geographies/codes/gadm41-gid1.csv").open(encoding="utf-8") as f:
        codes = {r["external_code"]: r["geography_id"] for r in csv.DictReader(f)}
    classes = {k: v["scientificName"].lower() for k, v in data["classes"].items()}
    counts: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    national = placed = 0
    for key, answer in data["counts"].items():
        code = key.split("|")[0]
        place = "LK" if code == "LK" else codes[code]
        named = 0
        for c in answer["facets"][0]["counts"] if answer["facets"] else []:
            if c["name"] in classes:
                counts[classes[c["name"]]][place] += c["count"]
                named += c["count"]
        counts["other"][place] += answer["count"] - named
        national += answer["count"] if place == "LK" else 0
        placed += answer["count"] if place != "LK" else 0
    layer = Layer(name, [held], "admin-district", held.path.name)
    when = {"period": "2026", "start": "1750-01-01", "end": "2026-12-23", "time_support": "interval_total"}  # fmt: skip
    frames = []
    for group, values in counts.items():
        full = {g: values.get(g, 0.0) for g in ["LK", *codes.values()]}
        frames += _emit(ctx, layer, "species_records_open", {"2026": full}, f"GBIF occurrence search, class {group}", {"class": group}, collection_method="crowd_mapped", **when)  # fmt: skip
    birds = counts["aves"]["LK"]
    return Out(name, pd.concat(frames), [
        f"{national:,} open, located records; {birds / national:.0%} are birds.",
        f"{national - placed:,} records ({1 - placed / national:.1%}) fall in no district, mostly at sea or on the coast; they count only for Sri Lanka.",
        "Non-commercial records are left out. Only counts are held: no record, observer or location of a species.",
        "The period starts in 1750 because records have no lower date limit; 2026 is the year of the count.",
    ], [("all 25 districts answered", len({k.split('|')[0] for k in data['counts']}) == 26, "25 districts and Sri Lanka, two licences")])  # fmt: skip


def power(ctx: Context) -> Out:
    name = "wri-power-plants"
    held = ctx.files("wri", name)["global_power_plant_database.csv"]
    d = pd.read_csv(held.path, low_memory=False)
    d = d[d.country == "LKA"].reset_index(drop=True)
    points = gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.longitude, d.latitude), crs="EPSG:4326")  # fmt: skip
    layer = Layer(name, [held], "point", f"{held.path.name}, country LKA")
    em = _emitter(ctx)
    outside = 0
    for fuel, part in points.groupby("primary_fuel"):
        part = gpd.GeoDataFrame(part.reset_index(drop=True))
        counts, placed, out = _count(ctx, part)
        outside += out
        ids = {g: i for i, g in enumerate(ctx.gn().geography_id)}
        mw = np.zeros(len(ids))
        for g, c in zip(placed.geography_id, part.capacity_mw, strict=True):
            if isinstance(g, str):
                mw[ids[g]] += float(c)
        for indicator, values in (("power_plants_listed", counts), ("power_plant_capacity_listed", mw)):  # fmt: skip
            em.add(layer, indicator, ctx.hierarchy.total(values), **_year(2018), time_support="observed_around",
                   collection_method="admin_register", data_nature="official_estimate", breakdown={"fuel": str(fuel).lower()}, how="points inside GN divisions")  # fmt: skip
    return Out(name, pd.concat(em.frames), [
        f"{len(d)} plants, {d.capacity_mw.sum():,.0f} MW: " + ", ".join(f"{k} {v}" for k, v in d.primary_fuel.value_counts().items()) + ".",
        f"{outside} plants fall in no GN division and are not counted.",
        "The period 2018 is approximate: the file gives no single survey year ❓.",
    ], [("at least 90% of plants fall in a GN division", outside <= 0.1 * len(d), f"{len(d) - outside} of {len(d)}")])  # fmt: skip


def _age_job(job: tuple[str, list[str]]) -> tuple[list[str], list[np.ndarray], Any, Any]:
    path, names = job
    bands = []
    crs = transform = None
    with zipfile.ZipFile(path) as z:
        for n in names:
            with rasterio.MemoryFile(z.read(n)) as memory, memory.open() as d:
                a = d.read(1).astype(float)
                bands.append(np.where((a == d.nodata) | ~np.isfinite(a) | (a < 0), 0, a))
                crs, transform = d.crs, d.transform
    return names, bands, crs, transform


def age_sex(ctx: Context) -> Out:
    """1 km cells are given to GN divisions by the share of the cell's land in each, then added up."""
    name = "worldpop-age-sex"
    files = ctx.files("worldpop", name)
    keep = [i for i, g in enumerate(ctx.hierarchy.ids) if ctx.hierarchy.level.get(g, 9) <= 3]
    ids = [ctx.hierarchy.ids[i] for i in keep]
    frames, notes, checks = [], [], []
    shares: Any = None
    shape: Any = None
    for year in WORLDPOP_YEARS:
        held = files[f"lka_agesex_structures_{year}_CN_1km_R2025A_UA_v1.zip"]
        with zipfile.ZipFile(held.path) as z:
            names = [n for n in z.namelist() if re.search(r"lka_[fm]_\d\d_", n)]
        _, bands, crs, transform = _age_job((str(held.path), names))
        if shares is None or shape != (bands[0].shape, transform):
            shares, shape = _cell_shares(ctx, bands[0].shape, crs, transform), (bands[0].shape, transform)  # fmt: skip
        layer = Layer(name, [held], "grid-1km", held.path.name)
        people = grid = 0.0
        for n, band in zip(names, bands, strict=True):
            sex, age = re.search(r"lka_([fm])_(\d\d)_", n).groups()  # type: ignore[union-attr]
            per_gn = np.asarray(shares @ band.ravel())
            values = ctx.hierarchy.total(per_gn)[keep]
            people += float(per_gn.sum())
            grid += float(band.sum())
            em = _emitter(ctx)
            em.hierarchy = Hierarchy(ids, {}, {})
            em.add(layer, "population_age_sex_modelled", values, **_year(year), time_support="snapshot", collection_method="model",
                   breakdown={"sex": {"f": "female", "m": "male"}[sex], "age_from": str(int(age))}, locator=f"{held.path.name}, {n}",
                   how="1 km cells shared by land area", first=len(ids))  # fmt: skip
            frames += em.frames
        checks.append((f"{year}: 40 maps, almost everyone placed", len(names) == 40 and people / grid > 0.995, f"{len(names)} maps, {people:,.0f} of {grid:,.0f} people"))  # fmt: skip
        notes.append(f"{year}: {people:,.0f} people.")
    notes.append(
        "The 2024 census counted 21.78 million people 🟡; the 2024 total here is about 6% higher, and districts run from 12% below (Vavuniya) to 24% above (Monaragala). Use the census for how many people live somewhere."
    )
    return Out(name, pd.concat(frames), notes, checks)


def _cell_shares(ctx: Context, shape: tuple[int, int], crs: Any, transform: Any) -> Any:
    """Sparse GN x cell matrix: the share of each cell's land that lies in each GN division."""
    from scipy.sparse import csr_matrix
    from shapely import box

    rows, cols = np.indices(shape)
    a, e = transform.a, transform.e
    x, y = transform.c + cols.ravel() * a, transform.f + rows.ravel() * e
    cells = gpd.GeoDataFrame(geometry=box(x, y + e, x + a, y), crs=crs).to_crs(METRIC)
    gn = ctx.gn()
    pairs = gpd.sjoin(cells, gn, predicate="intersects")
    left = cells.geometry.loc[pairs.index].reset_index(drop=True)
    area = left.intersection(gn.geometry.loc[pairs.index_right].reset_index(drop=True)).area.to_numpy()  # fmt: skip
    m = csr_matrix((area, (pairs.index_right.to_numpy(), pairs.index.to_numpy())), shape=(len(gn), len(cells)))  # fmt: skip
    land = np.asarray(m.sum(axis=0)).ravel()
    scale = np.divide(1.0, land, out=np.zeros_like(land), where=land > 0)
    return m.multiply(scale[None, :]).tocsr()


def pm25(ctx: Context) -> Out:
    name = "satpm-pm25-annual"
    files = ctx.files("satpm", name)
    em = _emitter(ctx)
    national = {}
    for year in PM25_YEARS:
        held = files[f"V6GL03.CNNPM25.AS.{year}01-{year}12.nc"]
        reducer = zonal.Moments(len(ctx.zones), valid=lambda a: np.isfinite(a) & (a > 0) & (a < 1000))  # fmt: skip
        with _window(held.path) as d:
            zonal.walk([d], ctx.zones, reducer, upsample=10, block=512)
        values = _mean(ctx, reducer)
        national[year] = float(values[ctx.hierarchy.ids.index("LK")])
        layer = Layer(name, [held], "grid-1km", f"{held.path.name}, PM25")
        em.add(layer, "pm25_satellite", values, **_year(year), time_support="interval_mean", collection_method="model")  # fmt: skip
    ids = ctx.hierarchy.ids
    last = em.frames[-1].set_index("geography_id").value
    ranked = last.loc[[g for g in ids if ctx.hierarchy.level.get(g) == 2]].sort_values()
    first, final = min(national), max(national)
    return Out(name, pd.concat(em.frames), [
        f"Island mean {national[first]:.1f} in {first} and {national[final]:.1f} in {final}; the highest year is {max(national, key=lambda y: national[y])}.",
        "Mean for Colombo is 18.6 in 2024; the separate Western Province model says 23.8 for 2025. Models differ this much, so use it for patterns, not limits.",
        f"{final}: lowest district {ranked.index[0]} at {ranked.iloc[0]:.1f}, highest {ranked.index[-1]} at {ranked.iloc[-1]:.1f}.",
        "Area mean, not weighted by where people live. The World Health Organization guideline is 5 a year 🟡.",
    ], [("the map is the right way up: a mean for every district", not ranked.isna().any() and len(ranked) == 25, f"{len(ranked)} districts")])  # fmt: skip


class _window:
    """Sri Lanka cut out of an Asia-wide netCDF, as an ordinary north-up raster."""

    def __init__(self, path: Path) -> None:
        from rasterio.windows import from_bounds

        with rasterio.open(path) as top:
            name = next((s for s in top.subdatasets if s.endswith("PM25")), str(path))
        with rasterio.open(name) as d:
            if d.transform.e >= 0:
                raise ValueError(f"{path.name}: rows run south to north")
            w = from_bounds(79.3, 5.7, 82.1, 10.1, d.transform).round_offsets().round_lengths()
            data = d.read(1, window=w).astype("float32")
            profile = {"driver": "GTiff", "height": data.shape[0], "width": data.shape[1], "count": 1,
                       "dtype": "float32", "crs": d.crs or "EPSG:4326", "transform": d.window_transform(w), "nodata": d.nodata}  # fmt: skip
        self.memory = rasterio.MemoryFile()
        with self.memory.open(**profile) as out:
            out.write(data, 1)

    def __enter__(self) -> Any:
        self.dataset = self.memory.open()
        return self.dataset

    def __exit__(self, *_: object) -> None:
        self.dataset.close()
        self.memory.close()


# --- Points ---------------------------------------------------------------------------------


def _write_points(ctx: Context, name: str, places: pd.DataFrame, tables: dict[str, pd.DataFrame]) -> int:  # fmt: skip
    """Write the point list, each with the GN division it stands in, and its series."""
    points = gpd.GeoDataFrame(places, geometry=gpd.points_from_xy(places.longitude, places.latitude), crs="EPSG:4326")  # fmt: skip
    _, placed, outside = _count(ctx, gpd.GeoDataFrame(points.reset_index(drop=True)))
    folder = ctx.out_dir / name
    folder.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(placed.drop(columns="geometry")).to_parquet(folder / "points.parquet", index=False)
    for table, frame in tables.items():
        frame.to_parquet(folder / f"{table}.parquet", index=False)
    return outside


def merge_readings(captures: list[tuple[str, dict[str, Any]]]) -> tuple[pd.DataFrame, int]:
    """One row per reading over all captures; the newest edit wins. Also the number of edits seen."""
    rows = [
        {**f["attributes"], "snapshot_sha256": sha}
        for sha, capture in captures
        for f in capture["features"]
    ]
    d = pd.DataFrame(rows).sort_values("EditDate", kind="stable")
    changed = d.drop_duplicates(["globalid", "water_level", "rain_fall"]).globalid.duplicated().sum()  # fmt: skip
    return d.drop_duplicates("globalid", keep="last"), int(changed)


def gauges(ctx: Context) -> Out:
    folder = ctx.roots[0] / "raw" / "irrigation-department" / GAUGES
    captures = []
    for path in sorted(folder.glob("*/readings.json")):
        meta = json.loads(path.with_name("readings.json.meta.json").read_text())
        captures.append((meta["sha256"], json.loads(path.read_text())))
    d, edits = merge_readings(captures)
    station_file = ctx.files("irrigation-department", GAUGES)["stations.json"]
    stations = pd.DataFrame(f["attributes"] for f in json.loads(station_file.path.read_text())["features"])  # fmt: skip
    stations = stations.rename(columns={"Alert_Level": "alert_level", "Minor_Flood_Level": "minor_flood_level",
                                        "Major_Flood_Level": "major_flood_level", "Unit": "level_unit", "Elivation_m_MSL": "elevation_m_msl"})  # fmt: skip
    stations["basin"] = stations.basin.str.split().str.join(" ")
    stations = stations[["station", "basin", "latitude", "longitude", "level_unit", "alert_level", "minor_flood_level", "major_flood_level", "elevation_m_msl"]]  # fmt: skip
    live = pd.DataFrame({
        "station": d.gauge, "time_utc": pd.to_datetime(d.CreationDate, unit="ms", utc=True).dt.floor("s"),
        "water_level": d.water_level, "rainfall": d.rain_fall, "origin": GAUGES, "snapshot_sha256": d.snapshot_sha256,
    })  # fmt: skip
    old_file = ctx.files("nuuuwan", "nuuuwan-river-levels")["all.json"]
    old = pd.DataFrame(json.loads(old_file.path.read_text()))
    old = pd.DataFrame({
        "station": old.station_name, "time_utc": pd.to_datetime(old.time_ut, unit="s", utc=True),
        "water_level": old.water_level_m, "rainfall": np.nan, "origin": "nuuuwan-river-levels", "snapshot_sha256": old_file.sha256,
    })  # fmt: skip
    joined = live.merge(old, on=["station", "time_utc"], suffixes=("", "_old"))
    factor = joined.water_level_old / joined.water_level.where(joined.water_level != 0)
    agree = float((np.abs(joined.water_level_old - joined.water_level) < 0.006).mean()) if len(joined) else 0.0  # fmt: skip
    feet = factor[joined.station == "Nagalagam Street"].median()
    known = set(stations.station)
    unknown = sorted((set(live.station) | set(old.station)) - known)
    level = pd.concat([live, old]).drop_duplicates(["station", "time_utc"], keep="first")
    # The community copy turns the one gauge read in feet into metres; ours keeps the source unit.
    in_feet = (level.station == "Nagalagam Street") & (level.origin == GAUGES)
    level["water_level_m"] = np.where(in_feet, level.water_level * 0.3048, level.water_level)
    level["water_level_source"] = level.pop("water_level").where(level.origin == GAUGES)
    level = level.sort_values(["station", "time_utc"])
    limits = stations.set_index("station")
    scale = np.where(limits.level_unit.str.strip() == "ft", 0.3048, 1.0)
    alert = level.station.map(limits.alert_level * scale)
    outside = _write_points(ctx, GAUGES, pd.DataFrame(stations), {"readings": level})
    odd = int(((level.water_level_m > 30) | (level.water_level_m < -5)).sum())
    return Out(GAUGES, pd.DataFrame(), [
        f"{len(captures)} capture(s), {len(live):,} readings from {live.time_utc.min():%Y-%m-%d} to {live.time_utc.max():%Y-%m-%d}; {edits} readings changed between captures.",
        f"Community history: {len(old):,} readings from {old.time_utc.min():%Y-%m-%d} to {old.time_utc.max():%Y-%m-%d}. Merged table: {len(level):,} readings, {level.station.nunique()} stations.",
        f"Shared readings: {len(joined):,}; the level is the same within 0.005 in {agree:.1%}. At Nagalagam Street the copy is {feet:.4f} times ours, because that gauge is read in feet.",
        f"Readings at or above the alert level: {int((level.water_level_m >= alert).sum()):,}. These are raw readings and include typing errors: {odd} lie above 30 m or below -5 m. Nothing was removed.",
        f"Gauge names with no entry in the station list: {', '.join(unknown) or 'none'}. Stations in no GN division: {outside}.",
        "Rainfall is kept as printed. The source does not say which hours it covers, so it must not be added up.",
        "Staff account names in the source layer were not collected.",
    ], [
        ("all gauges are in the station list", not unknown, f"{len(known)} stations listed"),
        ("the community copy matches the official readings", len(joined) > 1000 and agree > 0.95, f"{agree:.1%} of {len(joined):,}"),
    ])  # fmt: skip


def weather(ctx: Context) -> Out:
    name = "ghcn-daily-stations"
    files = ctx.files("noaa-ncei", name)
    listed = []
    for line in files["ghcnd-stations.txt"].path.read_text().splitlines():
        if f"{line[:11]}.csv.gz" in files:
            listed.append({"station": line[:11], "name": line[41:71].strip().title(), "latitude": float(line[12:20]),
                           "longitude": float(line[21:30]), "elevation_m": float(line[31:37])})  # fmt: skip
    parts = []
    for station in listed:
        held = files[f"{station['station']}.csv.gz"]
        with gzip.open(held.path, "rt") as f:
            p = pd.read_csv(f, header=None, dtype=str, names=["station", "date", "element", "value", "m", "q", "s", "t"])  # fmt: skip
        parts.append(p.assign(snapshot_sha256=held.sha256))
    d = pd.concat(parts)
    d = pd.DataFrame(d[d.element.isin(["TMAX", "TMIN", "TAVG", "PRCP"])])
    failed = d.q.notna()
    d = pd.DataFrame({"station": d.station, "date": pd.to_datetime(d.date), "element": d.element.str.lower(),
                      "value": d.value.astype(float) / 10, "quality_flag": d.q, "snapshot_sha256": d.snapshot_sha256})  # fmt: skip
    ok = pd.DataFrame(d[d.quality_flag.isna()])
    degrees = pd.DataFrame(ok[ok.element != "prcp"]).value
    wide = pd.DataFrame(ok[ok.element.isin(["tmax", "tmin"])]).pivot_table(index=["station", "date"], columns="element", values="value")  # fmt: skip
    upside = int((wide.tmin > wide.tmax).sum())
    outside = _write_points(ctx, name, pd.DataFrame(listed), {"daily": d})
    days = ok.groupby(["station", "element"]).date.agg(["count", "min", "max"])
    names = {s["station"]: s["name"] for s in listed}
    return Out(name, pd.DataFrame(), [
        f"{len(d):,} daily values from {len(listed)} stations; {int(failed.sum()):,} failed NOAA's quality checks and carry its flag.",
        *(f"{names[s]}, {e}: {r['count']:,} days, {r['min']:%Y-%m-%d} to {r['max']:%Y-%m-%d}" for (s, e), r in days.iterrows()),
        f"Stations in no GN division: {outside}. Temperatures in °C, rain in mm.",
    ], [
        ("six stations", len(listed) == 6, f"{len(listed)}"),
        ("the lowest temperature is not above the highest", upside <= 0.001 * len(wide), f"{upside} of {len(wide):,} days"),
        ("temperatures between -10 and 45 °C", bool(degrees.between(-10, 45).all()), f"{degrees.min():.1f} to {degrees.max():.1f}"),
    ])  # fmt: skip


def prices(ctx: Context) -> Out:
    name = "worldbank-real-time-prices"
    held = ctx.files("worldbank", name)["real-time-food-prices-for-sri-lanka.csv"]
    d = pd.read_csv(held.path, low_memory=False)
    foods = [c.removeprefix("c_") for c in d.columns if c.startswith("c_") and bool(d[c].notna().any()) and c != "c_food_price_index"]  # fmt: skip
    keys = ["geo_id", "mkt_name", "DATES"]
    parts = []
    for food in foods:
        seen = d[food] if food in d else pd.Series(np.nan, index=d.index)
        parts.append(pd.DataFrame({
            "market_id": d.geo_id, "month": d.DATES.astype(str).str[:7], "food": food,
            "price_observed": seen, "price_estimated": d[f"c_{food}"],
        }))  # fmt: skip
    long = pd.concat(parts).dropna(subset=["price_observed", "price_estimated"], how="all")
    long["snapshot_sha256"] = held.sha256
    real = pd.DataFrame(d[d.geo_id.astype(str).str.startswith("gid_") & d.lat.notna()])
    markets = real.drop_duplicates(["geo_id"])[["geo_id", "mkt_name", "adm1_name", "adm2_name", "lat", "lon", "data_coverage", "components"]]  # fmt: skip
    markets = pd.DataFrame(markets).rename(columns={"geo_id": "market_id", "mkt_name": "name", "lat": "latitude", "lon": "longitude"})  # fmt: skip
    average = sorted(set(d.mkt_name) - set(real.mkt_name))
    long = pd.DataFrame(long[long.market_id.isin(list(markets.market_id))])
    outside = _write_points(ctx, name, markets, {"prices": long})
    share = float(long.price_observed.notna().mean())
    twice = int(d.duplicated(keys).sum())
    return Out(name, pd.DataFrame(), [
        f"{len(markets)} markets, {len(foods)} foods with prices ({', '.join(foods)}), {long.month.min()} to {long.month.max()}.",
        f"Only {share:.1%} of {len(long):,} food-months have a price someone collected. The rest are machine-learning estimates; the two are in separate columns.",
        f"Not markets, left out: {', '.join(average) or 'none'}. Markets in no GN division: {outside} (positions are rounded to 0.01 degree).",
        "Prices are in rupees; the unit of each food is in the source's components text, kept with each market.",
        "Overlaps with wfp-food-prices, which this is built from. Prefer that for observed prices.",
    ], [("one row for each market and month", twice == 0, f"{len(real):,} rows, {twice} repeated")])  # fmt: skip


def basins(ctx: Context) -> Out:
    import pyogrio

    name = "hydroatlas-lka"
    files = ctx.files("hydrosheds", name)
    folder = ctx.out_dir / name
    folder.mkdir(parents=True, exist_ok=True)
    notes, checks = [], []
    for file, key, layer in (("lka_basinatlas.gpkg", "HYBAS_ID", "BasinATLAS_v10_lev12"), ("lka_riveratlas.gpkg", "HYRIV_ID", None), ("lka_lakeatlas.gpkg", "Hylak_id", None)):  # fmt: skip
        found = [str(x[0]) for x in pyogrio.list_layers(files[file].path)]
        chosen = [layer] if layer else found
        kind = file.removeprefix("lka_").removesuffix("atlas.gpkg")
        for one in chosen:
            g = pyogrio.read_dataframe(files[file].path, layer=one)
            column = next((c for c in g.columns if c.lower() == key.lower()), None)
            unique = column is not None and bool(g[column].is_unique)
            table = pd.DataFrame(g.drop(columns=g.geometry.name)).assign(snapshot_sha256=files[file].sha256)  # fmt: skip
            suffix = f"-{one.rsplit('_', 1)[-1]}" if len(chosen) > 1 else ""
            table.to_parquet(folder / f"{kind}{suffix}.parquet", index=False)
            checks.append((f"{kind}{suffix}: ids are unique", unique, f"{len(g):,} rows, {table.shape[1]} columns"))  # fmt: skip
    notes += [
        "Values belong to sub-basins, river reaches and lakes, not to districts. No place value is built.",
        "Column names follow the technical document held with the snapshot; units and scale factors are there.",
        "Global model inputs, so they describe broad patterns. The shapes stay in the raw snapshot.",
    ]
    return Out(name, pd.DataFrame(), notes, checks)


BUILDERS: dict[str, Callable[[Context], Out]] = {
    GAUGES: gauges,
    "police-grave-crimes": police,
    "dcs-statistical-abstract-2024": abstract,
    "sltda-tourist-rooms": tourist_rooms,
    "ntc-transport-statistics": transport,
    "fao-eve-flood-exposure": flood,
    "hydroatlas-lka": basins,
    "ghcn-daily-stations": weather,
    "worldbank-real-time-prices": prices,
    "heigit-road-surface": road_surface,
    "gbif-occurrence-counts": species,
    "wri-power-plants": power,
    "worldpop-age-sex": age_sex,
    "satpm-pm25-annual": pm25,
}


def build(
    *,
    raw_root: Path,
    catalog_root: Path,
    spine_dir: Path,
    words_dir: Path,
    out_dir: Path,
    only: Iterable[str] = (),
) -> list[tuple[Out, list[str]]]:
    zones = load_zones(spine_dir)
    ctx = Context([raw_root.parent], catalog_root, zones, Hierarchy.from_spine(zones, spine_dir), words_dir, out_dir)  # fmt: skip
    done = []
    for name in list(only) or list(BUILDERS):
        folder = out_dir / name
        folder.mkdir(parents=True, exist_ok=True)
        out = BUILDERS[name](ctx)
        errors = check_frame(out.frame) if len(out.frame) else []
        if len(out.frame):
            frame = out.frame
            if name in MODEL_ONLY:
                frame = frame.assign(preferred=False, preferred_reason="Model output; not a fact about the place.")  # fmt: skip
            frame = frame.assign(breakdown=[json.dumps(b) if isinstance(b, dict) else None for b in frame["breakdown"]])  # fmt: skip
            frame.to_parquet(folder / "observations.parquet", index=False)
        (folder / "qa.md").write_text(qa(out, errors), encoding="utf-8")
        done.append((out, errors))
    return done


def write_indicators(catalog_root: Path) -> None:
    for spec in SPECS.values():
        text = indicator_yaml(spec).replace("docs/methods/landscape.md", METHOD)
        (catalog_root / "indicators" / f"{spec.id}.yaml").write_text(text, encoding="utf-8")
