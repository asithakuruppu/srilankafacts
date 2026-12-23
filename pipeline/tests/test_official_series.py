from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from slf import handbooks as hb
from slf import official_series as series
from slf import official_series_changes as ch
from slf import official_series_files as files

CATALOG = Path(__file__).resolve().parents[2] / "catalog"
NAMES = {"galle": "LK3139", "hikkaduwa": "LK3121", "elpitiya": "LK3109"}


def page(*rows: str) -> list[hb.Placed]:
    return [[]] + [[(i * 50.0, w) for i, w in enumerate(row.split())] for row in rows]


def test_rows_and_total_are_read() -> None:
    lines = page(
        "Division Cars Buses", "Galle 10 1", "Hikkaduwa 20 2", "Elpitiya 30 -", "Total 60 3"
    )
    table = hb.read_table(lines, NAMES, 2)
    assert not table.problem
    assert table.rows["elpitiya"] == [30, 0]
    assert table.total == [60, 3]
    assert hb.column_gaps(table) == [0, 0]


def test_unknown_name_or_missing_row_refuses_the_table() -> None:
    assert "unknown" in hb.read_table(page("Galle 10 1", "Atlantis 20 2"), NAMES, 2).problem
    assert hb.read_table(page("Galle 10 1", "Hikkaduwa", "Elpitiya 3 4"), NAMES, 2).problem


def test_page_footer_does_not_cut_the_table() -> None:
    lines = page(
        "Galle 10 1", "Hikkaduwa 20 2", "Statistical Hand Book Galle 0 2022", "Elpitiya 30 3"
    )
    assert len(hb.read_table(lines, NAMES, 2).rows) == 3


def test_split_division_keeps_its_old_id_until_both_parts_are_listed() -> None:
    places = hb.Places(CATALOG)
    ids = {g: n for n, g in places.names["LK23"].items()}
    west, east = ids["LK2321"], ids["LK2303"]
    assert places.resolve("LK23", [west])[west] == "LK-ADM3-V2012-23-01"
    assert places.resolve("LK23", [west, east]) == {west: "LK2321", east: "LK2303"}


def test_missing_divisions_are_noticed() -> None:
    places = hb.Places(CATALOG)
    every = {g for g in places.names["LK23"].values()}
    assert not places.missing("LK23", every)
    old = {f"LK-ADM3-V2012-23-0{i}" for i in range(1, 6)}
    assert not places.missing("LK23", old)
    assert places.missing("LK23", old - {"LK-ADM3-V2012-23-01"})


def test_doubled_source_table_is_withheld() -> None:
    assert "2025-LK23-teachers.pdf" in series.WITHHELD


def test_name_file_keeps_each_division_in_its_district() -> None:
    names = pd.read_csv(CATALOG / "geographies/name-matches/dcs-handbooks-ds.csv")
    assert names.geography_id.notna().all()
    normal = names[names.geography_id.str.fullmatch(r"LK\d{4}")]
    assert (normal.geography_id.str[:4] == normal.district_id).all()
    assert not names.duplicated(["district_id", "source_label"]).any()


def test_wanted_tables_are_unique() -> None:
    wanted = [t.name for t in files.handbook_tables(CATALOG)]
    assert len(wanted) == len(set(wanted)) == 2000


def test_parts_are_added_and_incomplete_parts_left_out() -> None:
    split = {"b": ("old", {"b", "c"}), "c": ("old", {"b", "c"})}
    assert ch.join_split(pd.Series({"a": 1.0, "b": 2.0, "c": 3.0}), split).to_dict() == {
        "a": 1,
        "old": 5,
    }
    assert ch.join_split(pd.Series({"a": 1.0, "b": 2.0}), split).to_dict() == {"a": 1}


def test_large_step_is_flagged() -> None:
    data = pd.DataFrame({
        "dataset_id": "d", "indicator_id": "i", "part": "", "source_locator": "t",
        "geography_id": ["x", "x", "y", "y"], "period": ["2018", "2019"] * 2,
        "value": [100.0, 900.0, 100.0, 120.0],
    })  # fmt: skip
    assert ch.jumps(data).geography_id.tolist() == ["x"]


def test_newest_edition_wins() -> None:
    newest = series.Newest()
    for edition, value in ((2020, 5.0), (2018, 9.0)):
        newest.put("s", "2017", {"LK11": value}, edition, None, "")  # type: ignore[arg-type]
    held = str(newest.held)
    assert "5.0" in held
    assert "9.0" not in held


@pytest.mark.parametrize("year", ["2020"])
def test_typed_admissions_add_up(year: str) -> None:
    rows = pd.read_csv(CATALOG.parent / "overrides/ugc-university-admissions.csv")
    values = rows[rows.target.str.startswith(f"edition {year}")].new_value.astype(float).to_list()
    assert np.isclose(sum(values[:-1]), values[-1])
