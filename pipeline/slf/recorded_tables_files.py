"""Files of the fourth December 2026 source scan (public employees, health survey, prisons, rice)."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException

from slf.research_layers_sources import TLS, USER_AGENT, File, zenodo
from slf.sector_tables_files import NOT_STATED, acceptable
from slf.snapshot import SnapshotRef, snapshot_bytes
from slf.storage import Storage

EMPLOYMENT = "public-employment-census"
SURVEY = "dhs-2016"
CHILD = "child-protection-complaints"
PRISONS = "prison-statistics"
LITERACY = "computer-literacy"
RICE_2021 = "rice-map-2021"
LANDSLIDES = "ditwah-landslide-cells"

DCS = "https://www.statistics.gov.lk/Resource/en"
NCPA = "https://childprotection.gov.lk/images/lem-statistics"
DOP = "http://prisons.gov.lk/web/wp-content/uploads"
WINS = "https://ihp-wins.unesco.org/dataset/272b43ab-f629-4996-b85a-c4cb6a70f136/resource"
RESERVED = "All rights reserved (site footer)"

EMPLOYMENT_YEARS = (1951, 1980, 1985, 1990, 1994, 1998, 2002, 2006, 2016)
CHILD_FILES = {
    **{y: f"Statistical_data_-_Year_{y}.pdf" for y in (*range(2010, 2017), 2020)},
    **{y: f"Statistical_Data_-_Year_{y}.pdf" for y in (2017, 2018, 2019, 2021)},
    2022: "statistical-data-2022.pdf",
    2023: "Statistical-data-as-at-_20231231.pdf",
    2024: "Child_Abuse_and_Other_child_related_complaints_reported_to_NCPA_2024.pdf",
    2025: "NCPA_Statistics-e-20251231.pdf",
    2026: "1929_Complaint_up_to_e_20261031.pdf",
}
# Volume -> upload folder. Each volume covers the years before the one in its name.
PRISON_VOLUMES = {
    **{y: "2020/08" for y in range(2013, 2021)},
    2021: "2021/05", 2022: "2022/12", 2023: "2023/05", 2024: "2024/05",
}  # fmt: skip


def files() -> list[File]:
    return [
        *(File("dcs", EMPLOYMENT, f"{DCS}/PublicEmployment/census_reports/FinalReport{y}.pdf",
               f"final-report-{y}.pdf", NOT_STATED) for y in EMPLOYMENT_YEARS),
        File("dcs", EMPLOYMENT, f"{DCS}/PublicEmployment/census_reports/EmpCen2024_Preliminary_Report.pdf",
             "preliminary-report-2024.pdf", NOT_STATED),
        File("dcs", SURVEY, "https://www.aidsdatahub.org/sites/default/files/resource/srilanka-dhs-2016.pdf",
             "dhs-2016.pdf", NOT_STATED),
        *(File("ncpa", CHILD, f"{NCPA}/{name}", f"complaints-{y}.pdf", RESERVED)
          for y, name in CHILD_FILES.items()),
        *(File("department-of-prisons", PRISONS, f"{DOP}/{folder}/prison-statistics-{y}.pdf",
               f"volume-{y}.pdf", RESERVED) for y, folder in PRISON_VOLUMES.items()),
        File("dcs", LITERACY, f"{DCS}/ComputerLiteracy/Bulletins/AnnualBuletinComputerLiteracy-2024.pdf",
             "annual-2024.pdf", NOT_STATED),
        File("dcs", LITERACY, f"{DCS}/ComputerLiteracy/Bulletins/2025-FirstSixMonths.pdf",
             "first-half-2025.pdf", NOT_STATED),
        File("zenodo", RICE_2021, zenodo(20923150, "SouthAsiaRice_Sri_Lanka.zip"),
             "sri-lanka.zip", "CC BY 4.0"),
        File("unesco-ihp-wins", LANDSLIDES,
             f"{WINS}/acf55a75-ebf6-43f2-9600-962b55f08847/download/srilanka_landslide_4326_cog.tif",
             "landslides.tif", "CC BY-SA"),
    ]  # fmt: skip


def fetch(url: str, tries: int = 12) -> bytes:
    """The whole file. Large scans here break off part-way, so carry on from where they stopped."""
    parts, have, size = [], 0, None
    for attempt in range(tries):
        headers = {"User-Agent": USER_AGENT} | ({"Range": f"bytes={have}-"} if have else {})
        try:
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=120, context=TLS) as response:
                if have and response.status != 206:
                    parts, have = [], 0  # the server sends it from the start again
                if size is None and (length := response.headers.get("Content-Length")):
                    size = int(length)
                while chunk := response.read1(1 << 20):
                    parts.append(chunk)
                    have += len(chunk)
        except urllib.error.HTTPError as error:
            if error.code < 500 and error.code != 429:
                raise
        except (OSError, HTTPException):
            pass
        if have and (size is None or have == size):
            return b"".join(parts)
        time.sleep(min(2**attempt, 30))
    raise ValueError(f"incomplete: {have:,} of {size or 0:,} bytes")


def complete(name: str, content: bytes) -> bool:
    """A PDF that was cut off has no end mark."""
    if name.endswith(".pdf"):
        return acceptable(name, content) and re.search(rb"%%EOF", content[-4096:]) is not None
    if name.endswith(".tif"):
        return content[:2] in (b"II", b"MM")
    return acceptable(name, content)


def snapshot(
    storage: Storage, only: str | None = None, workers: int = 4
) -> tuple[list[SnapshotRef], list[str]]:
    """Fetch what is not held yet. Returns the new snapshots and every file that failed."""
    wanted = [f for f in files() if only in (None, f.dataset)]
    held = set()
    for source, dataset in {(f.source, f.dataset) for f in wanted}:
        for key in storage.list(f"raw/{source}/{dataset}"):
            if key.endswith(".meta.json"):
                held.add((dataset, json.loads(storage.get(key))["key"].rsplit("/", 1)[1]))

    def one(f: File) -> SnapshotRef:
        content = fetch(f.url)
        if not complete(f.name, content):
            raise ValueError(f"not the whole expected file: {len(content):,} bytes")
        return snapshot_bytes(
            storage, source=f.source, dataset=f.dataset, filename=f.name, content=content,
            url=f.url, licence_note=f"Stated licence: {f.licence}",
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
