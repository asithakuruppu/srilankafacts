"""Parsers of the third-scan tables: blanks, titles, 2001 columns, old districts, web tables."""

from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np

from slf import sector_tables as s
from slf import sector_tables_files as f

CATALOG = Path(__file__).parents[2] / "catalog"


def line(*words: tuple[float, str]) -> list[tuple[float, str]]:
    return list(words)


FULL = [line((10, name), (100, "5"), (200, "6"), (300, "7")) for name in ("A", "B", "C")]


def test_several_blank_cells_are_placed_by_position():
    out = s.fill_blanks([*FULL, line((10, "D"), (201, "9"))], 3)
    assert [w for _, w in out[-1]] == ["D", "n.a.", "9", "n.a."]


def test_two_numbers_over_one_column_are_left_alone():
    crowded = line((10, "D"), (195, "9"), (205, "8"))
    assert s.fill_blanks([*FULL, crowded], 3)[-1] == crowded


def test_table_is_found_after_the_contents_and_ends_at_the_next():
    title = line((0, "Table"), (30, "1.5:"), (60, "Fishers"))
    body = [
        line((0, "Year"), (50, "2020"), (80, "2021"), (110, "2022")),
        line((0, "Galle"), (50, "1")),
    ]
    after = line((0, "Table"), (30, "1.6:"))
    pages = [[title, line((0, "contents"))], [title, *body, after, line((0, "Matara"))]]
    found = s.table_at(pages, r"Table 1\.5", skip=1)
    assert found is not None and found[1] == body
    assert s.years_in(body) == ["2020", "2021", "2022"]


def test_negligible_and_row_numbers():
    out = s.cleaned([line((0, "10"), (20, "Jaffna"), (50, "**"), (80, "ne"), (110, "3"))])
    assert [w for _, w in out[0]] == ["Jaffna", "n.a.", "3"]


def test_merged_north_and_dashes_are_not_kept_as_counts():
    rows = s._without_merged_north(
        {"LK-FD-KILINOCHCHI": [0.0, 35000.0, 1400.0]}, ["1989", "1996", "1999"]
    )
    assert math.isnan(rows["LK-FD-KILINOCHCHI"][0]) and math.isnan(rows["LK-FD-KILINOCHCHI"][1])
    assert rows["LK-FD-KILINOCHCHI"][2] == 1400


def test_total_that_does_not_add_up_is_blanked_and_named():
    rows = {"LK": [100.0, 500.0], "LK11": [60.0, 300.0], "LK12": [40.0, 100.0]}
    notes = s._totals(rows, ["2020", "2021"], "x")
    assert rows["LK"][0] == 100 and math.isnan(rows["LK"][1])
    assert notes == ["x 2021 (500 printed, places give 400)"]


def test_2001_shares_are_dropped_only_beside_their_count():
    keys = ["total-occupied-housing-units", "firewood", "firewood-pct"]
    assert [c[1:] for c in s.split_columns("cooking-fuel", keys)] == [
        ("count", "total_occupied_housing_units"),
        ("count", "firewood"),
    ]
    assert s.split_columns("literacy-rates", ["total-rate", "male-rate"]) == [
        (0, "share", "total"),
        (1, "share", "male"),
    ]


def test_2001_total_line_that_runs_on_gives_no_number():
    assert s._plain(line((0, "Total"), (20, "-"), (30, "18"))) == []
    plain = s._plain(line((0, "Total"), (20, "(18"), (30, "districts)"), (90, "4,054")))
    assert " ".join(w for _, w in plain) == "Total 18 districts 4,054"
    assert s._plain(line((0, "Jaffna(a)"), (50, "7")))[0][1] == "Jaffna"


def test_districts_of_1971_never_get_a_present_day_id():
    labels = s.names(CATALOG, "admin-1971")
    ids = set(labels.values()) - {"LK"}
    assert len(ids) == 22
    assert all(i.startswith("LK-D71-") for i in ids)


def test_every_2001_table_is_built_or_held_with_an_official_link():
    rows = f.tables_2001(CATALOG)
    assert len(rows) == 45
    assert all(r["url"].startswith("https://www.statistics.gov.lk/") for r in rows)
    built = {r["table"] for r in rows if r["use"] == "build"}
    assert set(s.TOPICS_2001) <= built


def test_name_matches_have_known_schemes():
    with CATALOG.joinpath(*s.MATCHES).open(encoding="utf-8") as g:
        rows = list(csv.DictReader(g))
    assert {r["scheme"] for r in rows} == {"admin", "fisheries", "admin-1971"}
    assert len({(r["scheme"], r["source_label"]) for r in rows}) == len(rows)


def test_web_table_reader():
    page = "<table><tr><th>District</th><th>No.</th></tr><tr><td>1.&nbsp;Galle</td><td> 1,2<b>34</b></td></tr></table>"
    assert s.html_tables(page) == [[["District", "No."], ["1. Galle", "1,2 34"]]]


def test_a_web_page_is_not_accepted_as_a_file():
    assert not f.acceptable("x.pdf", b"<!DOCTYPE html>")
    assert not f.acceptable("x.geojson", b'{"error":{"code":400}}')
    assert f.acceptable("x.pdf", b"%PDF-1.4")


def test_mine_area_never_promises_safety():
    text = s.SPECS["mine_contaminated_area"].definition
    assert "must not be read as safe" in text
    assert np.isnan(s.NAN)
