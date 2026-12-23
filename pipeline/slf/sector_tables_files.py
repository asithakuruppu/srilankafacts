"""Files of the third December 2026 source scan (fisheries, tea, mines, older censuses, others)."""

from __future__ import annotations

import csv
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

from slf.research_layers_sources import File, get, zenodo
from slf.snapshot import SnapshotRef, snapshot_bytes
from slf.storage import Storage

NOT_STATED = "none found"
CENSUS_2001 = "census-2001-district-tables"
CENSUS_1971 = "census-1971-district-tables"
FISHERIES = "fisheries-statistics"
TABLES_2001 = ("file-lists", "census-2001-tables.csv")

GITHUB = "https://raw.githubusercontent.com/nuuuwan"
COMMIT_2001 = "bc283cfb10e1ce4d5cef85b672f97ac425baf746"
COMMIT_1971 = "279fa3c369693d1211859315826173f5ee99e89d"
COMMIT_FISH = "95bdaf3b8830ad16387ceb1d3ace8f51a969f6ed"
# The edition is named by the last year of its figures.
FISH_EDITIONS = {
    2016: "2010s/2017/2017-01-01-fisheries-statistics-20-108a3f9a",
    2017: "2010s/2018/2018-01-01-fisheries-statistics-2018",
    2018: "2010s/2019/2019-01-01-fisheries-statistics-2019",
    2019: "2020s/2020/2020-01-01-fisheries-statistics-2020",
    2020: "2020s/2021/2021-01-01-fisheries-statistics-2021",
    2021: "2020s/2022/2022-01-01-fisheries-statistics-2022",
    2022: "2020s/2023/2023-01-01-fisheries-statistics-20-8b496ed7",
    2023: "2020s/2024/2024-01-01-fisheries-statistics-20-f9a8dcaa",
    2024: "2020s/2024/2024-01-01-annual-fisheries-statis-3847b716",
}
# District tables of the 1971 report that are built. The text was read from page scans by a model.
TABLES_1971 = (
    "2-09", "3-07", "4-01", "4-02", "4-03", "6-05", "6-12", "8-05", "8-08",
)  # fmt: skip
PARLIAMENT = "https://www.parliament.lk/uploads"
HDX = "https://data.humdata.org/dataset"
ARCGIS = "https://services-ap1.arcgis.com/1ZCLYVuEleuUE9sH/arcgis/rest/services"
AGRI_2002 = "https://www.statistics.gov.lk/Agriculture/StaticalInformation/AgriculturalCensus2002"


def tables_2001(catalog: Path) -> list[dict[str, str]]:
    with catalog.joinpath(*TABLES_2001).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _layer(dataset: str, service: str, name: str, pages: int, size: int, extra: str) -> list[File]:
    query = (
        f"{ARCGIS}/{service}/FeatureServer/0/query?where=1%3D1&outSR=4326"
        f"&orderByFields=FID&resultRecordCount={size}&f=geojson&{extra}"
    )
    return [
        File("agrarian-development", dataset, f"{query}&resultOffset={size * i}",
             f"{name}-{i + 1}.geojson", NOT_STATED)
        for i in range(pages)
    ]  # fmt: skip


def files(catalog: Path) -> list[File]:
    root_1971 = f"{GITHUB}/lk_census_1971/{COMMIT_1971}/data/tables"
    copy_2001 = f"{GITHUB}/lk_census_2001/{COMMIT_2001}/data"
    out = [
        File("mof-fisheries", FISHERIES,
             f"{GITHUB}/lk_fisheries/{COMMIT_FISH}/data/lk_fisheries_annual_statistics_reports/{p}/doc.pdf",
             f"fisheries-{y}.pdf", NOT_STATED)
        for y, p in FISH_EDITIONS.items()
    ]  # fmt: skip
    for row in tables_2001(catalog):
        name = row["table"]
        out.append(File("dcs", CENSUS_2001, row["url"], f"{name}.pdf", NOT_STATED))
        if row["use"] == "build":
            out.append(File("dcs", CENSUS_2001, f"{copy_2001}/{name}/data.json", f"{name}.copy.json", NOT_STATED))  # fmt: skip
    for table in TABLES_1971:
        folder = f"{root_1971}/table-{table.split('-')[0]}/table-{table}"
        for kind in ("data.tsv", "original.pdf"):
            out.append(File("dcs", CENSUS_1971, f"{folder}/{kind}", f"{table}.{kind}", NOT_STATED))
    nmac = quote(
        "Mine-Clearance-Progress-and-Contamination-Status-Report1-\u2013-as-of-15-November-2025.pdf"
    )
    idmc = f"{HDX}/52948c12-2790-4d7c-89da-3109526b6067/resource"
    return [
        *out,
        File("tshda", "tea-smallholdings", f"{PARLIAMENT}/businessdocs/english/23804_english_2026-06-25.pdf",
             "tshda-annual-report-2024.pdf", NOT_STATED),
        File("nmac", "mine-contamination", f"https://slnmac.gov.lk/wp-content/uploads/2025/12/{nmac}",
             "status-2025-11-15.pdf", NOT_STATED),
        File("rdd", "rubber-planting", f"{PARLIAMENT}/documents/paperspresented/1755603636019088.pdf",
             "rdd-annual-report-2024.pdf", NOT_STATED),
        File("ministry-of-agriculture", "crop-plan-2026",
             "https://agrimin.gov.lk/wp-content/uploads/2026/01/Cpp-Final-Data-2026-pdf.pdf",
             "crop-plan-2026.pdf", NOT_STATED),
        File("dcs", "agriculture-census-2002", f"{AGRI_2002}/EstateSector", "estates.html", NOT_STATED),
        File("dcs", "agriculture-census-2002", f"{AGRI_2002}/SmallHolding_LessQuarter", "home-gardens.html", NOT_STATED),
        File("jncc", "seagrass-mapping-2026",
             "https://data.jncc.gov.uk/data/ec03c9e2-08b0-4865-982c-28fb3703fea1/ocpp-sri-lanka-seagrass-mapping-2026.pdf",
             "seagrass-mapping-2026.pdf", "Open Government Licence v3.0"),
        File("idmc", "disaster-displacement",
             f"{idmc}/815b04ac-04a4-4c90-b591-3117431416a2/download/internal-displacements-new-displacements-associated-with-disasters_lka.csv",
             "events.csv", "CC BY-IGO"),
        File("idmc", "disaster-displacement",
             f"{idmc}/86798c5c-f2ca-4589-b5f4-89244bb10d8c/download/internal-displacements-new-displacements-idps_lka.csv",
             "years.csv", "CC BY-IGO"),
        File("imf-portwatch", "port-activity",
             f"{HDX}/bdda47c2-e027-4812-a389-93c787355132/resource/e96e5f61-5b20-4e0e-9aa5-a224d7613636/download/sri-lanka-daily-port-activity-data-and-shipment-estimates.csv",
             "daily-ports.csv", "IMF terms, https://www.imf.org/en/about/copyright-and-terms"),
        File("microsoft-ai-for-good", "colombo-flood-buildings-2025",
             f"{HDX}/04c95b2c-7472-4516-80f7-b6ed950a5255/resource/eccceb3c-e98d-40d7-9526-2574e564268b/download/planetscope_srilanka_11_30_buildings_clipped_predictions.gpkg",
             "buildings-2025-11-30.gpkg", "CC BY"),
        File("zenodo", "oil-palm-2019",
             zenodo(4473715, "High_resolution_global_industrial_and_smallholder_oil_palm_map_for_2019.zip"),
             "oil-palm-2019.zip", "CC BY 4.0"),
        # Outlines to about 10 m: the full detail is a 60 MB answer that the server breaks off.
        *_layer("agrarian-service-areas", "SL_ASC_BND", "areas", 6, 100,
                "outFields=FID,ASC_NAME,ASC_NO,ADM2_EN,ADM2_PCODE"
                "&maxAllowableOffset=0.0001&geometryPrecision=6"),
        *_layer("minor-tanks", "Minor_Tanks_of_Sri_Lanka", "tanks", 3, 2000, "outFields=*"),
    ]  # fmt: skip


def acceptable(name: str, content: bytes) -> bool:
    """Servers here answer 200 with a web page for a missing file, so look at the content."""
    head = content[:400].lstrip()
    if name.endswith(".pdf"):
        return head.startswith(b"%PDF")
    if name.endswith(".html"):
        return b"Agricultur" in content
    if name.endswith((".json", ".geojson")):
        return head[:1] in (b"{", b"[") and b'"error"' not in head
    if name.endswith((".csv", ".tsv")):
        return not head.startswith(b"<")
    return len(content) > 1000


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

    def fetch(f: File) -> SnapshotRef:
        content = get(f.url, timeout=300)
        if not acceptable(f.name, content):
            raise ValueError(f"not the expected file: {content[:60]!r}")
        return snapshot_bytes(
            storage, source=f.source, dataset=f.dataset, filename=f.name, content=content,
            url=f.url, licence_note=f"Stated licence: {f.licence}",
        )  # fmt: skip

    refs, failed = [], []
    with ThreadPoolExecutor(workers) as pool:
        jobs = {pool.submit(fetch, f): f for f in wanted if (f.dataset, f.name) not in held}
        for job, f in jobs.items():
            try:
                refs.append(job.result())
            except Exception as error:  # keep the rest, report every failure
                failed.append(f"{f.dataset}/{f.name}: {error!r}")
    return refs, failed
