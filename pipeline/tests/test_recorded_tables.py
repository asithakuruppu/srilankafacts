"""Parsers of the fourth-scan tables: sideways pages, doubled text, small samples, matrices."""

from __future__ import annotations

import csv
import math
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from slf import recorded_tables as r
from slf import recorded_tables_files as f

CATALOG = Path(__file__).parents[2] / "catalog"
LABELS = {"Colombo": "LK11", "Nuwara Eliya": "LK23", "Kegalle": "LK92", "Total": "LK"}


def line(*words: str) -> list[tuple[float, str]]:
    return [(10.0 * i, w) for i, w in enumerate(words)]


def test_sideways_table_is_read_up_the_page(tmp_path: Path):
    rows = [(3, 100, 700, "Colombo"), (3, 101, 500, "2,553"), (3, 100, 300, "18,984"),
            (3, 120, 700, "Gampaha"), (3, 120, 500, "2,177"), (4, 100, 700, "other")]  # fmt: skip
    path = tmp_path / "x.tsv"
    path.write_text("".join(f"{p}\t{x}\t{x + 1}\t{y}\t{w}\n" for p, x, y, w in rows))
    assert [[w for _, w in x] for x in r.turned(path, 3)] == [
        ["Colombo", "2,553", "18,984"],
        ["Gampaha", "2,177"],
    ]


def test_text_printed_twice_is_kept_once():
    twice = line("Colombo", "Colombo", "2.9", "2.9")
    assert [w for _, w in r.undoubled([twice])[0]] == ["Colombo", "2.9"]
    once = line("Colombo", "2.9", "2.9", "8")
    assert r.undoubled([once])[0] == once


def test_survey_cells():
    assert r.survey_cell("(14.7)") == 14.7
    assert r.survey_cell("-0.7") == -0.7
    assert r.survey_cell("1,731") == 1731
    assert math.isnan(r.survey_cell("*") or 0)
    assert r.survey_cell("women") is None


def test_survey_rows_skip_text_beside_and_take_figures_from_the_next_line():
    lines = [
        line("Colombo", "39.1", "37.1", "1,731", "past", "12", "months"),
        line("Nuwara", "Eliya", "7.3", "6.3", "572"),
        line("Kegalle"),
        line("2.6", "4.1", "2.0"),
        line("Total", "fertility", "rate", "for"),
    ]
    rows, odd = r.survey_rows(lines, LABELS, 3)
    assert rows == {"LK11": [39.1, 37.1, 1731], "LK23": [7.3, 6.3, 572], "LK92": [2.6, 4.1, 2.0]}
    assert odd == ["Total fertility rate for"]


def test_adds_up_reports_and_changes_nothing():
    rows = {"LK": [10.0, 9.0], "LK11": [4.0, 4.0], "LK12": [6.0, 6.0]}
    ok, said = r.adds_up(rows)
    assert not ok and "column 2: 9 printed, places give 10" in said
    assert rows["LK"] == [10.0, 9.0]


def test_months_know_their_length():
    assert r._month(2024, "02")["end"] == "2024-02-29"
    assert r._month(2023, "02")["end"] == "2023-02-28"


def test_complaint_types_over_two_lines():
    held: Any = type("H", (), {"sha256": "x"})()
    lines = [
        line("Type", "of", "abuse", "No", "of", "complaints"),
        line("Child", "Neglect"),
        line("466"),
        line("Total", "466"),
    ]
    got = r._kinds(lines, 2020, held)
    assert [(k["type_as_printed"], k["complaints"]) for k in got] == [("Child Neglect", 466), ("Total", 466)]  # fmt: skip


def test_names_point_to_the_right_district():
    names = r.district_names(CATALOG)
    for odd, usual in {"Kelinochchi": "Kilinochchi", "Kagalle": "Kegalle", "Trncomali": "Trincomalee",
                       "Mullaithivu": "Mullaitivu", "Puttlum": "Puttalam", "Baticoloa": "Batticaloa",
                       "Anuradapura": "Anuradhapura", "Kurunagala": "Kurunegala"}.items():  # fmt: skip
        assert names[odd] == names[usual]
    assert len({v for v in names.values() if len(v) == 4}) == 25


def test_districts_of_1980_never_get_a_present_day_id():
    ids = set(r.names(CATALOG, "admin-1980").values()) - {"LK"}
    assert len(ids) == 24 and all(i.startswith("LK-D80-") for i in ids)
    assert "LK-D80-KILINOCHCHI" not in ids


def test_name_matches_are_unique():
    with CATALOG.joinpath(*r.MATCHES).open(encoding="utf-8") as g:
        rows = list(csv.DictReader(g))
    assert len({(x["scheme"], x["source_label"]) for x in rows}) == len(rows)
    assert all(x["evidence"] for x in rows)


def test_sensitive_indicators_say_what_they_are_not():
    assert "not how much abuse happens" in r.SPECS["child_protection_complaints"].definition
    for i in ("remand_admissions", "convicted_admissions", "drug_offender_admissions"):
        assert "admissions, not people" in r.SPECS[i].definition
    assert all(s.distribution == "downloads_only" for s in r.SPECS.values())


def test_a_cut_off_pdf_is_refused():
    assert not f.complete("x.pdf", b"%PDF-1.4 half a file")
    assert f.complete("x.pdf", b"%PDF-1.4 whole\n%%EOF\n")
    assert not f.complete("x.tif", b"<html>")


class _Reply:
    def __init__(self, body: bytes, status: int, length: int) -> None:
        self.body, self.status, self.headers = body, status, {"Content-Length": str(length)}

    def __enter__(self) -> _Reply:
        return self

    def __exit__(self, *_: object) -> None: ...

    def read1(self, _: int) -> bytes:
        body, self.body = self.body, b""
        return body


def test_download_carries_on_where_it_broke_off(monkeypatch: pytest.MonkeyPatch):
    asked: list[str | None] = []

    def reply(request: Any, **_: object) -> _Reply:
        asked.append(request.get_header("Range"))
        return _Reply(b"abc", 200, 6) if len(asked) == 1 else _Reply(b"def", 206, 3)

    monkeypatch.setattr(urllib.request, "urlopen", reply)
    monkeypatch.setattr(f.time, "sleep", lambda _: None)
    assert f.fetch("https://example.test/x") == b"abcdef"
    assert asked == [None, "bytes=3-"]
