"""Tables of the DCS district handbooks: one table, one district and one edition at a time.

A handbook prints the name of a DS division on the line of its numbers, or just above or below it.
So the names and the rows of numbers are read separately, each from top to bottom, and joined by
order. That is only done when both lists have the same length and no text is left over; otherwise
the whole table is refused and named in the QA report. Printed totals are then recomputed.
"""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

NAME_FILE = ("geographies", "name-matches", "dcs-handbooks-ds.csv")
SPLITS = ("geographies", "relations", "succession_ds_2012-2024.csv")
_NUMBER = re.compile(r"\(?(\d[\d,]*(?:\.\d+)?)\)?\**|[-\u2013\u2014]+")
_BLANK = re.compile(r"n\.?[ar]\.?", re.I)  # not available, not received
_HEADING = re.compile(
    "receiving|assistance|families|as[wv]asuma|samurdhi|dsdivision|continued|statisticalhandbook"
    "|production|studentsteacher|noofschools|vehicles|purpose|pensioners"
)
Placed = list[tuple[float, str]]  # (centre of the word, word), left to right


def key(text: str) -> str:
    """Letters only, lower case. The PDFs split words at capitals ('K olonnawa')."""
    return re.sub(r"[^a-z]", "", text.lower())


def read_lines(path: Path, tolerance: float = 3) -> list[Placed]:
    """Lines of all pages, top to bottom. An empty line marks the start of each page."""
    words = []
    for line in path.read_text(encoding="utf-8").splitlines():
        page, left, right, height, word = line.split("\t", 4)
        words.append((int(page), float(height), (float(left) + float(right)) / 2, word))
    lines: list[Placed] = []
    last = (0, -1e9)
    for page, height, centre, word in sorted(words):
        if page != last[0]:
            lines += [[], []]
        elif height - last[1] > tolerance:
            lines.append([])
        lines[-1].append((centre, word))
        last = (page, height)
    return [sorted(line) for line in lines]


def cells(line: Placed) -> list[tuple[float, float]]:
    """(centre, number) of each number on the line. A dash is zero; n.a. is NaN.

    Dashes and digits before the last word belong to the name ("- Total", "Four Gravets - 1").
    """
    out = []
    name_ends = max((c for c, w in line if re.search(r"[A-Za-z]{2}", w)), default=-1.0)
    for centre, word in line:
        if centre < name_ends:
            continue
        if _BLANK.fullmatch(word):
            out.append((centre, float("nan")))
        elif found := _NUMBER.fullmatch(word):
            out.append((centre, float(found[1].replace(",", "")) if found[1] else 0.0))
    return out


def words_only(line: Placed) -> str:
    return " ".join(w for _, w in line if re.search(r"[A-Za-z]", w) and not _BLANK.fullmatch(w))


def find_names(text: str, names: dict[str, str]) -> tuple[list[str], list[str]]:
    """Known names in the order they appear in a run of letters, and the letters left over."""
    found, left, rest = [], [], ""
    longest = sorted(names, key=len, reverse=True)
    i = 0
    while i < len(text):
        name = next((n for n in longest if text.startswith(n, i)), None)
        if name is None:
            rest += text[i]
            i += 1
            continue
        if rest:
            left.append(rest)
            rest = ""
        found.append(name)
        i += len(name)
    return found, [*left, rest] if rest else left


@dataclass
class Table:
    rows: dict[str, list[float]] = field(default_factory=dict)  # name key -> numbers
    total: list[float] | None = None
    problem: str = ""
    columns: list[float] = field(default_factory=list)  # centre of each column


def _body(lines: list[Placed], names: dict[str, str], width: int) -> list[Placed]:
    """The lines of every page without the headings, which are repeated on each page."""
    pages: list[list[Placed]] = []
    for line in lines:
        if not line:
            pages.append([])
        else:
            pages[-1].append(line)
    out: list[Placed] = []
    for page in pages:
        page = [
            x
            for x in page
            if "statisticalhandbook" not in key(words_only(x))  # page footer
            and not (
                [v for _, v in cells(x)][:1] == [0]
                and len(cells(x)) == 2
                and 2015 < cells(x)[1][1] < 2027
            )
        ]
        said = [key(words_only(line)) for line in page]
        end = len(page)
        for i, s in enumerate(said):  # headings stand above the first place name
            found, left = find_names(s, names)
            if "total" in s or s.startswith("source") or (found and not left):
                end = i
                break
        last = max((i for i in range(end) if _HEADING.search(said[i])), default=-1)
        page = page[last + 1 :]
        start = next(
            (i for i, line in enumerate(page) if len(cells(line)) >= max(2, width - 2)
             and not re.search(r"\b20\d\d\b", " ".join(w for _, w in line))), None,
        )  # fmt: skip
        if start is None:
            continue
        # A name may be printed above its numbers: go back while the lines are known names.
        while start > 0:
            said = words_only(page[start - 1])
            found, left = find_names(key(said), names)
            if left or (said and not found):
                break
            start -= 1
        out += page[start:]
    return out


def read_table(lines: list[Placed], names: dict[str, str], width: int) -> Table:
    """The rows of a DS table with ``width`` columns of numbers."""
    body = _body(lines, names, width)
    if not body:
        return Table(problem="no rows of numbers")
    numbers: list[list[tuple[float, float]]] = []
    text = ""
    total: list[tuple[float, float]] | None = None
    for line in body:
        said, got = key(words_only(line)), cells(line)
        if said.endswith("total") or said.startswith("total"):
            text += re.sub("(sub|grand)?total", "", said)
            total = got
            if not got and len(numbers) == len(find_names(text, names)[0]) + 1:
                total = numbers.pop()  # the word is printed below its numbers
            break
        if said.startswith(("source", "note")):
            break
        issued = "notissu" in said
        text += re.sub("notissu(ing|ed)", "", said)
        if issued:
            numbers.append([])
        elif len(got) >= 2 or (got and width <= 2):
            numbers.append(got)
    found, left = find_names(text, names)
    left = [x for x in left if len(x) > 2]
    if left:
        return Table(problem=f"unknown text: {left}")
    if not found or len(found) != len(numbers):
        return Table(problem=f"{len(found)} names, {len(numbers)} rows of numbers")
    if len(set(found)) != len(found):
        return Table(problem="a name is printed twice")
    whole = [n for n in [*numbers, total or []] if len(n) == width]
    if not whole:
        return Table(problem=f"no row has {width} numbers")
    columns = np.median([[c for c, _ in n] for n in whole], axis=0)
    out = Table(columns=[float(c) for c in columns])
    for name, got in zip([*found, None], [*numbers, total or []], strict=True):
        row = [float("nan")] * width
        if len(got) > width:
            return Table(problem=f"{name or 'total'}: {len(got)} numbers, expected {width}")
        if len(got) == width:
            row = [value for _, value in got]
        for centre, value in got if len(got) < width else ():
            at = int(np.abs(columns - centre).argmin())
            if not np.isnan(row[at]):
                return Table(problem=f"{name or 'total'}: two numbers in one column")
            row[at] = value
        if name:
            out.rows[name] = row
        elif total:
            out.total = row
    return out


def column_gaps(table: Table) -> list[float | None]:
    """Sum of the rows minus the printed total, by column. None where no total is printed."""
    parts = np.nansum(list(table.rows.values()), axis=0)
    total = table.total or [float("nan")] * len(parts)
    return [None if np.isnan(t) else float(p - t) for p, t in zip(parts, total, strict=True)]


class Places:
    """Printed DS names to geography ids, with the divisions split between 2012 and 2024."""

    def __init__(self, catalog: Path) -> None:
        self.names: dict[str, dict[str, str]] = defaultdict(dict)
        with catalog.joinpath(*NAME_FILE).open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                self.names[r["district_id"]][key(r["source_label"])] = r["geography_id"]
        self.parts: dict[str, list[str]] = defaultdict(list)
        with catalog.joinpath(*SPLITS).open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["relation"] == "succeeded_by":
                    self.parts[r["geography_id"]].append(r["related_id"])

    def resolve(self, district: str, found: list[str]) -> dict[str, str]:
        """Name -> id. A division that was later split keeps its old id until a part is listed."""
        ids = {name: self.names[district][name] for name in found}
        for old, parts in self.parts.items():
            listed = [n for n, g in ids.items() if g in parts or g == old]
            if len(listed) == 1:
                ids[listed[0]] = old
        return ids

    def missing(self, district: str, ids: set[str]) -> set[str]:
        """Divisions the table does not list, whole or in parts."""
        whole = {part: old for old, parts in self.parts.items() for part in parts}
        every = set(self.names[district].values()) - {"LK-ADM3-P0001"}  # often left out
        return {g for g in every if g not in ids and whole.get(g) not in ids}
