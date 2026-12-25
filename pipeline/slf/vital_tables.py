"""Registrar General's vital statistics by district, 1992 to 2022 (private build).

Reads the yearly tables whether they come as PDF text, Excel or pictures typed by eye. Tables by
usual residence are preferred to tables by place of registration, which favour hospital districts.
Method and limits: ``docs/methods/district-tables.md``.
"""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import openpyxl
import pandas as pd

from slf import recorded_tables as rt
from slf.district_tables_files import VITAL
from slf.new_sources import Words, fill_blanks, label_of, read_words, split_line
from slf.official_series import layer_of
from slf.research_layers import Context, Out, _spec, _year
from slf.spatial.build import Emitter, Held, Hierarchy

MATCHES = ("geographies", "name-matches", "district-tables.csv")
OUTSIDE = ("Unknown", "Abroad", "Not Stated", "District Unknown", "Foreigner", "Foreign Country")
SEXES = ("all", "male", "female")
_BIRTHS: dict[str, Any] = {"topic": ("population",), "universe": "live_births"}
_DEATHS: dict[str, Any] = {"topic": ("population",), "universe": "deaths"}
_HOME = "Counted by where the {} usually lived, not by where it was registered."
_PLACE = "Counted where the death was registered, often at a hospital, not where the person lived. Districts with large hospitals show more."
SPECS = {s.id: s for s in [
    _spec("births_by_residence", "Births, by where the mother lives", VITAL, "count", "births", 0,
          "Live births by the mother's usual district of residence.", **_BIRTHS),
    _spec("births_by_mother_age", "Births, by age of mother", VITAL, "count", "births", 0,
          "Live births by the age of the mother. Counted where the birth was registered, often at a hospital, not where the mother lives.", **_BIRTHS),
    _spec("birth_weight_mean", "Average birth weight", VITAL, "ratio", "grams", 0,
          "Average weight of babies at birth, by the mother's usual district of residence.", topic=("health",), universe="live_births"),
    _spec("deaths_by_residence", "Deaths, by where the person lived", VITAL, "count", "deaths", 0,
          "Registered deaths by the person's usual district of residence. " + _HOME.format("person"), **_DEATHS),
    _spec("deaths_by_age", "Deaths, by age", VITAL, "count", "deaths", 0, f"Registered deaths by age group. {_PLACE}", **_DEATHS),
    _spec("infant_deaths_registered", "Deaths of babies under one year", VITAL, "count", "deaths", 0,
          f"Registered deaths of children under one year. {_PLACE}", topic=("health",), universe="infant_deaths", higher_is="worse"),
    _spec("deaths_by_cause", "Deaths, by cause", VITAL, "count", "deaths", 0,
          f"Registered deaths by cause, on the WHO short list of causes. Group headings and their parts are both given, so do not add all rows. {_PLACE}", topic=("health",), universe="deaths", higher_is="worse"),
    _spec("marriage_age_men", "Average age of men at marriage", VITAL, "ratio", "years", 1,
          "Average age of men at registered marriages in the year, first and later marriages together.", topic=("population",), universe="marriages"),
    _spec("marriage_age_women", "Average age of women at marriage", VITAL, "ratio", "years", 1,
          "Average age of women at registered marriages in the year, first and later marriages together.", topic=("population",), universe="marriages"),
    *(_spec(i, n, VITAL, "ratio", u, 1, f"{d} The source does not say whether the district is that of residence or registration.", topic=("health",), universe="live_births", higher_is="worse")
      for i, n, u, d in (
        ("infant_mortality_rate", "Infant death rate", "deaths per 1,000 live births", "Deaths under one year for every 1,000 live births."),
        ("neonatal_mortality_rate", "Newborn death rate", "deaths per 1,000 live births", "Deaths in the first 28 days for every 1,000 live births."),
        ("under_five_mortality_rate", "Under-five death rate", "deaths per 1,000 live births", "Deaths under five years for every 1,000 live births."),
        ("maternal_mortality_ratio", "Maternal death ratio", "deaths per 100,000 live births", "Deaths of women from pregnancy or childbirth for every 100,000 live births. In a small district one death changes it a lot."))),
]}  # fmt: skip
RATES = {
    "infant_mortality_rate": "infant-mortality-rate-by-district-2012-2022xlsx.pdf",
    "neonatal_mortality_rate": "indicators-neonatal-mortality-rate-by-province-and-district-2012-2022.pdf",
    "under_five_mortality_rate": "under-5-mortality-rate-by-distric-2012-2022.pdf",
    "maternal_mortality_ratio": "maternal-mortality-ratio-by-province-and-district-2012-2022.pdf",
}
RATE_YEARS = ("2012", "2013", "2014", "2015", "2019", "2020", "2021", "2022")
MOTHER_AGES = ("under_15", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50_and_over", "not_stated")  # fmt: skip
# Printed figures that cannot be right: the districts then exceed the printed total.
WITHHELD = {
    ("births", "1993", "LK62"): "Puttalam is printed as 33,243, about twice the years around it; the districts then exceed the national total by 18,694",
    ("deaths", "1992", "LK62"): "Puttalam is printed as 5,342, against 3,281 to 3,564 in the next three years; the districts then exceed the national total by 2,081",
    ("infant-deaths", "1994", "LK62"): "Puttalam is printed as 617; the districts then exceed the national total by 402",
}  # fmt: skip
# Suicide, assault and disappearance: the country only, until a health specialist has advised.
NATIONAL_ONLY = {"1-101", "1-102", "disappearance"}


def district_names(catalog: Path) -> dict[str, str]:
    with catalog.joinpath(*MATCHES).open(encoding="utf-8") as f:
        own = {r["source_label"]: r["geography_id"] for r in csv.DictReader(f) if r["scheme"] == "admin"}  # fmt: skip
    return {**{k: v for k, v in rt.district_names(catalog).items() if v == "LK" or len(v) == 4}, **own}  # fmt: skip


def labels(catalog: Path) -> dict[str, str]:
    provinces = {p: f"LK{i}" for i, p in enumerate(rt.PROVINCES, 1)}
    return {
        **district_names(catalog),
        **provinces,
        "Sri Lanka": "LK",
        **dict.fromkeys(OUTSIDE, "outside"),
    }


def lines_of(ctx: Context, held: Held) -> list[tuple[str, Words]]:
    """(page or sheet, cells from left to right) for each line, whatever the file type."""
    name = held.path.name
    if name.endswith(".xlsx"):
        book = openpyxl.load_workbook(held.path, data_only=True)
        return [
            (s.title, [(float(i), " ".join(str(c).split())) for i, c in enumerate(row) if c is not None])
            for s in book for row in s.iter_rows(values_only=True)
        ]  # fmt: skip
    if name.endswith(".xls"):
        rows: dict[tuple[str, int], Words] = defaultdict(list)
        cells = ctx.held_dir / "cells" / VITAL / f"{held.path.stem}.tsv"
        for line in cells.read_text(encoding="utf-8").splitlines():
            sheet, row, column, text = line.split("\t", 3)
            rows[sheet, int(row)].append((float(column), text))
        return [(k[0], v) for k, v in rows.items()]
    pages = read_words(ctx.held_dir / "words" / VITAL / f"{held.path.stem}.tsv")
    return [(str(p), line) for p, lines in pages.items() for line in lines]


def text_of(line: Words) -> str:
    return " ".join(w for _, w in line)


def rows_of(lines: list[tuple[str, Words]], names: dict[str, str], widths: tuple[int, ...]) -> tuple[dict[str, list[float]], list[str]]:  # fmt: skip
    """Place -> numbers. Rows that stand outside the districts are added up under ``outside``."""
    rows: dict[str, list[float]] = {}
    odd = []
    for _, line in lines:
        text, cells = split_line([(x, w) for x, w in line if w not in ("|",)])
        name = label_of(text, names)
        if name is None or not cells:
            continue
        place = names[name]
        if len(cells) not in widths or (place in rows and place != "outside"):
            odd.append(f"{name}: {len(cells)} numbers")
        elif place in rows:
            rows[place] = [a + b for a, b in zip(rows[place], cells, strict=True)]
        else:
            rows[place] = cells
    return rows, odd


def year_in(lines: list[tuple[str, Words]]) -> str:
    """The year in the title: files are checked against it, not trusted by name."""
    head = " ".join(text_of(x) for _, x in lines[:4])
    found = re.findall(r"\b(?:19|20)\d\d\b", head)
    return found[0] if found else ""


def yearly(files: dict[str, Held], *patterns: str) -> dict[str, Held]:
    """Year in the file name -> file; the first pattern that has the year wins."""
    out: dict[str, Held] = {}
    for pattern in patterns:
        for name, held in files.items():
            m = re.fullmatch(pattern, name)
            if m:
                out.setdefault(m[1], held)
    return out


def typed(ctx: Context) -> dict[tuple[str, str], dict[str, list[float]]]:
    path = ctx.held_dir / "transcriptions" / "vital-statistics.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path}: see docs/methods/district-tables.md")
    out: dict[tuple[str, str], dict[str, list[float]]] = defaultdict(dict)
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[r["table"], r["year"]][r["geography_id"]] = [float(r[s]) for s in SEXES]
    return out


def gaps_of(rows: dict[str, list[float]], columns: int) -> list[float]:
    """Printed total less the districts and the rows outside them."""
    parts = np.sum([v[:columns] for g, v in rows.items() if g != "LK"], axis=0)
    return [float(x) for x in np.array(rows["LK"][:columns]) - parts]


class Builder:
    def __init__(self, ctx: Context) -> None:
        self.ctx, self.files = ctx, ctx.files("registrar-general", VITAL)
        self.names = labels(ctx.catalog)
        self.typed = typed(ctx)
        self.frames: list[pd.DataFrame] = []
        self.checks: list[tuple[str, bool, str]] = []
        self.missing: dict[str, list[str]] = defaultdict(list)
        self.kept: dict[tuple[str, str], dict[str, list[float]]] = {}

    def put(self, held: Held, indicator: str, year: str, by: dict[str, float], breakdown: dict[str, str] | None = None, **kw: Any) -> None:  # fmt: skip
        self.put_all(held, indicator, year, [(breakdown, by)], **kw)

    def put_all(self, held: Held, indicator: str, year: str, groups: list[tuple[dict[str, str] | None, dict[str, float]]], **kw: Any) -> None:  # fmt: skip
        """One frame for all breakdowns of a year: building thousands of small ones is slow."""
        where = kw.pop("where", held.path.name)
        flat = [
            (part, g, v) for part, by in groups for g, v in sorted(by.items()) if g != "outside"
        ]
        ids = [g for _, g, _ in flat]
        out = Emitter(Hierarchy(ids, {}, {}), specs=SPECS)
        out.add(
            layer_of(VITAL, held), indicator, np.array([v for *_, v in flat], dtype=float),
            **{**_year(year), "time_support": "interval_total", "collection_method": "admin_register",
               "data_nature": "administrative_count", "how": "value as published",
               "locator": where, "first": len(ids), **kw},
        )  # fmt: skip
        frame = out.frames[0]
        if any(part for part, _ in groups):
            tails = ["".join(f":{k}={v}" for k, v in (part or {}).items()) for part, *_ in flat]
            frame = frame.assign(breakdown=[part for part, *_ in flat], claim_id=frame.claim_id + pd.Series(tails))  # fmt: skip
        self.frames.append(frame)

    def by_sex(self, table: str, indicator: str, years: dict[str, Held], widths: tuple[int, ...], span: tuple[int, ...]) -> None:  # fmt: skip
        """Total, male, female; checks that sexes add up in a row and places in a column."""
        said = []
        good = True
        for year in map(str, span):
            held = years.get(year)
            if held is None:
                self.missing[table].append(f"{year} (no file)")
                continue
            how = "value as published"
            if (table, year) in self.typed:
                rows, how = self.typed[table, year], "typed by eye from a page image"
            else:
                lines = lines_of(self.ctx, held)
                if not lines:
                    self.missing[table].append(f"{year} (picture)")
                    continue
                if year_in(lines) != year:
                    raise ValueError(f"{held.path.name}: title says {year_in(lines)}")
                rows, odd = rows_of(lines, self.names, widths)
                if odd:
                    said.append(f"{year}: lines not read {odd}")
            places = len([g for g in rows if len(g) == 4])
            # Some tables have a fourth column, for sex not known.
            wrong = [g for g, v in rows.items() if v[0] not in (v[1] + v[2], v[1] + v[2] + (v[3] if len(v) > 3 else 0))]  # fmt: skip
            for (t, y, place), why in WITHHELD.items():
                if (t, y) == (table, year):
                    said.append(f"{year}: withheld, {why}")
                    rows[place] = [float("nan")] * len(rows[place])
                    good = False
            gap = [g for g in gaps_of(rows, 3) if not np.isnan(g)]
            if places != 25 or wrong or any(gap):
                good = False
                said.append(f"{year}: {places} districts, gap {gap}, sexes do not add up in {wrong}")  # fmt: skip
            self.kept[table, year] = rows
            self.put_all(held, indicator, year, [({"sex": sex}, {g: v[i] for g, v in rows.items()}) for i, sex in enumerate(SEXES)], how=how)  # fmt: skip
        n = len([k for k in self.kept if k[0] == table])
        self.checks.append((f"{indicator}: {n} years, men and women and all places add up to the printed totals", good, "; ".join(said) or "all years"))  # fmt: skip


def mother_ages(b: Builder) -> None:
    years = yearly(b.files, r"(\d{4})-births?-table2\.7\.pdf")
    years["2021"] = b.files["english-2.7.xlsx"]
    said, good = [], True
    done = 0
    for year in map(str, (*range(1992, 2019), 2021)):
        lines = lines_of(b.ctx, years[year])
        if not lines:
            b.missing["births by age of mother"].append(f"{year} (picture)")
            continue
        if year_in(lines) != year:
            raise ValueError(f"2.7 {year}: title says {year_in(lines)}")
        filled = fill_blanks([x for _, x in lines], 10) if year < "2012" else [x for _, x in lines]
        rows, odd = rows_of([("", x) for x in filled], b.names, (10, 11, 12))
        for line in odd:
            said.append(f"{year}: {line}, row left out")
        width = max(set(map(len, rows.values())), key=[len(v) for v in rows.values()].count)
        rows = {g: v for g, v in rows.items() if len(v) == width}
        wrong = [g for g, v in rows.items() if v[0] != sum(v[1:])]
        said += [f"{year}: {g} has an empty cell" for g, v in rows.items() if np.isnan(v).any()]
        gap = [g for g in gaps_of(rows, width) if g and not np.isnan(g)]
        if wrong or gap or len([g for g in rows if len(g) == 4]) != 25:
            good = False
            said.append(f"{year}: {len(rows)} rows, column gaps {gap}, ages do not add up in {wrong}")  # fmt: skip
        done += 1
        b.put_all(years[year], "births_by_mother_age", year, [({"mother_age": age}, {g: v[i] for g, v in rows.items()}) for i, age in enumerate(MOTHER_AGES[: width - 1], 1)])  # fmt: skip
    b.checks.append((f"births_by_mother_age: {done} years, ages and places add up", good, "; ".join(said) or "all years"))  # fmt: skip


def birth_weight(b: Builder) -> None:
    years = yearly(b.files, r"(\d{4})-births-table2\.13\.pdf")
    years["2021"] = b.files["english-2.15.xlsx"]
    said, good = [], True
    for year, held in sorted(years.items()):
        lines = lines_of(b.ctx, held)
        if year_in(lines) != year:
            raise ValueError(f"{held.path.name}: title says {year_in(lines)}")
        rows, odd = rows_of(lines, b.names, (3,) if year != "2021" else (11,))
        places = [v[0] for g, v in rows.items() if len(g) == 4]
        inside = min(places) <= rows["LK"][0] <= max(places)
        if year == "2008":
            b.missing["birth_weight_mean"].append("2008 (withheld: the mean is 270 grams below the years on both sides, and another table of that year gives estate babies 335 grams)")  # fmt: skip
            continue
        good &= len(places) == 25 and inside and not odd and min(places) > 2000
        said.append(f"{year} {rows['LK'][0]:,.0f}")
        for i, sex in enumerate(SEXES if year != "2021" else ("all",)):
            b.put(held, "birth_weight_mean", year, {g: v[i] or float("nan") for g, v in rows.items()}, {"sex": sex}, time_support="interval_mean")  # fmt: skip
    b.checks.append(("birth_weight_mean: 25 districts, national figure inside their range", good, "Sri Lanka in grams: " + ", ".join(said)))  # fmt: skip


def marriage_ages(b: Builder) -> None:
    for indicator, table, widths in (("marriage_age_men", "4", (16, 17)), ("marriage_age_women", "5", (15, 16))):  # fmt: skip
        years = yearly(b.files, rf"(\d{{4}})-marr[a-z]*-table1\.{table}\.pdf")
        years["2020"] = b.files[f"marriages-eng-table-1.{table}-marr-2020.xls"]
        said, good = [], True
        for year, held in sorted(years.items()):
            lines = lines_of(b.ctx, held)
            if not lines:
                b.missing[indicator].append(f"{year} (picture)")
                continue
            if year_in(lines) != year:
                raise ValueError(f"{held.path.name}: title says {year_in(lines)}")
            rows, odd = rows_of(lines, b.names, widths)  # an empty cell can only be a later one
            places = [v[0] for g, v in rows.items() if len(g) == 4 and v[0] >= v[1] - 0.05]
            fine = "LK" in rows and len(places) >= 24 and min(places) <= rows["LK"][0] <= max(places)  # fmt: skip
            good &= fine and len(places) == 25
            if len(places) != 25:
                said.append(f"{year}: {len(places)} districts, not read {odd}")
            if not fine:
                b.missing[indicator].append(f"{year} (not readable)")
                continue
            said.append(f"{year} {rows['LK'][0]:.1f}")
            b.put(held, indicator, year, {g: v[0] for g, v in rows.items()}, time_support="interval_mean")  # fmt: skip
        b.checks.append((f"{indicator}: 25 districts, national figure inside their range", good, "Sri Lanka in years: " + ", ".join(said)))  # fmt: skip


def rates(b: Builder) -> None:
    tables: dict[str, dict[str, list[float]]] = {}
    for indicator, name in RATES.items():
        lines = lines_of(b.ctx, b.files[name])
        printed = next(re.findall(r"\b20\d\d\b", text_of(x)) for _, x in lines if len(re.findall(r"\b20\d\d\b", text_of(x))) == 8)  # fmt: skip
        if tuple(printed) != RATE_YEARS:
            raise ValueError(f"{name}: years {printed}")
        rows, odd = rows_of(lines, b.names, (8,))
        inside = all(min(v[i] for g, v in rows.items() if len(g) == 4) <= rows["LK"][i] <= max(v[i] for g, v in rows.items() if len(g) == 4) for i in range(8))  # fmt: skip
        b.checks.append((f"{indicator}: country, 9 provinces and 25 districts", len(rows) == 35 and inside, f"{len(rows)} rows; Sri Lanka {rows['LK'][0]} in 2012, {rows['LK'][-1]} in 2022; not read: {odd or 'none'}"))  # fmt: skip
        tables[indicator] = rows
        for i, year in enumerate(RATE_YEARS):
            b.put(b.files[name], indicator, year, {g: v[i] for g, v in rows.items()}, time_support="interval_mean")  # fmt: skip
    young, baby, new = (tables[f"{x}_mortality_rate"] for x in ("under_five", "infant", "neonatal"))
    off = [f"{g} {RATE_YEARS[i]}: {new[g][i]}, {baby[g][i]}, {young[g][i]}" for g in baby for i in range(8) if not new[g][i] <= baby[g][i] <= young[g][i]]  # fmt: skip
    b.checks.append(("newborn, infant and under-five rates rise in that order", not off, f"{8 * len(baby)} sets of three; " + ("; ".join(off) or "all in order")))  # fmt: skip


# --- Deaths by age ------------------------------------------------------------------------------

FIRST_YEAR = 6  # the first table splits the first year of life into six
_AGE = re.compile(
    r"\b(\d\d?) ?- ?(\d\d?)\b|(85) ?\+|(Not Stated|Unknownnown)|(?<![\d-])([1-4])(?![\d-])", re.I
)


def age_columns(heading: list[str]) -> tuple[list[tuple[str, str]], bool]:
    """(age, sex) of each number column from the heading lines, and whether the line of sexes leads
    with the all-ages total."""
    heading = [re.sub(r"(Sex )?Unknown(?!n)", "U/K", h) for h in heading]
    sexes = next(h for h in reversed(heading) if re.fullmatch(r"(District )?(Total )?[TMF](/| |[TMFUK])*", h))  # fmt: skip
    marks = re.findall(r"Total|U/K|[TMF]", sexes.replace("District", ""))
    kind = {"T": "all", "Total": "all", "M": "male", "F": "female", "U/K": "unknown"}
    first = any("Under 1" in h for h in heading)
    ages = ["total", *[f"first-{i}" for i in range(1, FIRST_YEAR + 1)]]
    if not first:
        body = max((h for h in heading if "Table" not in h), key=lambda h: len(_AGE.findall(h)))
        ages = [
            "85_and_over" if m[3] else "not_stated" if m[4] else m[5] or f"{m[1]}-{m[2]}"
            for m in _AGE.finditer(body)
        ]
    out, at = [], -1
    for mark in marks:
        at += mark in ("T", "Total")
        if at >= len(ages):
            raise ValueError(f"more groups than the {len(ages)} ages: {heading}")
        out.append((ages[at], kind[mark]))
    if at + 1 != len(ages):
        raise ValueError(f"{at + 1} groups under {len(ages)} ages: {heading}")
    return out, first


def restore_doubles(cells: list[float], columns: list[tuple[str, str]]) -> int:
    """Some PDFs lose a digit of 11 or 22 when read as text. Put it back where a total, men and
    women then add up, and in one way only. Returns the number of cells changed."""
    changed = 0
    for i in range(len(cells) - 2):
        if [s for _, s in columns[i : i + 3]] != ["all", "male", "female"]:
            continue
        if i + 3 < len(cells) and columns[i + 3][1] == "unknown":
            continue
        if cells[i] == cells[i + 1] + cells[i + 2]:
            continue
        fits = []
        for k in range(3):
            if 1 <= cells[i + k] <= 9:
                new = cells[i : i + 3]
                new[k] *= 11
                if new[0] == new[1] + new[2]:
                    fits.append(k)
        if len(fits) == 1:
            cells[i + fits[0]] *= 11
            changed += 1
    return changed


def broad(age: str) -> str:
    return "under_1" if age.startswith("first") else "1-4" if len(age) == 1 else age


def deaths_by_age(b: Builder) -> None:
    years = yearly(b.files, r"(\d{4})-deaths-table4\.3\.pdf", r"(2021)-4\.3\.xls")
    parts = {y: [h] for y, h in years.items()}
    parts["2019"], parts["2020"] = [b.files["2019death-4.3.xlsx"]], [b.files["english-4.3.xlsx"]]
    parts["2022"] = [b.files[f"table-4.3.{i}.xls"] for i in range(1, 6)]
    said, good, done, repaired = [], True, 0, 0
    for year, held in sorted(parts.items()):
        table: dict[tuple[str, str], dict[str, float]] = defaultdict(lambda: defaultdict(float))
        lines = [(f"{i}:{p}", x) for i, h in enumerate(held) for p, x in lines_of(b.ctx, h)]
        if not lines:
            b.missing["deaths by age"].append(f"{year} (picture)")
            continue
        if year_in(lines) != year:
            raise ValueError(f"4.3 {year}: title says {year_in(lines)}")
        problems = []
        for page in dict.fromkeys(p for p, _ in lines):
            here = [(p, x) for p, x in lines if p == page]
            start = next(
                (i for i, (_, x) in enumerate(here) if re.match(r"Sri|Total \d", text_of(x))), None
            )
            if start is None:
                continue
            try:
                columns, _ = age_columns([" ".join(text_of(x).split()) for _, x in here[:start]])
            except (ValueError, StopIteration) as error:
                problems.append(f"part {page}: {error}"[:400])
                continue
            rows, odd = rows_of(here, {**b.names, "Total": "LK"}, (len(columns),))
            repaired += sum(restore_doubles(cells, columns) for cells in rows.values())
            if len([g for g in rows if len(g) == 4]) != 25:
                problems.append(f"part {page}: {len(rows)} rows of {len(columns)}, not read {odd[:3]}")  # fmt: skip
            for place, cells in rows.items():
                for (age, sex), value in zip(columns, cells, strict=True):
                    table[broad(age), sex][place] += value
        ages = list(dict.fromkeys(a for a, _ in table if a != "total"))
        places = set(table["total", "all"])
        short = {g: table["total", "all"][g] - sum(table[a, "all"].get(g, 0) for a in ages) for g in places}  # fmt: skip
        short = {g: v for g, v in short.items() if v}
        across = {a: table[a, "all"]["LK"] - sum(v for g, v in table[a, "all"].items() if g != "LK") for a in ages}  # fmt: skip
        across = {a: v for a, v in across.items() if v}
        if problems or len(short) > 3 or len(across) > 3 or len(places) != 26:
            good = False
            said.append(f"{year}: not built ({'; '.join(problems)}; places {len(places)}, ages short in {len(short)} places, {len(across)} ages)")  # fmt: skip
            b.missing["deaths by age"].append(f"{year} (does not add up)")
            continue
        if short or across:
            good = False
            said.append(f"{year}: all ages less the parts {short}; country less the districts {across}")  # fmt: skip
        done += 1
        b.put_all(held[0], "deaths_by_age", year, [({"age": a, "sex": s}, dict(table[a, s])) for a in ages for s in SEXES], where=" + ".join(h.path.name for h in held))  # fmt: skip
    said.append(f"{repaired} cells where the PDF text drops a repeated digit (1 for a printed 11) were put right, each proved by total = men + women")  # fmt: skip
    b.checks.append((f"deaths_by_age: {done} years, ages and places add up", good, "; ".join(said) or "all years"))  # fmt: skip


# --- Causes -------------------------------------------------------------------------------------

CHAPTERS = ("001", "026", "048", "051", "055", "058", "062", "063", "064", "072", "078", "082", "083", "084", "087", "092", "093", "094", "095")  # fmt: skip


def cause_rows(lines: list[tuple[str, Words]]) -> tuple[dict[str, tuple[str, dict[int, float]]], dict[int, float]]:  # fmt: skip
    """Code -> (label, column -> number), and the row of the total. A dash is zero."""
    rows: dict[str, tuple[str, dict[int, float]]] = {}
    total: dict[int, float] = {}
    for _, line in lines:
        label = line[0][1] if line and line[0][0] == 0 else ""
        numbers = {int(x): 0.0 if w == "-" else float(w) for x, w in line[1:] if re.fullmatch(r"-|\d+(\.\d+)?", w)}  # fmt: skip
        m = re.match(r"1 ?- ?(\d{3})\s*(.*)", label)
        if m and numbers:
            code = local_code(f"1-{m[1]}", m[2])
            if code in rows:
                raise ValueError(f"cause {code} twice")
            rows[code] = (m[2].strip(), numbers)
        elif re.fullmatch(r"(Grand )?Total|All [Cc]auses", label) and len(numbers) > 5:
            total = numbers
    return rows, total


def local_code(code: str, label: str) -> str:
    """Codes after 1-103 are the department's own and change meaning: 1-106 is disappearance until
    2021 and 'post Covid' in 2022. Name them by their label."""
    if int(code[2:]) < 104:
        return code
    plain = label.lower()
    for word, name in (("post covid", "post_covid_19"), ("covid", "covid_19"), ("dengue", "dengue"), ("disap", "disappearance"), ("dissap", "disappearance")):  # fmt: skip
        if word in plain:
            return name
    raise ValueError(f"unknown local cause {code} {label}")


def chapter_gap(rows: dict[str, tuple[str, dict[int, float]]], total: dict[int, float], column: int) -> float:  # fmt: skip
    """The total less the chapters and the causes that stand outside them."""

    def value(code: str) -> float:
        return rows[code][1].get(column, 0) if code in rows else 0

    # Until 2005 disappearance is already inside the external causes; dengue is always inside.
    outer = value("1-095") - sum(value(f"1-{i:03d}") for i in range(96, 104))
    alone = value("covid_19") + value("post_covid_19") + (0 if outer else value("disappearance"))
    return total.get(column, 0) - sum(value(f"1-{x}") for x in CHAPTERS) - alone


def causes(b: Builder) -> None:
    names: list[dict[str, str]] = []
    said, good, done = [], True, []
    years = yearly(b.files, r"(\d{4})-cause-of-death(?:-\d{4})?-causedth\.xls", r"(\d{4})-causedth-causedth\.xls")  # fmt: skip
    for year, held in sorted(years.items()):
        lines = lines_of(b.ctx, held)
        rows, total = cause_rows(lines)
        if len(rows) < 90 or not total:
            b.missing["deaths by cause"].append(f"{year} (another list of causes)")
            continue
        head = [x for _, x in lines[:9]]
        sexes: Words = next(
            (h for h in head if any(re.fullmatch("male", w, re.I) for _, w in h)), []
        )
        if not sexes:
            b.missing["deaths by cause"].append(f"{year} (no column for all ages)")
            continue
        order = [int(x) for x, w in sexes if re.fullmatch("total|male|female", w, re.I)][:3]  # fmt: skip
        if order != [1, 2, 3]:
            raise ValueError(f"{held.path.name}: totals in columns {order}")
        gap = [chapter_gap(rows, total, i) for i in order]
        if any(gap):
            good = False
            said.append(f"{year}: total less the chapters {gap}")
        done.append(year)
        names += [{"year": year, "cause": c, "label": label} for c, (label, _) in rows.items()]
        b.put_all(held, "deaths_by_cause", year, [({"cause": c, "sex": sex}, {"LK": cells.get(i, 0)}) for c, (_, cells) in rows.items() for i, sex in zip(order, SEXES, strict=True)])  # fmt: skip
    b.checks.append((f"deaths_by_cause, country: {len(done)} years, chapters add up to the total", good, "; ".join(said) or "all years"))  # fmt: skip

    said, good = [], True
    for year, name in (("2021", "2021-2021-cause-of-deaths-by-district.xls"), ("2022", "2022-number-of-deaths-according-to-cause-by-registered-district-and-and-sex-2022.xls")):  # fmt: skip
        held = b.files[name]
        lines = lines_of(b.ctx, held)
        head = " ".join(text_of(x) for _, x in lines[:3])
        if year not in head:
            raise ValueError(f"{name}: {head}")
        rows, total = cause_rows(lines)
        at = next(x for _, x in lines if any(w == "Colombo" for _, w in x))
        columns = {int(x): b.names[w] for x, w in at if w in b.names}
        if len(set(columns.values())) != 25 or sorted(np.diff(sorted(columns))) != [3] * 24:
            raise ValueError(f"{name}: district columns {columns}")
        wide = pd.DataFrame({c: pd.Series(v[1]) for c, v in rows.items()}).T.fillna(0)
        out = {"LK": [1, 2, 3, 4], **{g: [None, x, x + 1, x + 2] for x, g in columns.items()}}
        wrong, groups = 0, []
        cells: Any
        for code, cells in wide.iterrows():
            parts = [cells[[x + k for x in columns]].sum() for k in range(3)]
            wrong += int(parts != [cells[2], cells[3], cells[4]] or cells[1] != sum(parts))
            names.append({"year": year, "cause": str(code), "label": rows[str(code)][0]})
            places = ["LK"] if code in NATIONAL_ONLY else list(out)
            values = {g: [cells[out[g][1:]].sum() if g != "LK" else cells[1], cells[out[g][1]], cells[out[g][2]]] for g in places}  # fmt: skip
            groups += [({"cause": str(code), "sex": sex}, {g: float(v[i]) for g, v in values.items()}) for i, sex in enumerate(SEXES)]  # fmt: skip
        b.put_all(held, "deaths_by_cause", year, groups)
        gap = [chapter_gap(rows, total, i) for i in range(1, 5)]
        good &= not wrong and not any(gap)
        said.append(f"{year}: {len(rows)} causes, {total[1]:,.0f} deaths, {wrong} rows wrong, total less the chapters {gap}")  # fmt: skip
    b.checks.append(("deaths_by_cause, districts: every cause adds up to the country, chapters to the total", good, "; ".join(said)))  # fmt: skip
    pd.DataFrame(names).to_parquet(b.ctx.out_dir / VITAL / "causes.parquet", index=False)


def cross_checks(b: Builder) -> None:
    """The same deaths appear in several tables, and in the statistics department's own series."""
    frame = pd.concat(b.frames)
    part: Any = frame["breakdown"].map(lambda x: x or {})
    country: Any = frame[frame.geography_id == "LK"]
    kinds: Any = part[frame.geography_id == "LK"]
    lived = {y: r["LK"][0] for (t, y), r in b.kept.items() if t == "deaths"}
    ages = country[(country.indicator_id == "deaths_by_age") & kinds.map(lambda x: x.get("sex") == "all")].groupby("period").value.sum()  # fmt: skip
    mothers = country[country.indicator_id == "births_by_mother_age"].groupby("period").value.sum()
    born = {y: r["LK"][0] for (t, y), r in b.kept.items() if t == "births"}
    for what, one, two in (("deaths by age and by residence", ages, lived), ("births by mother's age and by residence", mothers, born)):  # fmt: skip
        both = [y for y in one.index if y in two]
        off = [f"{y}: {one[y]:,.0f} and {two[y]:,.0f}" for y in both if one[y] != two[y]]
        b.checks.append((f"{what} give the same country total", not off, f"{len(both)} years; " + ("; ".join(off) or "no difference")))  # fmt: skip
    path = b.ctx.out_dir.parent / "stat-tables"
    found = [p for p in path.rglob("*.parquet") if "vital" in str(p)] if path.exists() else []
    for p in found:
        old: Any = pd.read_parquet(p)
        if "indicator_id" not in old:
            continue
        old = old[(old.indicator_id == "births_registered") & (old.geography_id == "LK")]
        dcs = old.drop_duplicates("period").set_index("period").value
        both = [y for y in dcs.index if y in born]
        if both:
            off = [f"{y}: {dcs[y]:,.0f} there, {born[y]:,.0f} here" for y in both if abs(dcs[y] - born[y]) > 0.5]  # fmt: skip
            b.checks.append(("births agree with the statistics department's table", not off, f"{both}; " + ("; ".join(off) or "no difference")))  # fmt: skip


def vital(ctx: Context) -> Out:
    b = Builder(ctx)
    f = b.files
    births = yearly(f, r"(\d{4})-births?-table2\.2(?:\.1)?\.pdf")
    births["2021"] = f["english-2.2.1.xlsx"]
    b.by_sex("births", "births_by_residence", births, (3, 4), (*range(1992, 2019), 2021))
    deaths = yearly(f, r"(\d{4})-deaths-table4\.2\.pdf")
    deaths |= {"2019": f["2019death-4.2.xlsx"], "2020": f["english-4.2.xlsx"], "2021": f["2021-4.2.xls"], "2022": f["table-4.2.xls"]}  # fmt: skip
    b.by_sex("deaths", "deaths_by_residence", deaths, (3, 4), (*range(1992, 2016), *range(2019, 2023)))  # fmt: skip
    babies = yearly(f, r"(\d{4})-infant-deaths-table3\.1\.pdf")
    babies |= {"2019": f["2019death-3.1.xlsx"], "2020": f["english-3.1.xlsx"], "2021": f["2021-3.1.xls"], "2022": f["table-3.1.xls"]}  # fmt: skip
    b.by_sex("infant-deaths", "infant_deaths_registered", babies, (12, 13, 14, 15, 16), (*range(1992, 2016), *range(2019, 2023)))  # fmt: skip
    mother_ages(b)
    birth_weight(b)
    marriage_ages(b)
    rates(b)
    deaths_by_age(b)
    causes(b)
    cross_checks(b)
    return Out(VITAL, pd.concat(b.frames), [
        "**Use the figures by residence** (`births_by_residence`, `deaths_by_residence`) to compare districts. The others count where the event was registered, so Colombo and Kandy look worse than they are.",
        "**Suicide, assault and disappearance are given for the country only.** The district figures stay in the raw file until a health specialist has advised on wording.",
        "War years: very low figures for Kilinochchi, Mullaitivu and Jaffna around 1996 and 2007 to 2009 reflect what could be registered, not what happened.",
        "Causes are as registered. Many deaths outside hospitals have no medical certificate, so some groups (such as senility) are large.",
        "Many district counts for single causes are below ten. Do not show them one by one.",
        "Not built: tables by ethnicity (rule 12), by month, by sector and by birth order. All files are held.",
        "Years without a figure: " + "; ".join(f"{k}: {', '.join(v)}" for k, v in b.missing.items()) + ".",
    ], b.checks)  # fmt: skip
