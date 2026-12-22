import datetime as dt
from pathlib import Path

import pytest

from slf import research_panels as rp
from slf.schemas import Observation
from slf.stat_tables import Snap, load_matches

SNAP = Snap(Path("x.csv"), "0" * 64, None, "20261223T000000Z")
CATALOG = Path(__file__).resolve().parents[2] / "catalog"
PLACES = {"JAFFNA": "LK41", "KILINOCHCHI": "LK45", "kilinochchi": "LK45"}


def paddy(district: str, year: int, season: str = "Yala", **cells: str) -> dict[str, str]:
    columns = [c for c, _, _ in rp.PADDY_COLUMNS]
    splits = [f"{c}_{s}" for c in columns if c != "production_t" for s in rp.SCHEMES]
    base = dict.fromkeys(columns + splits, "")
    return {**base, "district": district, "season": season, "year": str(year), **cells}


def dengue(**over: str) -> dict[str, str]:
    base = {
        "district": "Jaffna",
        "year": "2010",
        "week": "1",
        "week_end_date": "2010-01-08",
        "dengue_cases": "3.0",
        "dengue_cases_method": "WER_cumulative_diff",
        "qc_printed_total_mismatch": "False",
        "cases_first_reported": "2",
    }
    return {**base, **over}


def lepto(year: int, month: int, cases: int) -> dict[str, str]:
    return {
        "district": "Jaffna",
        "pcode": "LK41",
        "year": str(year),
        "month": str(month),
        "Dengue": str(cases),
        "Leptospirosis": str(cases),
    }


def valid(rows: list[dict]) -> None:
    for r in rows:
        Observation(**{k: v for k, v in r.items() if k != "extraction_note"})


def test_maha_is_labelled_by_harvest_year() -> None:
    assert rp.paddy_period("Maha", 2011)[0] == "2010/11-maha"
    assert rp.paddy_period("Maha", 2000)[0] == "1999/00-maha"
    assert rp.paddy_period("Yala", 2012)[0] == "2012-yala"


def test_week_dates_follow_the_report_series() -> None:
    assert rp.week_dates(dt.date(2010, 1, 8), 2010, 1, False)[0] == dt.date(2010, 1, 2)
    assert rp.week_dates(dt.date(2026, 11, 13), 2026, 46, True) == (
        dt.date(2026, 11, 9),
        dt.date(2026, 11, 15),
    )
    with pytest.raises(ValueError, match="does not contain"):
        rp.week_dates(dt.date(2026, 11, 13), 2026, 45, True)


def test_adjusted_dengue_values_are_estimates_and_gaps_stay_visible() -> None:
    rows = [
        dengue(),
        dengue(week="2", week_end_date="2010-01-15", dengue_cases="2.5"),
        dengue(week="3", week_end_date="2010-01-22", dengue_cases="", cases_first_reported=""),
        dengue(district="Nowhere"),
    ]
    res = rp.build_dengue(rows, {"Jaffna": "LK41"}, SNAP)
    main = [r for r in res.rows if r["indicator_id"] == "dengue_cases_weekly_harmonised"]
    assert [r["data_nature"] for r in main[:2]] == ["administrative_count", "modelled_estimate"]
    assert (main[2]["value"], main[2]["value_status"]) == (None, "not_available")
    assert len(res.unmatched) == 1
    valid(res.rows)


def test_spellings_merge_by_cell_and_a_conflict_fails() -> None:
    a = paddy("KILINOCHCHI", 1984, yield_kg_ha="2978.0")
    b = paddy("kilinochchi", 1984, production_t="20400.0")
    res = rp.build_paddy([a, b], [], PLACES, SNAP, SNAP)
    assert sorted(r["value"] for r in res.rows) == [2978.0, 20400.0]
    assert all(ok for _, ok, _ in res.checks)
    valid(res.rows)
    b["yield_kg_ha"] = "3000.0"
    res = rp.build_paddy([a, b], [], PLACES, SNAP, SNAP)
    assert not all(ok for _, ok, _ in res.checks)
    assert [r["value"] for r in res.rows if "yield" in r["indicator_id"]] == [None]


def test_old_jaffna_schemes_and_zero_yields() -> None:
    rows = [
        paddy("JAFFNA", 1983, sown_extent_ha="6852.0"),
        paddy("KILINOCHCHI", 1984, yield_kg_ha="0.0"),
        paddy("JAFFNA", 1985, sown_extent_ha="10.0"),
        paddy("UDAWALAWE", 1985, sown_extent_ha="5.0"),
    ]
    res = rp.build_paddy(rows, [], PLACES, SNAP, SNAP)
    assert {(r["geography_id"], r["period"], r["value"]) for r in res.rows} == {
        ("LK45", "1984-yala", None),
        ("LK41", "1985-yala", 10.0),
    }
    assert len(res.unmatched) == 2
    notes = {r["period"]: r["extraction_note"] for r in res.rows}
    assert "listed separately" in notes["1985-yala"] and "may include" in notes["1984-yala"]


def test_copied_years_are_withheld_and_a_new_copy_fails() -> None:
    rows = [lepto(2015, 1, 4), lepto(2015, 2, 6), lepto(2019, 1, 5), lepto(2019, 2, 5)]
    rows += [lepto(2021, 1, 3), lepto(2021, 2, 7), lepto(2022, 1, 1), lepto(2022, 2, 2)]
    res = rp.build_lepto(rows, {"Jaffna": "LK41"}, SNAP, [])
    assert all(ok for _, ok, _ in res.checks)
    assert {r["period"][:4] for r in res.rows if r["value"] is None} == {"2019", "2021"}
    valid(res.rows)
    copy = [lepto(2023, 1, 2), lepto(2023, 2, 1)]
    res = rp.build_lepto(rows + copy, {"Jaffna": "LK41"}, SNAP, [])
    assert not all(ok for _, ok, _ in res.checks)


def test_gdp_needs_code_and_name_to_match() -> None:
    row = {"GID_0": "LKA", "GID_1": "LKA.108_1", "region": "Western", "year": "2013", "pop": "10"}
    row |= {"grp_lcu": "1000", "grp_pc_lcu": "100"}
    row |= {"ag_grp_pc_lcu": "10", "man_grp_pc_lcu": "30", "serv_grp_pc_lcu": "50"}
    gid = rp.load_gid(CATALOG)
    res = rp.build_gdp([row, {**row, "region": "Uva"}, {**row, "GID_0": "IND"}], gid, SNAP)
    assert [r["geography_id"] for r in res.rows] == ["LK1"] * 5
    assert len(res.unmatched) == 1
    valid(res.rows)


def test_reviewed_files_cover_every_district_and_province() -> None:
    for dataset in (rp.DENGUE_ID, rp.PADDY_ID, rp.LEPTO_ID):
        matches = load_matches(CATALOG, dataset, rp.MATCH_FILE)
        assert len({m.geography_id for m in matches.values()}) == 25
    assert sorted(g for g, _ in rp.load_gid(CATALOG).values()) == [f"LK{i}" for i in range(1, 10)]
