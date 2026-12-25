"""Files of the fifth December 2026 source scan (vital statistics, jobs, banks, forest, others).

The Central Bank tables of the same scan are not here: its server refuses this program (403).
"""

from __future__ import annotations

import csv
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from slf.recorded_tables_files import RESERVED, fetch
from slf.research_layers_sources import File, zenodo
from slf.sector_tables_files import NOT_STATED
from slf.snapshot import SnapshotRef, snapshot_bytes
from slf.storage import Storage

VITAL = "rgd-vital-statistics"
LAND = "land-registry-documents"
JOBS = "private-employment-survey"
POVERTY = "mpi-2019"
FOREST = "forest-tree-crops-1992"
MONUMENTS = "archaeology-monuments"
EXPRESSWAYS = "expressway-traffic"
CLIMATE = "climate-projections"
SOIL = "soilgrids"
QUAKES = "earthquakes-2016"
STARTER = "climate-risk-starter-kit"
HEAT = "colombo-heat-2020"
STORMS = "low-pressure-tracks"
YIELD_ERRORS = "paddy-yield-errors"
INSCRIPTIONS = "inscriptions-index"

LISTS = {VITAL: "rgd-vital-statistics.csv", LAND: "land-registry-monthly.csv"}
LABOUR = "https://labourdept.gov.lk"
PARLIAMENT = "https://www.parliament.lk/uploads"
CCKP = "https://cckpapi.worldbank.org/cckp/v1"
CRS84 = "http://www.opengis.net/def/crs/EPSG/0/4326"
SOILS = ("phh2o", "soc", "clay", "sand", "nitrogen")
DEPTHS = ("0-5cm", "5-15cm", "15-30cm")
SCENARIOS = ("ssp126", "ssp245", "ssp370", "ssp585")
FUTURES = ("2020-2039", "2040-2059", "2060-2079", "2080-2099")
CLIMATE_VARIABLES = ("tas", "pr")
MAGIC = {
    "pdf": (b"%PDF",), "xls": (b"\xd0\xcf\x11\xe0", b"PK"), "xlsx": (b"PK",), "zip": (b"PK",),
    "tif": (b"II", b"MM"),
}  # fmt: skip


def listed(catalog: Path, dataset: str) -> list[dict[str, str]]:
    with (catalog / "file-lists" / LISTS[dataset]).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def climate_url(variable: str, period: str, scenario: str, part: str) -> str:
    code = f"cmip6-x0.25_climatology_{variable}_climatology_annual_{period}_{part}_{scenario}_ensemble_all_mean"
    return f"{CCKP}/{code}/LKA?_format=json"


def _climate() -> list[File]:
    runs = [("1995-2014", "historical"), *((p, s) for s in SCENARIOS for p in FUTURES)]
    return [
        File("worldbank", CLIMATE, climate_url(v, p, s, part), f"{v}-{s}-{p}-{part}.json",
             "CC BY 4.0 (World Bank open data terms; not confirmed for this portal)")
        for v in CLIMATE_VARIABLES for p, s in runs for part in ("median", "p10", "p90")
    ]  # fmt: skip


def _soil() -> list[File]:
    return [
        File("isric", SOIL,
             f"https://maps.isric.org/mapserv?map=/map/{v}.map&SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage"
             f"&COVERAGEID={v}_{d}_mean&FORMAT=image/tiff&SUBSET=long(79.4,82.1)&SUBSET=lat(5.8,10.0)"
             f"&SUBSETTINGCRS={CRS84}&OUTPUTCRS={CRS84}", f"{v}-{d}.tif")
        for v in SOILS for d in DEPTHS
    ]  # fmt: skip


def files(catalog: Path) -> list[File]:
    heat = [f"heat_stress_indicators.{x}" for x in ("shp", "shx", "dbf", "prj", "cpg")]
    paddy = ("yield_standard_errors.csv", "final_gross_to_net.csv", "panel_vs_dcs_qc.csv")
    return [
        *(File("registrar-general", d, r["url"], r["name"], NOT_STATED)
          for d in LISTS for r in listed(catalog, d)),
        File("labour-department", JOBS, f"{LABOUR}/downloads/stat/as2020.pdf", "survey-2020.pdf", RESERVED),
        File("labour-department", JOBS,
             f"{LABOUR}/downloads/stat/privete%20and%20semi%20government%20secoter%20employment%202021%20.pdf",
             "survey-2021.pdf", RESERVED),
        File("labour-department", JOBS,
             f"{LABOUR}/wp-content/uploads/2025/07/Annual-Survey-of-Private-and-Semi-Government-Sector-Employment-2022.pdf",
             "survey-2022.pdf", RESERVED),
        File("dcs", POVERTY,
             "https://www.unicef.org/srilanka/media/3706/file/Sri%20Lanka%E2%80%99s%20Multidimensional%20Poverty%20Index%202019%20Results:%20National%20and%20Child%20Analysis.pdf",
             "mpi-2019.pdf", NOT_STATED),
        File("fao", FOREST, "https://www.fao.org/4/ad678e/AD678E10.htm", "tables.html", NOT_STATED),
        File("archaeology-department", MONUMENTS, f"{PARLIAMENT}/businessdocs/english/23079_english_2026-01-20.pdf",
             "report-2024.pdf", NOT_STATED),
        File("ministry-of-highways", EXPRESSWAYS, f"{PARLIAMENT}/documents/paperspresented/1721882192099406.pdf",
             "report-2023.pdf", NOT_STATED),
        *_climate(),
        *_soil(),
        File("figshare", QUAKES, "https://ndownloader.figshare.com/files/56170390", "earthquakes.csv"),
        File("zenodo", STARTER, zenodo(16540042, "LKA.zip"), "LKA.zip", "CC BY-SA 4.0"),
        *(File("zenodo", HEAT, zenodo(7734967, n), n) for n in heat),
        File("zenodo", STORMS, zenodo(17175589, "lps_v4.1-era5-1940-2025.csv"), "tracks.csv"),
        *(File("zenodo", YIELD_ERRORS, zenodo(23039720, n), n) for n in paddy),
        File("zenodo", INSCRIPTIONS, zenodo(6606679, "Sri%20Lanka%20inscriptions.xlsx"), "inscriptions.xlsx"),
    ]  # fmt: skip


def complete(name: str, content: bytes) -> bool:
    """Whether the bytes are the kind of file the name says, and not cut off or an error page."""
    end = name.rsplit(".", 1)[-1]
    if end in MAGIC and not content.startswith(MAGIC[end]):
        return False
    if end == "pdf":
        return re.search(rb"%%EOF", content[-4096:]) is not None
    if end == "json":
        return bool(json.loads(content).get("data"))
    if end == "csv":
        return not content.lstrip().startswith(b"<")
    return len(content) > 0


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
            # Two scenarios can give the same number: keep both answers, each under its own name.
            known={} if f.dataset == CLIMATE else None,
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
