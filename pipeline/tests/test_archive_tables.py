"""Parsers of the sixth-scan tables: damaged cells, side-by-side tables, week dates, file lists."""

from __future__ import annotations

import datetime as dt
import math
from pathlib import Path

import pytest

from slf import archive_surveys as a
from slf import archive_tables as t
from slf import archive_tables_files as f

CATALOG = Path(__file__).parents[2] / "catalog"
NAMES = {"Sri Lanka": "LK", "Kandy": "LK21", "Matale": "LK22", "Nuwara Eliya": "LK23"}


def line(text: str) -> list[tuple[float, str]]:
    return [(float(i), w) for i, w in enumerate(text.split())]


@pytest.mark.parametrize(
    ("word", "value"),
    [("1,234", 1234), ("0.48-", 0.48), ("41.0", 41), ("-", 0), ("'9.7", 9.7), ("2083·", 2083)],
)
def test_cell_reads_numbers(word: str, value: float):
    assert a.cell(word) == value


@pytest.mark.parametrize("word", ["*", "1,94Q", "41,1.12", "123..2", "#VALUE!"])
def test_damaged_or_starred_cell_has_no_value(word: str):
    value = a.cell(word)
    assert value is not None and math.isnan(value)


def test_words_are_not_cells():
    assert a.cell("percent") is None


def test_row_with_a_missing_cell_is_not_shifted():
    assert a.rows_in("Kandy 1 2 3", NAMES, 3) == [("LK21", [1, 2, 3])]
    assert a.rows_in("Kandy 1 3", NAMES, 3) == []
    assert a.rows_in("Kandy 1 2 3 4", NAMES, 3) == []
    assert a.rows_in("Kandy 1 2 3 4", NAMES, 3, loose=True) == [("LK21", [1, 2, 3])]


def test_two_tables_side_by_side():
    found = a.rows_in("Sri Lanka 36,451 23,746 Nuwara Eliya 31,029 21,431", NAMES, 2)
    assert found == [("LK", [36451, 23746]), ("LK23", [31029, 21431])]


def test_name_patterns_are_not_mixed_up():
    assert a.rows_in("Abroad 5", {"Abroad": "outside"}, 1) == [("outside", [5])]
    assert a.rows_in("Kandy 5", {"Kandy": "LK21"}, 1) == [("LK21", [5])]


def test_appendix_tables_are_kept_apart():
    names = {f"D{chr(65 + i)}": f"LK{i}" for i in range(17)}
    rows = [line(f"{n} 1 2") for n in names]
    pages = {
        5: [line("Table 12 : Employed by occupation and status"), *rows],
        60: [line("TABLE 12A : STATUS OF THE HOUSEHOLD POPULATION BY DISTRICT - MALE"), *rows],
    }
    found = a.by_heading(pages, names, {"12": 2})
    assert set(found) == {"12A"} and found["12A"][0] == 60


def test_weeks_of_2016_are_moved_and_sundays_go_back_to_saturday():
    assert t.week_start("2016_1", "2015-12-26") == dt.date(2016, 1, 2)
    assert t.week_start("2015_52", "2015-12-19") == dt.date(2015, 12, 19)
    assert t.week_start("2009_18", "2009-04-26") == dt.date(2009, 4, 25)


def test_every_listed_file_has_its_own_name():
    listed = [(x.dataset, x.name) for x in f.files(CATALOG)]
    assert len(listed) == len(set(listed)) and len(listed) > 790
    assert {d for d, _ in listed} == set(t.BUILDERS)


def test_cut_off_or_wrong_files_are_refused():
    assert f.complete("a.pdf", b"%PDF-1.4 ... %%EOF")
    assert not f.complete("a.pdf", b"%PDF-1.4 cut")
    assert not f.complete("a.zip", b"PK cut")
    assert not f.complete("a.csv", b"<html>")


def test_name_matches_point_to_districts():
    names = a.district_names(CATALOG)
    assert {len(v) for k, v in names.items() if v != "LK"} == {4}
    assert names["Kilinochchci"] == "LK45" and names["Mathale"] == "LK22"
