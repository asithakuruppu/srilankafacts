"""Fourth December 2026 source scan: what offices and surveys recorded by district (private build).

Public employees by place of work and home, the 2016 health survey, child protection complaints,
prison admissions, computer literacy, a rice map and the Ditwah landslide cells.
Method and limits: ``docs/methods/recorded-tables.md``.
"""

from __future__ import annotations

import csv
import json
import re
import zipfile
from calendar import monthrange
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import rasterio

from slf import handbooks as hb
from slf import sector_tables as st
from slf.new_sources import Words, national_gaps, table_rows
from slf.official_series import Newest, emit, layer_of
from slf.official_series import words as read_pdf_words
from slf.recorded_tables_files import (
    CHILD,
    CHILD_FILES,
    EMPLOYMENT,
    LANDSLIDES,
    LITERACY,
    PRISON_VOLUMES,
    PRISONS,
    RICE_2021,
    SURVEY,
)
from slf.research_layers import Context, Out, _spec, qa
from slf.spatial import zonal
from slf.spatial.build import Held, Hierarchy, Layer, check_frame, load_zones
from slf.spatial.layers import IndicatorSpec, indicator_yaml

METHOD = "docs/methods/recorded-tables.md"
MATCHES = ("geographies", "name-matches", "recorded-tables.csv")
MONTHS = [f"{m:02d}" for m in range(1, 13)]
SMALL = 50  # the survey itself puts figures from 25 to 49 people in brackets
_WORK: dict[str, Any] = {"topic": ("economy",), "universe": "public_employees"}
_HEALTH: dict[str, Any] = {"topic": ("health",)}
_KIDS: dict[str, Any] = {**_HEALTH, "universe": "children_under_5", "higher_is": "worse"}
_WOMEN: dict[str, Any] = {**_HEALTH, "universe": "ever_married_women_15_49"}
_HOMES: dict[str, Any] = {"universe": "households"}
_SURVEYED = "2016 health survey (a sample, so small districts are uncertain)."
_ADMITTED = "It counts admissions, not people: one person can be admitted more than once. It reflects policing and courts as well as offending."


def _dhs(id_: str, name: str, definition: str, **kw: Any) -> IndicatorSpec:
    return _spec(id_, name, SURVEY, "ratio", "percent", 1, f"{definition} {_SURVEYED}", **kw)


_SPECS = [
    _spec("public_employees_by_workplace", "Public employees, by place of work", EMPLOYMENT, "count", "persons", 0,
          "Government and semi-government employees by the place where they work. In 1980 the state corporations were counted in a separate table; coverage differs between censuses.", **_WORK),
    _spec("public_employees_by_home", "Public employees, by permanent home", EMPLOYMENT, "count", "persons", 0,
          "Government and semi-government employees by the district of their permanent home. Some live nearer to work, so this is not proof of daily travel.", **_WORK),
    _spec("public_employees_from_elsewhere", "Public employees whose home is in another district", EMPLOYMENT, "ratio", "percent", 1,
          "Of the public employees working in the district who gave a home district, the share whose permanent home is in another one. Worked out by us from the census table.", **_WORK),
    _spec("public_employees_leaving", "Public employees who work in another district", EMPLOYMENT, "ratio", "percent", 1,
          "Of the public employees with a permanent home in the district, the share who work in another one. Worked out by us from the census table.", **_WORK),
    _spec("public_employees_commuting_in", "Public employees who travel in from another district", EMPLOYMENT, "ratio", "percent", 1,
          "Of the state and provincial employees working in the district, the share who travel to work from another one, 2006. Based on where they stay to travel to work, not on their permanent home. Worked out by us from the census tables.", **_WORK),
    _spec("public_employees_commuting_out", "Public employees who travel out to another district", EMPLOYMENT, "ratio", "percent", 1,
          "Of the state and provincial employees who travel to work from the district, the share who work in another one, 2006. Worked out by us from the census tables.", **_WORK),
    _dhs("dhs_stunting", "Stunted children", "Children under five who are short for their age (below -2 SD of the WHO standard).", **_KIDS),
    _dhs("dhs_wasting", "Wasted children", "Children under five who are thin for their height (below -2 SD of the WHO standard).", **_KIDS),
    _dhs("dhs_child_overweight", "Overweight children", "Children under five who are heavy for their height (above +2 SD of the WHO standard).", **_KIDS),
    _dhs("dhs_underweight", "Underweight children", "Children under five who weigh little for their age (below -2 SD of the WHO standard).", **_KIDS),
    _dhs("dhs_low_birth_weight", "Low birth weight", "Births of the past five years with a recorded weight that were under 2.5 kg.", **{**_KIDS, "universe": "live_births"}),
    _dhs("dhs_child_fever", "Children with recent fever", "Children under five with a fever in the two weeks before the interview.", **_KIDS),
    _dhs("dhs_child_ari", "Children with recent breathing illness", "Children under five with signs of an acute respiratory infection in the two weeks before the interview.", **_KIDS),
    _dhs("dhs_child_diarrhoea", "Children with recent diarrhoea", "Children under five with diarrhoea in the two weeks before the interview.", **_KIDS),
    _dhs("dhs_women_thin", "Thin women", "Ever-married women aged 15 to 49 with a body mass index under 18.5.", higher_is="worse", **_WOMEN),
    _dhs("dhs_women_overweight", "Overweight or obese women", "Ever-married women aged 15 to 49 with a body mass index of 25 or more.", higher_is="worse", **_WOMEN),
    _dhs("dhs_obstetrician_care", "Pregnancy care from an obstetrician", "Women with a birth in the past five years whose best-qualified carer in the last pregnancy was an obstetrician.", **_WOMEN),
    _dhs("dhs_contraception", "Use of contraception", "Married women aged 15 to 49 using any method.", **{**_WOMEN, "universe": "married_women_15_49"}),
    _dhs("dhs_modern_contraception", "Use of modern contraception", "Married women aged 15 to 49 using a modern method.", **{**_WOMEN, "universe": "married_women_15_49"}),
    _dhs("dhs_unmet_need", "Unmet need for family planning", "Married women aged 15 to 49 who want to space or stop births and use no method.", higher_is="worse", **{**_WOMEN, "universe": "married_women_15_49"}),
    _spec("dhs_fertility_rate", "Fertility rate", SURVEY, "ratio", "children per woman", 1,
          f"Children a woman would have at the rates of the three years before the interview. {_SURVEYED}", topic=("population",), universe="women_15_49"),
    _dhs("dhs_women_internet", "Women who used the internet", "Ever-married women aged 15 to 49 who used the internet in the past 12 months.", **{**_WOMEN, "topic": ("connectivity",)}),
    _dhs("dhs_women_employed", "Women in work", "Ever-married women aged 15 to 49 who had worked in the past seven days or had a job.", **{**_WOMEN, "topic": ("economy",)}),
    _dhs("dhs_women_bank_account", "Women using a bank account", "Ever-married women aged 15 to 49 who use an account in a bank or other institution.", **{**_WOMEN, "topic": ("economy",)}),
    _dhs("dhs_women_mobile_phone", "Women with a mobile phone", "Ever-married women aged 15 to 49 who own a mobile phone.", **{**_WOMEN, "topic": ("connectivity",)}),
    _dhs("dhs_mosquito_net", "Homes with a mosquito net", "Households with at least one mosquito net.", **_HEALTH, **_HOMES),
    _dhs("dhs_long_term_illness", "People with a long-term illness", "Household members said to have had the illness in the past 12 months. Not adjusted for age: districts with older people show more.", higher_is="worse", universe="household_members", **_HEALTH),
    _dhs("dhs_tobacco", "Homes where someone uses tobacco", "Households where at least one member has used tobacco, smoked or smokeless.", higher_is="worse", **_HEALTH, **_HOMES),
    _spec("dhs_sample_size", "People or homes behind a survey figure", SURVEY, "count", "respondents", 0,
          "Weighted number of people or households on which each 2016 health survey figure rests.", aggregation="none", universe="survey_respondents", **_HEALTH),
    _spec("child_protection_complaints", "Child protection complaints", CHILD, "count", "complaints", 0,
          "Complaints received by the National Child Protection Authority. They show what was reported, not how much abuse happens: a district with more complaints may simply report more.", topic=("social_protection",), universe="complaints"),
    _spec("remand_admissions", "Prison admissions before trial", PRISONS, "count", "admissions", 0,
          f"Direct admissions of unconvicted prisoners in the year, by district. {_ADMITTED}", topic=("justice",), universe="prison_admissions"),
    _spec("convicted_admissions", "Prison admissions after conviction", PRISONS, "count", "admissions", 0,
          f"Direct admissions of convicted prisoners in the year, by district. {_ADMITTED}", topic=("justice",), universe="prison_admissions"),
    _spec("drug_offender_admissions", "Prison admissions for drug offences", PRISONS, "count", "admissions", 0,
          f"Convicted drug offenders admitted to prison in the year, by district. {_ADMITTED}", topic=("justice",), universe="prison_admissions"),
    _spec("computer_literacy_rate", "Computer literacy", LITERACY, "ratio", "percent", 1,
          "People aged 5 to 69 who can use a computer on their own. A sample survey, by province.", topic=("education",), universe="persons_5_69"),
    _spec("household_computer_ownership", "Homes with a computer", LITERACY, "ratio", "percent", 1,
          "Households with a desktop or laptop computer. A sample survey, by province.", topic=("connectivity",), **_HOMES),
    _spec("rice_area_10m", "Rice land seen by satellite, 2021", RICE_2021, "count", "hectares", 0,
          "Land under rice in 2021 on a 10 m satellite map, by the number of crops in the year. Model output, not the official paddy extent.", topic=("agriculture",)),
    _spec("ditwah_landslide_marked_area", "Land marked as landslide after Cyclone Ditwah", LANDSLIDES, "count", "hectares", 1,
          "Cells marked as landslide on a layer shared by UNESCO. The source gives no method, and the layer covers only part of the island.", topic=("hazard",), higher_is="worse"),
]  # fmt: skip
SPECS = {s.id: s for s in _SPECS}
MODEL_ONLY = frozenset({RICE_2021, LANDSLIDES})


def names(catalog: Path, scheme: str) -> dict[str, str]:
    with catalog.joinpath(*MATCHES).open(encoding="utf-8") as f:
        return {r["source_label"]: r["geography_id"] for r in csv.DictReader(f) if r["scheme"] == scheme}  # fmt: skip


def district_names(catalog: Path) -> dict[str, str]:
    return {**st.district_names(catalog), **names(catalog, "admin")}


def transcribed(ctx: Context, name: str) -> list[dict[str, str]]:
    """Figures typed from page images. Kept off Git: the sources do not allow copying."""
    path = ctx.held_dir / "transcriptions" / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path}: see {METHOD}")
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def turned(path: Path, page: int, gap: float = 5.0) -> list[Words]:
    """Rows of a table printed sideways: a row shares its x, and is read up the page."""
    found = []
    for line in path.read_text(encoding="utf-8").splitlines():
        number, left, right, height, word = line.split("\t", 4)
        if int(number) == page:
            found.append(((float(left) + float(right)) / 2, -float(height), word))
    rows: list[list[tuple[float, str]]] = []
    last = None
    for x, y, word in sorted(found):
        if last is None or x - last > gap:
            rows.append([])
        rows[-1].append((y, word))
        last = x
    return [sorted(r) for r in rows]


def undoubled(lines: list[Words]) -> list[Words]:
    """Some lines hold every word twice, a little apart. Keep one of each."""
    return [
        x[::2] if x and len(x) % 2 == 0 and [w for _, w in x[::2]] == [w for _, w in x[1::2]] else x
        for x in lines
    ]


def adds_up(rows: dict[str, list[float]]) -> tuple[bool, str]:
    """Whether the places add up to the printed total, column by column. Changes nothing."""
    copy = {g: list(v) for g, v in rows.items()}
    total = copy["LK"][:]
    gaps = national_gaps(copy, lambda t: 0.5)
    said = "; ".join(f"column {i + 1}: {total[i]:,.0f} printed, places give {p:,.0f}" for i, p in gaps.items())  # fmt: skip
    return not gaps, said or f"{len(rows) - 1} places"


# --- Public employment census ------------------------------------------------------------------


def _cells(line: Words) -> list[float] | None:
    """Numbers after a row name, with a dash as zero. None if the line holds no numbers."""
    values = [w for _, w in line if re.fullmatch(r"[\d,]+|-", w)]
    return [0.0 if v == "-" else float(v.replace(",", "")) for v in values] or None


def home_to_work(ctx: Context) -> tuple[pd.DataFrame, list[str]]:
    """Table 23 of 2016: rows are the district of work, columns the district of the home."""
    path = ctx.held_dir / "words" / EMPLOYMENT / "final-report-2016.tsv"
    labels = district_names(ctx.catalog)
    order = [
        "Colombo", "Gampaha", "Kalutara", "Kandy", "Matale", "Nuwara Eliya", "Galle", "Matara",
        "Hambantota", "Jaffna", "Mannar", "Vavuniya", "Mullaitivu", "Kilinochchi", "Batticaloa",
        "Ampara", "Trincomalee", "Kurunegala", "Puttalam", "Anuradhapura", "Polonnaruwa",
        "Badulla", "Moneragala", "Ratnapura", "Kegalle",
    ]  # fmt: skip
    ids = [labels[n] for n in order]
    sheets = {127: ["total", *ids[:14]], 128: [*ids[14:], "not_relevant", "not_specified"]}
    table: dict[str, dict[str, float]] = {}
    odd = []
    for page, columns in sheets.items():
        heading = " ".join(w for line in turned(path, page)[:6] for _, w in line)
        wanted = ("Colombo", "Kilinochchi") if page == 127 else ("Batticaloa", "Kegalle")
        if not all(w in heading for w in wanted):
            raise ValueError(f"page {page}: other headings than expected: {heading[:200]}")
        for line in turned(path, page):
            text = " ".join(w for _, w in line)
            name = next((n for n in ("Total", *order) if text.startswith(n + " ")), None)
            cells = _cells(line)
            if name is None or cells is None:
                continue
            if len(cells) != len(columns):
                odd.append(f"p{page} {name}: {len(cells)} numbers")
                continue
            table.setdefault(labels[name], {}).update(zip(columns, cells, strict=True))
    frame = pd.DataFrame(table).T.loc[["LK", *ids]]
    return frame[["total", *ids, "not_relevant", "not_specified"]], odd


def _by_division(ctx: Context) -> tuple[dict[str, tuple[float, float, float]], list[str]]:
    """Table 3.16 of 2016: division -> total, men, women."""
    labels = district_names(ctx.catalog)
    places, own = hb.Places(ctx.catalog), names(ctx.catalog, "ds")
    ends = "|".join(sorted((n for n in labels if n != "Total"), key=len, reverse=True))
    row = re.compile(rf"(?:\d+ )?(.*?) ?\b({ends}) ([\d,]+) ([\d,]+) [\d.]+ ([\d,]+) [\d.]+$")
    found: dict[str, tuple[float, float, float]] = {}
    unknown = []
    pages = read_pdf_words(ctx, EMPLOYMENT, "final-report-2016")
    for page in range(56, 66):
        for line in pages.get(page, []):
            m = row.match(st.text_of(line))
            if not m:
                continue
            key = hb.key(re.sub(r"\(.*?\)", "", m[1]))
            place = own.get(m[1]) or places.names[labels[m[2]]].get(key)
            if place is None or place in found:
                unknown.append(f"{m[1]} ({m[2]}): {m[3]}")
                continue
            found[place] = tuple(float(v.replace(",", "")) for v in m.groups()[2:])  # type: ignore[assignment]
    return found, unknown


def employment(ctx: Context) -> Out:
    files = ctx.files("dcs", EMPLOYMENT)
    held = files["final-report-2016.pdf"]
    layer = layer_of(EMPLOYMENT, held)
    kw: dict[str, Any] = {"specs": SPECS, "time_support": "snapshot", "collection_method": "census", "data_nature": "census_count"}  # fmt: skip
    pages = read_pdf_words(ctx, EMPLOYMENT, "final-report-2016")
    labels = district_names(ctx.catalog)
    frames: list[pd.DataFrame] = []
    checks: list[tuple[str, bool, str]] = []
    notes: list[str] = []

    # By district of work and sex (table 21); by home and sector (table 22). Shares sit between.
    work, odd_work = table_rows(pages[125], labels, 6)
    home, odd_home = table_rows(pages[126], labels, 8)
    for rows, abroad in ((work, True), (home, False)):
        for v in rows.values():
            v[:] = v[::2]
        gap = [t - sum(r[i] for g, r in rows.items() if g != "LK") for i, t in enumerate(rows["LK"])]  # fmt: skip
        what = "work, by sex (626 people work in other countries)" if abroad else "home, by sector (the rest gave no district)"  # fmt: skip
        want = [626, 381, 245] if abroad else [65986, 50622, 4614, 10750]
        checks.append((f"2016 {what}", len(rows) == 26 and gap == want, f"{len(rows) - 1} districts; outside them {gap}"))  # fmt: skip
    for i, sex in enumerate(("all", "male", "female")):
        frames += emit(layer, "public_employees_by_workplace", {"2016": {g: v[i] for g, v in work.items()}}, "Final report 2016, table 21, p. 125", {"sex": sex, "sector": "all"}, **kw)  # fmt: skip
    for i, sector in enumerate(("all", "central_government", "provincial", "semi_government")):
        frames += emit(layer, "public_employees_by_home", {"2016": {g: v[i] for g, v in home.items()}}, "Final report 2016, table 22, p. 126", {"sector": sector}, **kw)  # fmt: skip

    divisions, unknown = _by_division(ctx)
    for i, sex in enumerate(("all", "male", "female")):
        frames += emit(layer, "public_employees_by_workplace", {"2016": {g: v[i] for g, v in divisions.items()}}, "Final report 2016, table 3.16, pp. 56-65", {"sex": sex, "sector": "all"}, **kw)  # fmt: skip
    sums = [sum(v[i] for v in divisions.values()) for i in range(3)]
    checks.append(("2016 divisions add up to the districts", sums == [1109475 - 626, 611448 - 381, 498027 - 245], f"{len(divisions)} divisions, {sums[0]:,.0f} people; not matched: {unknown or 'none'}"))  # fmt: skip

    matrix, odd = home_to_work(ctx)
    ids = [c for c in matrix.columns if len(c) == 4]
    inner = matrix.loc[ids, ids]
    body = matrix.drop(columns=["total", "not_relevant"]).sum(axis=1)
    checks.append(("2016 home-to-work rows add up to the printed totals", bool((body == matrix["total"]).all()), f"{len(matrix)} rows; lines not read: {odd or 'none'}"))  # fmt: skip
    checks.append(("home-to-work agrees with tables 21 and 22", all(matrix.loc[g, "total"] == work[g][0] for g in ids) and all(matrix.loc["LK", g] == home[g][0] for g in ids), "25 districts each way"))  # fmt: skip
    short = (
        matrix.loc["LK", [*ids, "not_specified"]] - matrix.loc[ids, [*ids, "not_specified"]].sum()
    )
    checks.append(("home-to-work columns fall short only by the 626 working abroad", bool((short >= 0).all()) and short.sum() == 626, f"{short.sum():,.0f} people"))  # fmt: skip
    stay = np.diag(inner)
    came = {g: float(v) for g, v in zip(ids, 100 * (1 - stay / inner.sum(axis=1)), strict=True)}
    left = {g: float(v) for g, v in zip(ids, 100 * (1 - stay / inner.sum(axis=0)), strict=True)}
    both = float(100 * (1 - stay.sum() / inner.to_numpy().sum()))
    where = "Final report 2016, table 23, pp. 127-128, home district known"
    frames += emit(layer, "public_employees_from_elsewhere", {"2016": {**came, "LK": both}}, where, **kw, how="worked out from the table")  # fmt: skip
    frames += emit(layer, "public_employees_leaving", {"2016": {**left, "LK": both}}, where, **kw, how="worked out from the table")  # fmt: skip
    long = matrix.drop(columns="total").rename_axis("work_id").reset_index().melt("work_id", var_name="home_id", value_name="employees")  # fmt: skip
    long = long[long.work_id != "LK"].assign(period="2016", dataset_id=EMPLOYMENT, snapshot_sha256=held.sha256, source_locator=where.split(", home")[0], verification="machine_extracted")  # fmt: skip
    long.to_parquet(ctx.out_dir / EMPLOYMENT / "home-to-work.parquet", index=False)

    for part in (older_censuses(ctx, files, kw), stay_to_work(ctx, files, kw)):
        frames += part.frames
        checks += part.checks
        notes += part.notes
    top = sorted(came.items(), key=lambda x: -x[1])[:3]
    return Out(EMPLOYMENT, pd.concat(frames), [
        f"2016: {both:.1f}% of public employees who gave a home district work in another one. Highest by district of work: " + ", ".join(f"{g} {v:.1f}%" for g, v in top) + ".",
        "**A permanent home is not proof of daily travel.** Some employees stay near work. Only the 2006 `commuting` figures are about where people travel from.",
        "2016: 65,986 employees (5.9%) gave no home district. They are in the totals and in `home-to-work.parquet`, not in the shares.",
        *notes,
        "**Before comparing years:** 1980 and 1985 count corporations apart from the public sector; provincial councils appear from 1990; 2006 leaves out the semi-government sector; 2002 calls its figures 'enumerated', and how completely offices replied differs between censuses.",
        "The 1980 figures use the 24 districts of that year (`LK-D80-…`). Jaffna then included Kilinochchi. From 1985 the 25 districts have today's names; small boundary changes since then have not been checked.",
        "1980 to 2006 were read by an AI from page images. No person has checked them. A misread figure would have to be hidden by another to pass the sums.",
        "Held, not built: 1951 (only school and local government staff by district), 2002 and 2006 by division, the other home and stay tables of 1994 to 2006, and the 2024 preliminary report (regional administration only by district).",
        f"Lines with another number of figures in tables 21 and 22 of 2016: {[*odd_work, *odd_home] or 'none'}.",
    ], checks)  # fmt: skip


@dataclass
class Part:
    frames: list[pd.DataFrame] = field(default_factory=list)
    checks: list[tuple[str, bool, str]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


WHOLE = {"state", "provincial", "semi_government"}  # with these three a year is complete


def older_censuses(ctx: Context, files: dict[str, Held], kw: dict[str, Any]) -> Part:
    """District tables of 1980 to 2006, typed from the page images."""
    out = Part()
    typed: Any = pd.DataFrame(transcribed(ctx, "public-employment"))
    for column in ("all", "male", "female"):
        typed[column] = pd.to_numeric(typed[column])
    for (year, table), rows in typed.groupby(["year", "table"], sort=True):
        layer = layer_of(EMPLOYMENT, files[f"final-report-{year}.pdf"])
        labels = {**district_names(ctx.catalog), "Sri Lanka": "LK"}
        if year == "1980":
            labels = {**names(ctx.catalog, "admin-1980"), "Sri Lanka": "LK"}
        page = ", ".join(sorted(set(rows.page)))
        where = f"Final report {year}, PDF p. {page}, read from the page image"
        rows = rows.assign(place=rows.label.map(labels))
        if table == "same_district":
            work = typed[(typed.year == year) & (typed.table == "work")]
            total = work.assign(place=work.label.map(labels)).dropna(subset="place").groupby("place")["all"].sum()  # fmt: skip
            same = rows.groupby("place")["all"].sum()
            share = {str(g): float(100 * (1 - same[g] / total[g])) for g in same.index}
            share["LK"] = float(100 * (1 - same.sum() / total.drop("LK").sum()))
            out.frames += emit(layer, "public_employees_from_elsewhere", {str(year): share}, f"{where}, with the table by place of work", **kw, how="worked out from the tables")  # fmt: skip
            out.notes.append(f"{year}: {share['LK']:.1f}% of public employees did not have their permanent home in the district of work. This counts the under 1% who gave no home, which 2016 leaves out.")  # fmt: skip
            continue
        indicator = (
            "public_employees_by_workplace" if table == "work" else "public_employees_by_home"
        )
        sums: dict[str, dict[str, float]] = {}
        for sector, part in rows.groupby("sector"):
            outside = part[part.place.isna()]
            for sex in ("all", "male", "female"):
                if part[sex].isna().any():
                    continue
                by = {str(g): float(v) for g, v in zip(part.place, part[sex], strict=True) if isinstance(g, str)}  # fmt: skip
                gap = by["LK"] - float(outside[sex].sum()) - sum(v for g, v in by.items() if g != "LK")  # fmt: skip
                count = 24 if year == "1980" else 25
                out.checks.append((f"{year} by {table}, {sector}, {sex}", gap == 0 and len(by) == count + 1, f"{len(by) - 1} districts; " + ("adds up" if gap == 0 else f"the report prints {by['LK']:,.0f}, its districts and others give {by['LK'] - gap:,.0f}")))  # fmt: skip
                if gap:
                    by["LK"] = float("nan")
                split = {"sector": str(sector)} if table == "home" else {"sex": sex, "sector": str(sector)}  # fmt: skip
                if table == "home" and sex != "all":
                    continue
                out.frames += emit(layer, indicator, {str(year): by}, where, split, vintage="admin-1980" if year == "1980" else None, **kw)  # fmt: skip
                for g, v in by.items():
                    sums.setdefault(sex, {}).setdefault(g, 0.0)
                    sums[sex][g] += v
            wrong = part[(part.male + part.female - part["all"]).abs() > 0]
            for r in wrong.itertuples():
                out.notes.append(f"{year} {sector}, {r.label}: men and women do not add up to the total in the report. Kept as printed.")  # fmt: skip
        if set(rows.sector) == WHOLE or set(rows.sector) == {"public", "corporation"}:
            for sex, by in sums.items():
                split = {"sector": "all"} if table == "home" else {"sex": sex, "sector": "all"}
                if table == "home" and sex != "all":
                    continue
                out.frames += emit(layer, indicator, {str(year): by}, where, split, vintage="admin-1980" if year == "1980" else None, **kw, how="sectors added up by us")  # fmt: skip
    return out


def stay_to_work(ctx: Context, files: dict[str, Held], kw: dict[str, Any]) -> Part:
    """2006, tables 31.1 and 31.2: where employees stay to travel to work, against where they work."""
    out = Part()
    held = files["final-report-2006.pdf"]
    labels = {**district_names(ctx.catalog), "Outside Sri Lanka": "outside", "Not specified": "not_specified"}  # fmt: skip
    typed: Any = pd.DataFrame(transcribed(ctx, "public-employment-stay-to-work"))
    typed = typed.assign(employees=pd.to_numeric(typed.employees), stay_id=typed.stay.map(labels), work_id=typed.work.map(labels))  # fmt: skip
    printed: Any = pd.DataFrame(transcribed(ctx, "public-employment"))
    printed = printed[(printed.year == "2006") & (printed.table == "work") & (printed.label != "Sri Lanka")]  # fmt: skip
    groups = [(s, p) for s, p in typed.groupby("sector")]
    for sector, part in [*groups, ("both", typed)]:
        if sector != "both":
            by_work = part.groupby("work_id").employees.sum()
            rows = printed[printed.sector == sector]
            want = {labels[a]: int(b) for a, b in zip(rows.label, rows["all"], strict=True)}  # fmt: skip
            out.checks.append((f"2006 stay-to-work, {sector}: columns add up to the table by place of work", by_work.to_dict() == want, f"{len(want)} columns, {by_work.sum():,} people"))  # fmt: skip
        known = part[part.stay_id.str.startswith("LK") & part.work_id.str.startswith("LK")]
        square = known.pivot_table(index="stay_id", columns="work_id", values="employees", aggfunc="sum", fill_value=0)  # fmt: skip
        stay = np.diag(square)
        both = float(100 * (1 - stay.sum() / square.to_numpy().sum()))
        page = "145 and 148" if sector == "both" else part.page.iloc[0]
        where = f"Final report 2006, PDF p. {page}, read from the page image; place of stay known"
        for indicator, axis in (("public_employees_commuting_in", 0), ("public_employees_commuting_out", 1)):  # fmt: skip
            share = {str(g): float(v) for g, v in zip(square.index, 100 * (1 - stay / square.sum(axis=axis)), strict=True)}  # fmt: skip
            out.frames += emit(layer_of(EMPLOYMENT, held), indicator, {"2006": {**share, "LK": both}}, where, {"sector": str(sector)}, **kw, how="worked out from the table")  # fmt: skip
        out.notes.append(f"2006, {sector} (state and provincial staff only): {both:.1f}% travelled to work from another district.")  # fmt: skip
    table = typed[["sector", "stay_id", "work_id", "employees"]].assign(period="2006", dataset_id=EMPLOYMENT, snapshot_sha256=held.sha256, source_locator="Final report 2006, PDF p. " + typed.page, verification="machine_extracted")  # fmt: skip
    table.to_parquet(ctx.out_dir / EMPLOYMENT / "stay-to-work.parquet", index=False)
    return out


# --- Health survey 2016 ------------------------------------------------------------------------

# Page: table, columns, and (indicator, breakdown, column, column of the sample size).
# Every heading was compared with the page image.
_ILL = ("heart_disease", "high_blood_pressure", "asthma", "diabetes", "high_cholesterol", "kidney_disease")  # fmt: skip
SURVEY_TABLES: dict[int, tuple[str, int, list[tuple[str, dict[str, str] | None, int, int | None]]]] = {
    65: ("3.5", 3, [("dhs_women_internet", None, 1, 2)]),
    66: ("3.6", 3, [("dhs_women_employed", None, 0, 2)]),
    73: ("4.2", 3, [("dhs_fertility_rate", None, 0, None)]),
    89: ("5.4", 18, [("dhs_contraception", None, 0, 17), ("dhs_modern_contraception", None, 1, 17)]),
    100: ("5.11", 12, [("dhs_unmet_need", None, 2, 11)]),
    137: ("9.1", 9, [("dhs_obstetrician_care", None, 0, 8)]),
    156: ("10.1", 4, [("dhs_low_birth_weight", None, 2, 3)]),
    161: ("10.4", 5, [("dhs_child_ari", None, 0, 1)]),
    163: ("10.5", 6, [("dhs_child_fever", None, 0, 1)]),
    164: ("10.6", 2, [("dhs_child_diarrhoea", None, 0, 1)]),
    186: ("11.1", 14, [("dhs_stunting", None, 1, 3), ("dhs_wasting", None, 5, 8), ("dhs_child_overweight", None, 6, 8), ("dhs_underweight", None, 10, 13)]),
    206: ("11.10", 11, [("dhs_women_thin", None, 4, 10), ("dhs_women_overweight", None, 7, 10)]),
    234: ("14.2", 11, [("dhs_mosquito_net", None, 0, 6)]),
    241: ("15.1", 5, [("dhs_women_bank_account", None, 0, 2), ("dhs_women_mobile_phone", None, 1, 2)]),
    248: ("16.1", 10, [("dhs_long_term_illness", {"illness": k}, c, 9) for k, c in zip(_ILL, (0, 1, 2, 4, 6, 7), strict=True)]),
    262: ("16.12", 3, [("dhs_tobacco", {"kind": "smoked"}, 0, 2), ("dhs_tobacco", {"kind": "smokeless"}, 1, 2)]),
}  # fmt: skip


def survey_cell(word: str) -> float | None:
    """A figure; NaN for a star (fewer than 25 people). None if the word is not a figure."""
    if word == "*":
        return float("nan")
    text = word.strip("()").replace(",", "")
    return float(text) if re.fullmatch(r"-?\d+(\.\d+)?", text) else None


def survey_rows(
    lines: list[Words], labels: dict[str, str], width: int
) -> tuple[dict[str, list[float]], list[str]]:
    """The first ``width`` figures after each district name. Text beside the table is ignored."""
    rows: dict[str, list[float]] = {}
    odd = []
    waiting = None  # a name whose figures are printed on the next line
    for line in undoubled(lines):
        text = [w for _, w in line]
        name = next((" ".join(text[:n]) for n in (2, 1) if " ".join(text[:n]) in labels), None)
        cells = [survey_cell(w) for w in (text[len(name.split()):] if name else text)][:width]  # fmt: skip
        full = len(cells) == width and None not in cells
        if name and not cells:
            waiting = name
            continue
        name, waiting = name or (waiting if full else None), None if full else waiting
        if name is None:
            continue
        if not full or labels[name] in rows:
            odd.append(" ".join(text)[:60])
        else:
            rows[labels[name]] = [c for c in cells if c is not None]
    return rows, odd


def survey(ctx: Context) -> Out:
    held = ctx.files("dcs", SURVEY)["dhs-2016.pdf"]
    layer = layer_of(SURVEY, held)
    labels = district_names(ctx.catalog)
    pages = read_pdf_words(ctx, SURVEY, "dhs-2016")
    kw: dict[str, Any] = {"specs": SPECS, "time_support": "observed_around", "collection_method": "sample_survey", "data_nature": "survey_estimate"}  # fmt: skip
    frames: list[pd.DataFrame] = []
    checks: list[tuple[str, bool, str]] = []
    small: dict[str, list[str]] = {}
    for page, (table, width, columns) in SURVEY_TABLES.items():
        rows, odd = survey_rows(pages[page], labels, width)
        titled = any(re.match(rf"Table (Table )?{re.escape(table)}\b", st.text_of(x)) for x in pages[page])  # fmt: skip
        checks.append((f"table {table}: 25 districts and the total", titled and len(rows) == 26, f"p. {page}; lines passed over: {odd or 'none'}"))  # fmt: skip
        where = f"DHS 2016 report, table {table}, PDF p. {page}"
        for indicator, split, column, count in columns:
            values = {g: v[column] for g, v in rows.items()}
            found = emit(layer, indicator, {"2016": values}, where, split, **kw)
            if count is not None:
                n = {g: v[count] for g, v in rows.items()}
                mean = sum(values[g] * n[g] for g in n if g != "LK") / sum(n[g] for g in n if g != "LK")  # fmt: skip
                what = f"{indicator}{' ' + next(iter(split.values())) if split else ''}"
                checks.append((f"{what}: districts average to the printed total", abs(mean - values["LK"]) < 0.25, f"{mean:.2f} against {values['LK']}"))  # fmt: skip
                few = sorted(g for g in n if n[g] < SMALL)
                small[what] = [f"{g} {n[g]:.0f}" for g in few]
                found = [_mark_small(f, few) for f in found]
                frames += emit(layer, "dhs_sample_size", {"2016": n}, where, {"for": indicator, **(split or {})}, **kw)  # fmt: skip
            frames += found
    listed = "; ".join(f"{k}: {', '.join(v)}" for k, v in small.items() if v)
    return Out(SURVEY, pd.concat(frames), [
        "**A sample survey.** The report prints no margin of error by district in these tables. Show `dhs_sample_size` with any figure.",
        f"Figures resting on fewer than {SMALL} people are kept but marked `preferred = false`: {listed}.",
        "Illness is as told by the household and is not adjusted for age.",
        "The fertility table gives no sample size, so its small districts (Mannar, Vavuniya, Mullaitivu, Kilinochchi) cannot be judged.",
        "Not built: domestic violence, HIV knowledge and disability tables (sensitive, decide first), tables 16.2 to 16.6 (ages of people who are ill, not how common an illness is), and about 50 others.",
    ], checks)  # fmt: skip


def _mark_small(frame: pd.DataFrame, places: list[str]) -> pd.DataFrame:
    few = frame.geography_id.isin(places)
    reason = f"Rests on fewer than {SMALL} people in the survey."
    return frame.assign(preferred=frame.preferred & ~few, preferred_reason=frame.preferred_reason.mask(few, reason))  # fmt: skip


# --- Child protection --------------------------------------------------------------------------


def _month(year: int, month: str) -> dict[str, str]:
    last = monthrange(year, int(month))[1]
    return {"period": f"{year}-{month}", "start": f"{year}-{month}-01", "end": f"{year}-{month}-{last}"}  # fmt: skip


def complaints(ctx: Context) -> Out:
    files = ctx.files("ncpa", CHILD)
    labels = district_names(ctx.catalog)
    typed = transcribed(ctx, "child-protection-complaints")
    frames: list[pd.DataFrame] = []
    checks: list[tuple[str, bool, str]] = []
    notes: list[str] = []
    kinds: list[dict[str, Any]] = []
    kw: dict[str, Any] = {"specs": SPECS}
    for year in CHILD_FILES:
        held = files[f"complaints-{year}.pdf"]
        layer = layer_of(CHILD, held)
        read = [r for r in typed if r["year"] == str(year)]
        months = 10 if year == 2026 else 12
        other = 0.0
        if read:
            rows = {labels[r["label"]]: [float(r["value"])] for r in read if r["table"] == "district" and r["label"] in labels}  # fmt: skip
            other = sum(float(r["value"]) for r in read if r["table"] == "district" and r["label"] not in labels)  # fmt: skip
            where = f"PDF p. {read[0]['page'] if read[0]['table'] == 'district' else read[-1]['page']}, read from the page image"  # fmt: skip
            kinds += [{"period": str(year), "type_as_printed": r["label"], "complaints": int(r["value"]), "snapshot_sha256": held.sha256} for r in read if r["table"] == "type"]  # fmt: skip
        else:
            width = 1 if year < 2023 else months + 1
            pages = read_pdf_words(ctx, CHILD, f"complaints-{year}")
            page = min(pages) if year < 2023 else 4 if year == 2023 else 3
            rows, odd = table_rows(undoubled(pages[page]), labels, width)
            where = f"PDF p. {page}"
            for line in pages[page]:
                text = st.text_of(line)
                if re.search(r"Unknown|Not Veryfied", text):
                    other = float(text.split()[-1])
            if odd:
                notes.append(f"{year}: lines read another way: {odd}.")
            if year < 2023:
                kinds += _kinds(pages[page + 1], year, held)
        if year >= 2023:
            for g, v in rows.items():
                if abs(sum(v[:-1]) - v[-1]) > 0.5:
                    notes.append(f"{year} {g}: the months add up to {sum(v[:-1]):,.0f}, but {v[-1]:,.0f} is printed. The printed national total agrees with the months, so their sum is used.")  # fmt: skip
        annual = {g: v[-1] for g, v in rows.items()}
        gap = annual["LK"] - other - sum(v for g, v in annual.items() if g != "LK")
        wrong = [g for g, v in rows.items() if year >= 2023 and g != "LK" and abs(sum(v[:-1]) - v[-1]) > 0.5]  # fmt: skip
        if len(wrong) == 1 and abs(sum(rows[wrong[0]][:-1]) - annual[wrong[0]] - gap) < 0.5:
            annual[wrong[0]] = sum(rows[wrong[0]][:-1])
            gap = 0.0
        checks.append((f"{year}: districts add up to the printed total", len(annual) == 26 and abs(gap) < 0.5, f"{len(annual) - 1} districts, {other:,.0f} without a district, total {annual['LK']:,.0f}, gap {gap:g}"))  # fmt: skip
        if year != 2026:
            frames += emit(layer, "child_protection_complaints", {str(year): annual}, where, **kw)
        if year >= 2023:
            for i in range(months):
                by = {g: v[i] for g, v in rows.items()}
                frames += emit(layer, "child_protection_complaints", {str(year): by}, where, **{**kw, **_month(year, MONTHS[i])})  # fmt: skip
    table = pd.DataFrame(kinds)
    table.to_parquet(ctx.out_dir / CHILD / "complaints-by-type.parquet", index=False)
    totals = {f.period.iloc[0]: float(f[f.geography_id == "LK"].value.iloc[0]) for f in frames if len(f.period.iloc[0]) == 4}  # fmt: skip
    split = table[table.type_as_printed != "Total"].groupby("period").complaints.sum()
    off = [f"{y}: types give {split[y]:,.0f}, {totals[y]:,.0f} is printed" for y in split.index if split[y] != totals[y]]  # fmt: skip
    checks.append(("types add up to the same total as districts, 2010 to 2022", not off and len(split) == 13, "; ".join(off) or f"{len(split)} years"))  # fmt: skip
    return Out(CHILD, pd.concat(frames), [
        "**Complaints, not how much abuse happens.** Agree the wording before showing any of this.",
        "2010 to 2016 and 2022 are pictures. An AI read them by eye, and on-device text recognition read them again: 405 of 415 figures agree. The rest were missed or misread by the recognition, and the totals add up only with the figures used.",
        "2010 has a second row spelt 'Mathara' with 1 case. It is not added to Matara, only counted in the total. 'All Island' (112 in 2022), 'Unknown' and 'Not Verified' complaints have no district.",
        "Types are national and kept as printed in `complaints-by-type.parquet`, 2010 to 2022. The list of types changed in 2012 and in 2023. From 2023 one complaint can count under several types, so types and districts no longer add up to one total; those years are not in the file.",
        "2026 covers January to October, so it has months but no year figure.",
        *notes,
    ], checks)  # fmt: skip


def _kinds(lines: list[Words], year: int, held: Held) -> list[dict[str, Any]]:
    out, waiting = [], ""
    for line in lines:
        text = st.text_of(line)
        m = re.match(r"(.*?)\s*\b(\d+)$", text)
        if "No of complaints" in text or re.search(r"National Child|From 01st", text):
            continue
        if m and (m[1] or waiting):
            out.append({"period": str(year), "type_as_printed": (waiting + m[1]).strip(" \u2010"), "complaints": int(m[2]), "snapshot_sha256": held.sha256})  # fmt: skip
            waiting = ""
        elif re.search(r"[A-Za-z]{4}", text):
            waiting = text + " "
    return out


# --- Prisons -----------------------------------------------------------------------------------


def _prison_table(ctx: Context, volume: int, title: str, width: int) -> tuple[dict[str, list[float]], list[str], int, list[str]]:  # fmt: skip
    """The district table under ``title``, printed upright or sideways: rows, years, page, odd."""
    path = ctx.held_dir / "words" / PRISONS / f"volume-{volume}.tsv"
    pages = read_pdf_words(ctx, PRISONS, f"volume-{volume}")
    labels = district_names(ctx.catalog)
    best: tuple[dict[str, list[float]], list[str], int, list[str]] = ({}, [], 0, [])
    for page in pages:
        if page < 20:
            continue
        for lines in (pages[page], turned(path, page)):
            text = [st.text_of(x) for x in lines]
            at = next((i for i, t in enumerate(text) if re.search(title, t)), None)
            if at is None:
                continue
            rows: dict[str, list[float]] = {}
            odd = []
            for t in text[at:]:
                m = re.match(r"(?:\d+ )?([A-Z][A-Za-z ]*?) ((?:[\d,.]+|-)(?: (?:[\d,.]+|-))*)$", t)
                if not m or m[1] not in labels:
                    continue
                cells = [0.0 if c == "-" else float(c.replace(",", "")) for c in m[2].split()]
                if len(cells) == width and labels[m[1]] not in rows:
                    rows[labels[m[1]]] = cells
                else:
                    odd.append(t[:60])
            years = next((re.findall(r"\b20\d\d\b", t) for t in text[at + 1 :] if re.fullmatch(r"(?:20\d\d ?){3,}", t)), [])  # fmt: skip
            if len(rows) > len(best[0]):
                best = (rows, years, page, odd)
    return best


PRISON_TABLES = (
    ("remand_admissions", r"^DIRECT ADMISSIONS OF UNCONVICTED PRISONERS BY DISTRICTS", 12),
    ("convicted_admissions", r"^DIRECT ADMISSIONS OF CONVICTED PRISONERS BY DISTRICTS, ?RATE", 12),
    ("drug_offender_admissions", r"^DRUG OFFENDERS ACCORDING TO DISTRICTS", 12),
)


def prisons(ctx: Context) -> Out:
    files = ctx.files("department-of-prisons", PRISONS)
    newest = Newest()
    notes: list[str] = []
    checks: list[tuple[str, bool, str]] = []
    outside = {}
    for volume in PRISON_VOLUMES:
        held = files[f"volume-{volume}.pdf"]
        for indicator, title, width in PRISON_TABLES:
            rows, years, page, odd = _prison_table(ctx, volume, title, width)
            drugs = indicator.startswith("drug")
            if not drugs:  # population, admitted, rate and share for each of three years
                rows = {g: v[1::4] for g, v in rows.items()}
            what = f"volume {volume}, {indicator}"
            if len(rows) != 26 or len(years) != (12 if drugs else 3):
                checks.append((what, False, f"{len(rows)} rows, years {years}, p. {page}; {odd}"))
                continue
            parts = np.sum([v for g, v in rows.items() if g != "LK"], axis=0)
            gap = np.array(rows["LK"]) - parts
            if drugs:  # "Other countries" has its own line, so a small remainder is right
                outside[volume] = dict(zip(years, gap, strict=True))
                foreign = _other_countries(ctx, volume, page)
                gap = gap - np.array(foreign)
            bad = [f"{y}: {g:+,.0f}" for y, g in zip(years, gap, strict=True) if abs(g) > 0.5]
            checks.append((what, not bad, f"p. {page}, {years[0]} to {years[-1]}; " + (f"printed total differs from the districts by {', '.join(bad)}" if bad else "adds up")))  # fmt: skip
            where = f"volume {volume}, PDF p. {page}"
            for i, y in enumerate(years):
                by = {g: v[i] for g, v in rows.items()}
                if abs(gap[i]) > 0.5:
                    by["LK"] = float("nan")
                newest.put(indicator, y, by, volume, held, where)
    frames: list[pd.DataFrame] = []
    for indicator, _, _ in PRISON_TABLES:
        frames += newest.frames(PRISONS, indicator, indicator, specs=SPECS)
    notes.append(newest.note("All tables"))
    return Out(PRISONS, pd.concat(frames), [
        "**Admissions, not people, and not crime.** They depend on policing, courts and unpaid fines. Agree the wording before showing any of this.",
        "The volumes do not say whether the district is that of the home, the court or the prison.",
        "A total that the districts do not add up to is withheld for that year if the newest volume has the gap.",
        "Drug offenders: the total also holds people from other countries, who have no district.",
        "Not built: tables by ethnicity, religion, prison and death sentence.",
        *notes,
    ], checks)  # fmt: skip


def _other_countries(ctx: Context, volume: int, page: int) -> list[float]:
    path = ctx.held_dir / "words" / PRISONS / f"volume-{volume}.tsv"
    for lines in (read_pdf_words(ctx, PRISONS, f"volume-{volume}")[page], turned(path, page)):
        for line in lines:
            text = st.text_of(line)
            if text.startswith("Other Countries"):
                cells = text.split()[2:]
                if len(cells) == 12:
                    return [0.0 if c == "-" else float(c.replace(",", "")) for c in cells]
    return [0.0] * 12


# --- Computer literacy -------------------------------------------------------------------------

PROVINCES = ("Western", "Central", "Southern", "Northern", "Eastern", "North Western", "North Central", "Uva", "Sabaragamuwa")  # fmt: skip


def literacy(ctx: Context) -> Out:
    held = ctx.files("dcs", LITERACY)["annual-2024.pdf"]
    ids = {**{p: f"LK{i}" for i, p in enumerate(PROVINCES, 1)}, "Sri Lanka": "LK"}
    pages = read_pdf_words(ctx, LITERACY, "annual-2024")
    kw: dict[str, Any] = {"specs": SPECS, "collection_method": "sample_survey", "data_nature": "survey_estimate", "time_support": "interval_mean"}  # fmt: skip
    frames: list[pd.DataFrame] = []
    checks = []
    for indicator, page, first, table in (("household_computer_ownership", 2, 3, 1), ("computer_literacy_rate", 3, 0, 2)):  # fmt: skip
        rows: dict[str, list[float]] = {}
        for line in pages[page]:
            text = st.text_of(line)
            for name, place in ids.items():
                m = re.match(rf"{name}((?: \d+\.\d){{{first + 3}}})\b", text)
                if m and place not in rows:
                    rows[place] = [float(v) for v in m[1].split()][first : first + 3]
        checks.append((f"{indicator}: nine provinces and the country", len(rows) == 10, f"{len(rows)} rows, Sri Lanka {rows.get('LK')}"))  # fmt: skip
        values = {y: {g: v[i] for g, v in rows.items()} for i, y in enumerate(("2022", "2023", "2024"))}  # fmt: skip
        frames += emit(layer_of(LITERACY, held), indicator, values, f"Annual bulletin 2024, table {table}, PDF p. {page}", **kw)  # fmt: skip
    return Out(LITERACY, pd.concat(frames), [
        "Provinces only. The bulletin gives no margin of error by province.",
        "The bulletin for January to June 2025 is held but not built: half a year is not comparable with the yearly figures.",
    ], checks)  # fmt: skip


# --- Maps --------------------------------------------------------------------------------------


def _areas(ctx: Context, source: Any, classes: int) -> np.ndarray:
    """Hectares by zone and class of a raster whose codes are 0, 1, 2 …"""
    reducer = zonal.ClassAreas(len(ctx.zones), np.arange(256).clip(0, classes), classes + 1)
    zonal.walk([source], ctx.zones, reducer)
    return reducer.table() / 1e4


def _map_frames(ctx: Context, dataset: str, indicator: str, held: Held, table: np.ndarray, period: str, kinds: dict[str, list[int]], grid: str) -> tuple[list[pd.DataFrame], dict[str, np.ndarray]]:  # fmt: skip
    frames: list[pd.DataFrame] = []
    totals = {}
    for kind, columns in kinds.items():
        totals[kind] = ctx.hierarchy.total(table[:, columns].sum(axis=1))
        by = dict(zip(ctx.hierarchy.ids, totals[kind], strict=True))
        frames += emit(Layer(dataset, [held], grid, held.path.name), indicator, {period: by}, held.path.name, {"kind": kind} if len(kinds) > 1 else None, specs=SPECS, time_support="observed_around", collection_method="satellite_observation", data_nature="modelled_estimate", how="zonal sum over GN divisions")  # fmt: skip
    return frames, totals


RICE_KINDS = {"all": [1, 2, 3], "one_crop": [1], "two_crops": [2], "three_crops": [3]}


def _districts(ctx: Context, values: np.ndarray) -> dict[str, float]:
    return {g: float(v) for g, v in zip(ctx.hierarchy.ids, values, strict=True) if len(g) == 4}


def rice_2021(ctx: Context) -> Out:
    held = ctx.files("zenodo", RICE_2021)["sri-lanka.zip"]
    table = np.zeros((len(ctx.zones), 5))
    tiles = [n for n in zipfile.ZipFile(held.path).namelist() if n.endswith(".tif")]
    for tile in tiles:
        with rasterio.open(f"zip://{held.path}!{tile}") as src:
            table += _areas(ctx, src, 4)
    frames, totals = _map_frames(ctx, RICE_2021, "rice_area_10m", held, table, "2021", RICE_KINDS, "grid-10m")  # fmt: skip
    return Out(RICE_2021, pd.concat(frames), [
        f"Sri Lanka: {totals['all'][ctx.hierarchy.ids.index('LK')]:,.0f} ha.",
        *_against_paddy(ctx, {"2021": _districts(ctx, totals["all"])}),
    ], [("twelve tiles", len(tiles) == 12, f"{len(tiles)} tiles"),
        ("only codes 0 to 3 appear", float(table[:, 4].sum()) == 0, f"{table[:, 4].sum():,.0f} ha of other codes")])  # fmt: skip


def _against_paddy(ctx: Context, mapped: dict[str, dict[str, float]]) -> list[str]:
    """Compare with the larger of the two seasons' sown extent in the paddy statistics held."""
    path = ctx.out_dir.parent / "research-panels" / "paddy-district-panel-1979-2026" / "observations.parquet"  # fmt: skip
    if not path.exists():
        return ["Not compared with the paddy statistics: `slf research-panels build` has not been run."]  # fmt: skip
    held: Any = pd.read_parquet(path, columns=["indicator_id", "geography_id", "period", "value", "breakdown"])  # fmt: skip
    held = held[(held.indicator_id == "paddy_sown_extent_ha") & held.geography_id.str.fullmatch(r"LK\d\d")]  # fmt: skip
    notes = []
    for year, by in mapped.items():
        seasons: Any = held[held.period.isin([f"{int(year) - 1}/{year[2:]}-maha", f"{year}-yala"])]
        wide: Any = seasons.groupby(["geography_id", "period"]).value.max().unstack()
        larger = wide.max(axis=1)
        both: Any = pd.DataFrame({"map": pd.Series(by), "official": larger}).dropna()
        if len(both) < 5:
            notes.append(f"{year}: no paddy statistics to compare with.")
            continue
        r = both["map"].corr(both.official, method="spearman")
        ratio = both["map"].sum() / both.official.sum()
        far = (both["map"] / both.official).sort_values()
        notes.append(f"{year}: the map gives {both['map'].sum():,.0f} ha where the paddy statistics give {both.official.sum():,.0f} ha sown in the larger season ({ratio:.0%}), in {len(both)} districts. Rank agreement {r:.2f}. Lowest {far.index[0]} {far.iloc[0]:.0%}, highest {far.index[-1]} {far.iloc[-1]:.0%}.")  # fmt: skip
    return notes


def landslides(ctx: Context) -> Out:
    held = ctx.files("unesco-ihp-wins", LANDSLIDES)["landslides.tif"]
    with rasterio.open(held.path) as src:
        table = _areas(ctx, src, 2)
        cells = int((src.read(1) == 1).sum())
        west, south, east, north = src.bounds
    centre = ctx.zones.frame.geometry.representative_point()
    outside = ~(centre.x.between(west, east) & centre.y.between(south, north)).to_numpy()
    frames, totals = _map_frames(ctx, LANDSLIDES, "ditwah_landslide_marked_area", held, table, "2025", {"all": [1]}, "grid-11m")  # fmt: skip
    # A place the layer does not reach is unknown, not free of landslides.
    unseen = {g for g, out in zip(ctx.hierarchy.ids[: len(outside)], outside, strict=True) if out}
    frame = pd.concat(frames)
    partly = {p for g in unseen for p in (g[:6], g[:4], g[:3])}
    gone = frame.geography_id.isin(unseen | {p for p in partly if p != "LK"})
    frame = frame.assign(value=frame.value.mask(gone), value_status=frame.value_status.mask(gone, "not_available"))  # fmt: skip
    top = sorted(_districts(ctx, totals["all"]).items(), key=lambda x: -x[1])[:5]
    return Out(LANDSLIDES, frame, [
        f"{cells:,} cells marked, {totals['all'][ctx.hierarchy.ids.index('LK')]:,.0f} ha. Most by district: " + ", ".join(f"{g} {v:,.0f}" for g, v in top) + ".",
        f"Places not fully inside the layer have no value ({int(gone.sum()):,} rows). The country figure covers the layer only.",
        "**The source gives no method**, date of image or accuracy. Do not show it as an official count of landslides.",
    ], [("no code other than 0 and 1", float(table[:, 2].sum()) == 0, f"{table[:, 2].sum():,.1f} ha")])  # fmt: skip


BUILDERS: dict[str, Callable[[Context], Out]] = {
    EMPLOYMENT: employment,
    SURVEY: survey,
    CHILD: complaints,
    PRISONS: prisons,
    LITERACY: literacy,
    RICE_2021: rice_2021,
    LANDSLIDES: landslides,
}


def build(
    *, raw_root: Path, catalog_root: Path, spine_dir: Path, out_dir: Path, only: Iterable[str] = ()
) -> list[tuple[Out, list[str]]]:
    """``out_dir`` also holds ``words/`` (from the PDFs) and ``transcriptions/``."""
    chosen = list(only) or list(BUILDERS)
    zones: Any = None
    hierarchy = Hierarchy([], {}, {})
    if MODEL_ONLY & set(chosen):
        zones = load_zones(spine_dir)
        hierarchy = Hierarchy.from_spine(zones, spine_dir)
    ctx = Context([raw_root.parent], catalog_root, zones, hierarchy, out_dir, out_dir)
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
    for spec in SPECS.values():
        text = indicator_yaml(spec).replace("docs/methods/landscape.md", METHOD)
        (catalog_root / "indicators" / f"{spec.id}.yaml").write_text(text, encoding="utf-8")
