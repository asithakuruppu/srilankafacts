from pathlib import Path

import numpy as np
import pytest

from slf import new_sources as ns
from slf import new_sources_files as files

CATALOG = Path(__file__).resolve().parents[2] / "catalog"


def line(text: str) -> ns.Words:
    return [(float(i * 50), w) for i, w in enumerate(text.split())]


def test_words_become_lines_ordered_left_to_right(tmp_path: Path) -> None:
    rows = ["1\t90\t95\t10\t5", "1\t10\t40\t11\tGalle", "1\t10\t40\t30\tMatara", "2\t1\t2\t3\tnext"]
    (tmp_path / "x.tsv").write_text("\n".join(rows))
    pages = ns.read_words(tmp_path / "x.tsv")
    assert pages[1] == [[(10.0, "Galle"), (90.0, "5")], [(10.0, "Matara")]]
    assert list(pages) == [1, 2]


@pytest.mark.parametrize(
    ("text", "name", "cells"),
    [
        ("Etnuypah Nuwara - Eliya 149 386,171 -", "Etnuypah Nuwara - Eliya", [149, 386171, 0]),
        ("Mrphpah;fs; Teachers 7,553 7,137(2) 7,251", "Mrphpah;fs; Teachers", [7553, 7137, 7251]),
        ("Jaffna 3- 4", "Jaffna", [3, 0, 4]),
        ("Total", "Total", []),
    ],
)
def test_split_line(text: str, name: str, cells: list[float]) -> None:
    assert ns.split_line(line(text)) == (name, cells)


def test_not_available_is_not_zero() -> None:
    _, cells = ns.split_line(line("Gampaha 32.25 n.a. n.a 107.11"))
    assert np.isnan(cells[1:3]).all()
    assert cells[0] == 32.25


def test_label_is_the_longest_name_at_the_end() -> None:
    labels = {"Central": "LK2", "North Central": "LK7"}
    assert ns.label_of("tl North Central", labels) == "North Central"
    assert ns.label_of("Centralville", labels) is None


def test_blank_cell_is_found_by_position() -> None:
    full = [(0.0, "Galle"), (50.0, "1"), (100.0, "2"), (150.0, "3")]
    short = [(0.0, "Kegalle"), (50.0, "17"), (150.0, "2")]
    rows, odd = ns.table_rows(ns.fill_blanks([full, short], 3), {"Galle": "a", "Kegalle": "b"}, 3)
    assert not odd
    assert rows["b"][0] == 17
    assert np.isnan(rows["b"][1])
    assert rows["b"][2] == 2


def test_total_that_does_not_add_up_is_withheld() -> None:
    rows = {"LK": [10.0, 99.0], "LK11": [4.0, 5.0], "LK12": [6.0, 5.0]}
    assert ns.national_gaps(rows, lambda t: 0) == {1: 10.0}
    assert rows["LK"][0] == 10
    assert np.isnan(rows["LK"][1])


def test_repeated_or_wrong_width_rows_are_reported() -> None:
    labels = {"Galle": "a", "Matara": "b"}
    rows, odd = ns.table_rows([line("Galle 1 2"), line("Galle 3 4"), line("Matara 5")], labels, 2)
    assert rows == {"a": [1, 2]}
    assert odd == ["Galle: 2 numbers", "Matara: 1 numbers"]


def reading(globalid: str, level: float, edited: int) -> dict[str, dict[str, object]]:
    a = {"globalid": globalid, "water_level": level, "rain_fall": 0, "EditDate": edited}
    return {"attributes": a}


def test_gauge_captures_merge_and_the_newest_edit_wins() -> None:
    first = {"features": [reading("a", 1.0, 1), reading("b", 2.0, 1)]}
    second = {"features": [reading("b", 2.5, 9), reading("c", 3.0, 9)]}
    merged, edits = ns.merge_readings([("s1", first), ("s2", second)])
    assert dict(zip(merged.globalid, merged.water_level, strict=True)) == {"a": 1, "b": 2.5, "c": 3}
    assert edits == 1


def test_matches_keep_other_geographies_apart() -> None:
    police = ns.load_matches(CATALOG, "police")
    fishing = ns.load_matches(CATALOG, "fisheries")
    units = [g for g in police.values() if "-UNIT-" in g]
    assert len(set(police.values())) == 53  # 45 divisions, 7 units and the total
    assert len(units) == 7
    assert police["Colombo (N)"] != police["Colombo (S)"]
    assert all(g == "LK" or g.startswith("LK-FD-") for g in fishing.values())
    assert set(ns.load_matches(CATALOG, "admin").values()) >= {"LK11", "LK92"}


def test_every_file_and_builder_is_catalogued() -> None:
    held = {f.dataset for f in files.files()}
    for dataset in held | set(ns.BUILDERS):
        assert (CATALOG / "datasets" / f"{dataset}.yaml").exists(), dataset
    for spec in ns.SPECS:
        assert (CATALOG / "indicators" / f"{spec}.yaml").exists(), spec
    assert len(ns.CRIMES) == 29
    assert len(set(ns.CRIMES)) == 29
    assert len(ns.VEHICLES) == 18


def test_gauge_request_leaves_out_staff_accounts() -> None:
    assert not {"Creator", "Editor"} & set(files.GAUGE_FIELDS.split(","))
