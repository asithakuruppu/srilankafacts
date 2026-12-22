"""Economic Census 2013/14 listing: establishments and persons engaged by DS division.

Source: DCS "Non-Agricultural Economic Activities in Sri Lanka, Economic Census 2013/2014, Listing
Phase", annex tables A1 (i)-(ix), PDF pages 53-61. It counts where non-agricultural work is, not who
travels there.

The tables are on the divisions of 2013 (the 331 of Census 2012). Divisions join only through the
reviewed match file ``catalog/geographies/name-matches/dcs-economic-census-2013-ds.csv``. A row
without a place id (DCS 5224 Kalmunai, D-022) is listed in the QA report with its figures, never
dropped. Rights are unclear, there is no publication decision, and nothing here enters a release.

PDF text comes from ``swift scripts/pdf_pages.swift <pdf> <out_dir> 44 53 54 ... 61`` (macOS).
"""

from __future__ import annotations

import csv
import datetime as dt
import re
from dataclasses import dataclass
from pathlib import Path

from slf.snapshot import SnapshotRef, snapshot_url
from slf.stat_tables import Result, find_snapshot, write_outputs
from slf.storage import Storage

DATASET_ID = "dcs-economic-census-2013"
SOURCE_ID = "dcs"
URL = "http://www.statistics.gov.lk/Economic/Non%20agri.pdf"
FILENAME = "EconomicCensus2013-14-NonAgricultural.pdf"
MATCH_FILE = ("geographies", "name-matches", "dcs-economic-census-2013-ds.csv")
ANNEX_PAGES = range(53, 62)
ALL_ISLAND_PAGE = 44
INDICATORS = (
    ("establishments_non_agricultural", "establishments", "establishments"),
    ("persons_engaged_non_agricultural", "persons", "persons engaged"),
)

_ROW = re.compile(r"^\s*(.*?)\s*([\d,]+)\s+([\d.]+)%\s+([\d,]+)\s+([\d.]+)%\s*$")
_ALL_ISLAND = re.compile(r"^All Island\s+[\d,]+\s+([\d,]+)\s+[\d.]+")


@dataclass(frozen=True)
class DsRow:
    district: str
    name: str
    establishments: int
    persons: int
    page: int


@dataclass(frozen=True)
class District:
    name: str
    establishments: int
    persons: int
    rows: tuple[DsRow, ...]


def _int(text: str) -> int:
    return int(text.replace(",", ""))


def parse_annex(pages: dict[int, str]) -> list[District]:
    """District blocks in print order. A district row is the one whose two shares are 100%.

    Some labels wrap, leaving the name on the line above its figures.
    """
    blocks: list[tuple[str, int, int, list[DsRow]]] = []
    label = ""
    for page in sorted(pages):
        for line in pages[page].splitlines():
            m = _ROW.match(line)
            if not m:
                label = line.strip()
                continue
            name, est, persons = m[1] or label, _int(m[2]), _int(m[4])
            if not name:
                raise ValueError(f"page {page}: figures without a name: {line!r}")
            if float(m[3]) == 100.0 and float(m[5]) == 100.0:
                blocks.append((name, est, persons, []))
            elif not blocks:
                raise ValueError(f"page {page}: division row before any district: {line!r}")
            else:
                blocks[-1][3].append(DsRow(blocks[-1][0], name, est, persons, page))
    return [District(n, e, p, tuple(rows)) for n, e, p, rows in blocks]


def parse_all_island_persons(text: str) -> int:
    for line in text.splitlines():
        m = _ALL_ISLAND.match(line.strip())
        if m:
            return _int(m[1])
    raise ValueError("Table 4.3.1: no 'All Island' row")


def load_matches(catalog_root: Path) -> dict[str, tuple[str, str]]:
    """Source label -> (geography id or '', district code). Labels are unique in this table."""
    out: dict[str, tuple[str, str]] = {}
    with catalog_root.joinpath(*MATCH_FILE).open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = f"{r['district_code']}:{r['source_label']}"
            if key in out:
                raise ValueError(f"match file lists {key} twice")
            out[key] = (r["geography_id"], r["district_code"])
    return out


def match_districts(districts: list[District], matches: dict[str, tuple[str, str]]) -> list[str]:
    """District code per block, taken from the match file rows that cover all its labels."""
    codes: list[str] = []
    for d in districts:
        labels = {r.name for r in d.rows}
        hits = sorted(
            code
            for code in {c for _, c in matches.values()}
            if labels == {k.split(":", 1)[1] for k in matches if k.startswith(f"{code}:")}
        )
        if len(hits) != 1:
            raise ValueError(f"{d.name}: no single match-file district covers its divisions")
        codes.append(hits[0])
    return codes


def build_result(
    districts: list[District],
    matches: dict[str, tuple[str, str]],
    all_island_persons: int,
    snapshot_sha256: str,
) -> Result:
    res = Result(DATASET_ID)
    codes = match_districts(districts, matches)
    bad = [
        d.name
        for d in districts
        if (sum(r.establishments for r in d.rows), sum(r.persons for r in d.rows))
        != (d.establishments, d.persons)
    ]
    res.checks.append(
        ("division rows add up to district rows", not bad, ", ".join(bad) or "all districts")
    )
    total = sum(d.persons for d in districts)
    res.checks.append(
        (
            "districts add up to Table 4.3.1 All Island persons",
            total == all_island_persons,
            f"{total} vs {all_island_persons}",
        )
    )
    res.checks.append(
        (
            "match file and table have the same divisions",
            len(matches) == sum(len(d.rows) for d in districts),
            f"{len(matches)} match rows",
        )
    )
    for code, d in zip(codes, districts, strict=True):
        for r in d.rows:
            geography_id = matches[f"{code}:{r.name}"][0]
            if not geography_id:
                res.unmatched.append(
                    f"{r.name} ({d.name}, p{r.page}): {r.establishments} establishments, "
                    f"{r.persons} persons engaged; no spine id (D-022)"
                )
                continue
            for (indicator, unit, column), value in zip(
                INDICATORS, (r.establishments, r.persons), strict=True
            ):
                res.rows.append(
                    {
                        "claim_id": f"{DATASET_ID}:{geography_id}:{indicator}:2013",
                        "indicator_id": indicator,
                        "geography_id": geography_id,
                        "geography_vintage": "2012",
                        "period": "2013",
                        "time_start": dt.date(2013, 10, 1).isoformat(),
                        "time_end": dt.date(2013, 11, 30).isoformat(),
                        "time_support": "observed_around",
                        "support_type": "area_total",
                        "footprint_ref": geography_id,
                        "information_footprint_ref": geography_id,
                        "universe": "non-agricultural establishments listed in 2013",
                        "collection_method": "enumeration",
                        "sensitivity": "public",
                        "revision_status": "final",
                        "preferred": True,
                        "preferred_reason": f"Only claim for this table in {DATASET_ID}.",
                        "breakdown": None,
                        "value": value,
                        "value_status": "normal",
                        "unit": unit,
                        "data_nature": "census_count",
                        "verification": "machine_extracted",
                        "dataset_id": DATASET_ID,
                        "snapshot_sha256": snapshot_sha256,
                        "source_locator": (
                            f"PDF p{r.page}, annex A1, district {d.name}, row {r.name}, {column}"
                        ),
                        "note_ids": [],
                        "release": None,
                        "extraction_note": "PDF text layer; not checked against page images.",
                    }
                )
    res.notes.append(
        "Counts where non-agricultural work is, not commuting. Divisions are those of 2013; "
        "split divisions keep their 2012 ids (LK-ADM3-V2012-...)."
    )
    return res


def snapshot(storage: Storage) -> SnapshotRef:
    return snapshot_url(
        storage,
        source=SOURCE_ID,
        dataset=DATASET_ID,
        url=URL,
        filename=FILENAME,
        licence_note="No reuse terms found; rights unclear.",
        timeout=300.0,
    )


def build(*, raw_root: Path, catalog_root: Path, pages_dir: Path, out_dir: Path) -> Result:
    snap = find_snapshot(raw_root, SOURCE_ID, DATASET_ID, FILENAME)

    def page(n: int) -> str:
        return (pages_dir / f"page-{n:03d}.txt").read_text(encoding="utf-8")

    res = build_result(
        parse_annex({n: page(n) for n in ANNEX_PAGES}),
        load_matches(catalog_root),
        parse_all_island_persons(page(ALL_ISLAND_PAGE)),
        snap.sha256,
    )
    write_outputs(
        [(res, "Economic Census 2013/14, non-agricultural, by DS division")],
        out_dir,
        "joined by the reviewed match file to DS ids",
    )
    return res
