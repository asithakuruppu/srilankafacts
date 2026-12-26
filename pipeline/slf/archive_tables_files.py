"""Files of the sixth December 2026 source scan (survey archive, weekly diseases, others)."""

from __future__ import annotations

import csv
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from slf.recorded_tables_files import fetch
from slf.research_layers_sources import File, zenodo
from slf.sector_tables_files import NOT_STATED
from slf.snapshot import SnapshotRef, snapshot_bytes
from slf.storage import Storage

DISEASES = "notified-diseases-weekly"
INCOME = "hies-district-tables"
LABOUR = "lfs-district-tables"
INDUSTRY = "industry-survey"
SCHOOLS = "school-census-2006-2008"
HEALTH = "dhs-2006"
FARMS = "agriculture-households-1988"
CHILDREN = "child-activity-2009"
MARRIAGES = "marriages-1993"
ELEPHANTS = "elephant-compensation"
SPICES = "export-crops"
LEGAL = "legal-aid-2024"
PENSIONS = "pension-payments"
DRIVERS = "forest-loss-drivers"
WATER_RISK = "aqueduct-water-risk"
CHINA = "aiddata-chinese-finance"
KARAINAGAR = "karainagar-groundwater"

DISC = (
    "https://raw.githubusercontent.com/SMART-Research/DISC/51f6ed4c2d74a15ed3c43e86ad2a3bb5c8dc2bd6"
)
NADA = "https://nada.statistics.gov.lk/index.php/catalog"
PAPERS = "https://www.parliament.lk/uploads/documents/paperspresented"
BUSINESS = "https://www.parliament.lk/uploads/businessdocs/english"
# dataset, name kept here, entry in the archive, file number
ARCHIVE = (
    (INCOME, "hies-1990-91.pdf", 31, 574),
    (INCOME, "hies-1995-96.pdf", 33, 588),
    (INCOME, "hies-2005.pdf", 34, 605),
    (INCOME, "hies-2009-10.pdf", 36, 711),
    (INCOME, "hies-2012-13-preliminary.pdf", 37, 777),
    (LABOUR, "lfs-2002.pdf", 17, 127),
    (LABOUR, "lfs-2004.pdf", 19, 168),
    (LABOUR, "lfs-2006.pdf", 336, 2953),
    (LABOUR, "lfs-2008.pdf", 435, 4102),
    (LABOUR, "lfs-2009.pdf", 24, 4564),
    (LABOUR, "lfs-2011.pdf", 26, 473),
    (LABOUR, "lfs-2012.pdf", 27, 491),
    (LABOUR, "lfs-2013.pdf", 28, 548),
    (LABOUR, "lfs-2014.pdf", 29, 560),
    (LABOUR, "lfs-2020.pdf", 481, 4510),
    (LABOUR, "lfs-2021.pdf", 486, 4517),
    (LABOUR, "lfs-2022.pdf", 488, 4525),
    (LABOUR, "lfs-2023.pdf", 489, 4531),
    *((INDUSTRY, f"asi-2006-table-{t}.pdf", 193, n) for t, n in ((7, 1823), (8, 3953), (9, 1825))),
    *((INDUSTRY, f"asi-2007-table-{t}.pdf", 194, n) for t, n in ((7, 1862), (8, 1863), (9, 1864))),
    (INDUSTRY, "asi-2008-report.pdf", 195, 1894),
    (SCHOOLS, "school-census-2006.pdf", 208, 2040),
    (SCHOOLS, "school-census-2007.pdf", 209, 2045),
    (SCHOOLS, "school-census-2008.pdf", 210, 2057),
    *((HEALTH, f"{name}.pdf", 45, n) for name, n in (
        ("ampara", 872), ("anuradhapura", 876), ("badulla", 878), ("batticaloa", 871),
        ("colombo", 863), ("galle", 868), ("hambantota", 870), ("kalutara", 864),
        ("kandy", 865), ("kegalle", 882), ("kurunegala", 874), ("matale", 866),
        ("matara", 869), ("monaragala", 879), ("nuwara-eliya", 867), ("polonnaruwa", 877),
        ("puttalam", 875), ("ratnapura", 880), ("ratnapura-second", 881), ("trincomalee", 873),
    )),
    (FARMS, "report-1988-89.pdf", 39, 799),
    (CHILDREN, "report-2009.pdf", 245, 2273),
    *((MARRIAGES, f"table-1-{t}.pdf", 375, 3359 + t) for t in range(1, 9)),
)  # fmt: skip
MAGIC = {"pdf": (b"%PDF",), "zip": (b"PK",), "tif": (b"II", b"MM")}


def files(catalog: Path) -> list[File]:
    with (catalog / "file-lists" / f"{DISEASES}.csv").open(encoding="utf-8") as f:
        weeks = [r["name"] for r in csv.DictReader(f)]
    return [
        *(File("smart-research", DISEASES, f"{DISC}/dataraw/{n}", n, "GPL-3 (software licence)") for n in weeks),
        *(File("dcs", d, f"{NADA}/{entry}/download/{number}", name, NOT_STATED) for d, name, entry, number in ARCHIVE),
        File("wildlife-department", ELEPHANTS, f"{PAPERS}/1760331579006998.pdf", "report-2024.pdf", NOT_STATED),
        File("wildlife-department", ELEPHANTS, f"{PAPERS}/1734493119099693.pdf", "report-2023.pdf", NOT_STATED),
        File("export-agriculture-department", SPICES, f"{PAPERS}/performance-report-department-of-export-agriculture-2014.pdf", "report-2014.pdf", NOT_STATED),
        File("export-agriculture-department", SPICES, f"{PAPERS}/administration_report_department_of_export_agriculture_2010.pdf", "report-2010.pdf", NOT_STATED),
        File("legal-aid-commission", LEGAL, f"{BUSINESS}/24033_english_2026-07-24.pdf", "report-2024.pdf", NOT_STATED),
        File("pensions-department", PENSIONS, f"{BUSINESS}/22387_english_2025-09-09.pdf", "report-2024.pdf", NOT_STATED),
        File("pensions-department", PENSIONS, f"{PAPERS}/1728987258061066.pdf", "report-2023.pdf", NOT_STATED),
        File("zenodo", DRIVERS, zenodo(19485190, "drivers_forest_loss_1km_2001_2025_v1_3.tif"), "drivers.tif"),
        File("wri", WATER_RISK, "https://files.wri.org/aqueduct/aqueduct-4-0-water-risk-data.zip", "aqueduct-4-0.zip"),
        File("aiddata", CHINA, "https://github.com/aiddata/gcdf-geospatial-data/releases/download/v3.0.1/all_combined_global.gpkg.zip", "all_combined_global.gpkg.zip", "ODC-By 1.0 (projects), ODbL 1.0 (shapes)"),
        File("ukceh", KARAINAGAR, "https://data-package.ceh.ac.uk/data/ba22d53b-4eee-48a1-b6f3-653d252c0358.zip", "karainagar.zip", "Open Government Licence v3.0"),
    ]  # fmt: skip


def complete(name: str, content: bytes) -> bool:
    """Whether the bytes are the kind of file the name says, and not cut off or an error page."""
    end = name.rsplit(".", 1)[-1]
    if end in MAGIC and not content.startswith(MAGIC[end]):
        return False
    if end == "pdf":
        return re.search(rb"%%EOF", content[-4096:]) is not None
    if end == "zip":
        return b"PK\x05\x06" in content[-65557:]
    return len(content) > 0 and not content.lstrip().startswith(b"<")


def snapshot(
    storage: Storage, catalog: Path, only: str | None = None, workers: int = 6
) -> tuple[list[SnapshotRef], list[str]]:
    """Fetch what is not held yet. Returns the new snapshots and every file that failed."""
    wanted = [f for f in files(catalog) if only in (None, f.dataset)]
    held = set()
    for source, dataset in {(f.source, f.dataset) for f in wanted}:
        for key in storage.list(f"raw/{source}/{dataset}"):
            if key.endswith(".meta.json"):
                held.add((dataset, json.loads(storage.get(key))["key"].rsplit("/", 1)[1]))

    def one(f: File) -> SnapshotRef:
        content = fetch(f.url, tries=5)
        if not complete(f.name, content):
            raise ValueError(f"not the whole expected file: {len(content):,} bytes")
        return snapshot_bytes(
            storage, source=f.source, dataset=f.dataset, filename=f.name, content=content,
            url=f.url, licence_note=f"Stated licence: {f.licence}",
            known={},  # keep equal files under both names: a repeated week must stay visible
        )  # fmt: skip

    refs, failed = [], []
    with ThreadPoolExecutor(workers) as pool:
        jobs = {pool.submit(one, f): f for f in wanted if (f.dataset, f.name) not in held}
        for job, f in jobs.items():
            try:
                refs.append(job.result())
            except Exception as error:  # keep the rest, report every failure
                failed.append(f"{f.dataset}/{f.name}: {error!r}")
    return refs, failed
