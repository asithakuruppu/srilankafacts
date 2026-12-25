"""Parsers of the fifth-scan tables: dropped digits, age columns, causes, old web pages."""

from __future__ import annotations

import csv
import math
from pathlib import Path

import pytest

from slf import district_tables as d
from slf import district_tables_files as f
from slf import vital_tables as v

CATALOG = Path(__file__).parents[2] / "catalog"
SEXES = [("5-9", "all"), ("5-9", "male"), ("5-9", "female")]


def line(*words: str) -> list[tuple[float, str]]:
    return [(float(i), w) for i, w in enumerate(words)]


@pytest.mark.parametrize(
    ("read", "right", "changed"),
    [
        ([19.0, 1.0, 8.0], [19.0, 11.0, 8.0], 1),
        ([2.0, 14.0, 8.0], [22.0, 14.0, 8.0], 1),
        ([5.0, 2.0, 3.0], [5.0, 2.0, 3.0], 0),
        ([50.0, 1.0, 8.0], [50.0, 1.0, 8.0], 0),  # nothing proves a repair
    ],
)
def test_dropped_digit_is_put_back_only_when_proved(read: list[float], right: list[float], changed: int):  # fmt: skip
    assert v.restore_doubles(read, SEXES) == changed
    assert read == right


def test_age_columns_follow_the_printed_order():
    heading = ["Table 4.3 (Part-3)", "District 15-19 20-24 30-34 25-29", "T M F T M F T M F T M F"]
    columns, first = v.age_columns(heading)
    assert not first
    assert [a for a, s in columns if s == "all"] == ["15-19", "20-24", "30-34", "25-29"]


def test_age_columns_with_sex_unknown():
    heading = ["District Total Under 1 week 1 week and under 1 month", "T M F U/K T M F U/K T M F T M F T M F T M F T M F"]  # fmt: skip
    columns, first = v.age_columns(heading)
    assert first and len(columns) == 23
    assert columns[3] == ("total", "unknown") and columns[4] == ("first-1", "all")
    assert v.broad("first-3") == "under_1" and v.broad("3") == "1-4" and v.broad("5-9") == "5-9"


def test_age_columns_refuse_a_mismatch():
    with pytest.raises(ValueError):
        v.age_columns(["District 5-9 10-14", "T M F"])


def test_local_cause_codes_are_named_by_label():
    assert v.local_code("1-106", "Dissaperance") == "disappearance"
    assert v.local_code("1-106", "Post Covid 19") == "post_covid_19"
    assert v.local_code("1-105", "Covid 19") == "covid_19"
    assert v.local_code("1-096", "Transport accidents") == "1-096"
    with pytest.raises(ValueError):
        v.local_code("1-109", "Something new")


def test_disappearance_is_not_counted_twice():
    total = {1: 100.0}
    inside = {"1-001": ("", {1: 60.0}), "1-095": ("", {1: 40.0}), "1-096": ("", {1: 30.0}), "disappearance": ("", {1: 10.0})}  # fmt: skip
    assert v.chapter_gap(inside, total, 1) == 0
    beside = {**inside, "1-095": ("", {1: 30.0})}
    assert v.chapter_gap(beside, total, 1) == 0


def test_rows_outside_the_districts_are_added_up():
    names = {"Colombo": "LK11", "Sri Lanka": "LK", "Abroad": "outside", "Unknown": "outside"}
    lines = [("1", line("Sri", "Lanka", "10", "6", "4")), ("1", line("Colombo", "7", "4", "3")),
             ("1", line("Abroad", "2", "1", "1")), ("1", line("Unknown", "1", "1", "0"))]  # fmt: skip
    rows, odd = v.rows_of(lines, names, (3,))
    assert rows["outside"] == [3, 2, 1] and not odd
    assert v.gaps_of(rows, 3) == [0, 0, 0]


def test_year_comes_from_the_title():
    lines = [("1", line("Table", "3.1", ":", "INFANT", "DEATHS", "-", "2004")), ("1", line("Sri", "Lanka", "1967"))]  # fmt: skip
    assert v.year_in(lines) == "2004"


def test_sensitive_causes_stay_national():
    assert {"1-101", "1-102", "disappearance"} <= v.NATIONAL_ONLY


def test_labels_cover_25_districts():
    names = v.labels(CATALOG)
    assert len({p for p in names.values() if len(p) == 4}) == 25
    assert names["Batticoloa"] == names["Batticaloa"] and names["Kaegalle"] == names["Kegalle"]
    assert names["North Central"] == "LK7" and names["Abroad"] == "outside"


def test_forest_page_keeps_empty_cells_empty():
    page = (
        "<table><tr><td>Table 13. Crops DISTRICT</td><td>Rubber</td><td>Coconut</td></tr>"
        "<tr><td>Colombo</td><td> </td><td>6.7</td></tr><tr><td>Totals</td><td>196.5</td><td>189. 8</td></tr></table>"
    )
    table = d.forest_tables(page, {"Colombo": "LK11", "Totals": "LK"})[13]
    assert math.isnan(table["LK11"][0]) and table["LK11"][1] == 6.7
    assert table["LK"] == [196.5, 189.8]


def test_wrong_kinds_of_file_are_refused():
    assert not f.complete("a.pdf", b"%PDF-1.4 cut off")
    assert f.complete("a.pdf", b"%PDF-1.4 ...\n%%EOF\n")
    assert not f.complete("a.xls", b"<html>")
    assert not f.complete("a.json", b'{"data": []}')
    assert not f.complete("a.csv", b"  <!DOCTYPE html>")


def test_file_names_are_unique_and_addresses_plain():
    wanted = f.files(CATALOG)
    assert len({(x.dataset, x.name) for x in wanted}) == len(wanted)
    assert all(x.url.isascii() and " " not in x.url for x in wanted)
    assert {x.dataset for x in wanted} == set(d.BUILDERS)


def test_name_matches_are_unique():
    with CATALOG.joinpath(*v.MATCHES).open(encoding="utf-8") as g:
        rows = list(csv.DictReader(g))
    assert len({x["source_label"] for x in rows}) == len(rows)


def test_everything_stays_private():
    assert all(s.distribution == "downloads_only" for s in d.SPECS.values())
    assert "not a forecast" in d.SPECS["projected_rainfall"].definition
