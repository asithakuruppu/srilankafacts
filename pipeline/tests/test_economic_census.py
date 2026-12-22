from pathlib import Path

import pytest

from slf import economic_census as ec

# Synthetic pages in the shape of annex A1: one district, one wrapped label.
PAGE = """A1 (i): Distribution of Establishments and Persons Engaged
District/Divisional Secretariat
Alpha 30 100.0% 90 100.0%
One 10 33.3% 30 33.3%
Two Long Name
20 66.7% 60 66.7%
"""
MATCHES = {"11:One": ("LK1103", "11"), "11:Two Long Name": ("", "11")}
CATALOG = Path(__file__).resolve().parents[2] / "catalog"


def test_parse_takes_wrapped_labels() -> None:
    (district,) = ec.parse_annex({53: PAGE})
    assert (district.name, district.establishments, district.persons) == ("Alpha", 30, 90)
    assert [(r.name, r.persons) for r in district.rows] == [("One", 30), ("Two Long Name", 60)]


def test_unmatched_rows_are_reported_not_dropped() -> None:
    res = ec.build_result(ec.parse_annex({53: PAGE}), MATCHES, 90, "0" * 64)
    assert [r["value"] for r in res.rows] == [10, 30]
    assert len(res.unmatched) == 1 and "60 persons engaged" in res.unmatched[0]
    assert all(ok for _, ok, _ in res.checks)


def test_wrong_total_fails_a_check() -> None:
    res = ec.build_result(ec.parse_annex({53: PAGE}), MATCHES, 91, "0" * 64)
    assert [ok for _, ok, _ in res.checks] == [True, False, True]


def test_unknown_division_stops_the_build() -> None:
    with pytest.raises(ValueError, match="no single match-file district"):
        ec.build_result(ec.parse_annex({53: PAGE}), {"11:One": ("LK1103", "11")}, 90, "0" * 64)


def test_match_file_is_one_row_per_division() -> None:
    matches = ec.load_matches(CATALOG)
    ids = [g for g, _ in matches.values() if g]
    assert len(matches) == 331
    assert len(ids) == len(set(ids)) == 330
