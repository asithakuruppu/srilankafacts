"""Files of the December 2026 source scan (official pages, HDX, NOAA, GBIF, WRI, WorldPop)."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

from slf.research_layers_sources import File, get
from slf.snapshot import SnapshotRef, snapshot_bytes
from slf.storage import Storage

GAUGES = "irrigation-river-gauges"
GAUGE_LAYER = (
    "https://services3.arcgis.com/J7ZFXmR8rSmQ3FGf/arcgis/rest/services/"
    "gauges_2_view/FeatureServer/0"
)
STATION_LAYER = GAUGE_LAYER.replace("gauges_2_view", "hydrostations")
# The layer also names the staff account behind each reading. We do not ask for it.
GAUGE_FIELDS = (
    "objectid,globalid,basin,gauge,water_level,rain_fall,CreationDate,EditDate,"
    "alertpull,minorpull,majorpull"
)
PAGE = 1000
RIVER_COMMIT = "de3f0e045841dd696a9015bedb59524e01b603c2"
POLICE = "https://police.lk/wp-content/uploads/2026/03"
SLTDA = "https://www.sltda.gov.lk/storage/common_media"
HDX = "https://data.humdata.org/dataset"
ABSTRACT = "https://www.statistics.gov.lk/abstract2024"
ABSTRACT_TABLES = (
    "5.17", "5.34", "6.7", "7.20", "8.5", "14.2", "14.4", "14.5", "14.6", "14.7", "14.11",
    "15.1", "15.3", "15.4", "16.5",
)  # fmt: skip
GHCN = ("CE000043497", "CE000434730", "CEM00043418", "CEM00043424", "CEM00043441", "CEM00043466")
PM25_YEARS = range(1998, 2025)
WORLDPOP_YEARS = range(2015, 2027)
GBIF = "https://api.gbif.org/v1/occurrence/search"
GBIF_LICENCES = ("CC0_1_0", "CC_BY_4_0")  # non-commercial records are left out
NOT_STATED = "none found"


def files() -> list[File]:
    out = [
        File("sri-lanka-police", "police-grave-crimes",
             f"{POLICE}/Distribution-of-Grave-Crimes-FROM-01.01.{y}-TO-31.12.{y}.pdf",
             f"grave-crimes-{y}.pdf", NOT_STATED)
        for y in (2022, 2023)
    ]  # fmt: skip
    out += [
        File("dcs", "dcs-statistical-abstract-2024",
             f"{ABSTRACT}/CHAP{t.split('.')[0]}/{t}.pdf", f"{t}.pdf", NOT_STATED)
        for t in ABSTRACT_TABLES
    ]  # fmt: skip
    out += [
        File("sltda", "sltda-tourist-rooms", f"{SLTDA}/{n}", n, NOT_STATED)
        for n in (
            "Annual_Statistical_Report_2024.pdf",
            "Year_in_Review_2025_Final_updated_Report_2026_04_02.pdf",
        )
    ]
    out += [
        File("ntc", "ntc-transport-statistics",
             "https://ntc.gov.lk/corporate/pdf/2025/stat/Stat2025-EN.pdf",
             "Stat2025-EN.pdf", NOT_STATED),
        File("fao", "fao-eve-flood-exposure",
             f"{HDX}/0421caec-0237-4a2d-aa23-1f437a37ea97/resource/"
             "2559c550-74ee-466c-bbd0-096d5e2b85d8/download/"
             "global_fao_eve_flood_exposure_adm2.csv",
             "global_fao_eve_flood_exposure_adm2.csv", "CC BY"),
    ]  # fmt: skip
    atlas = f"{HDX}/b5856930-d50a-408e-a9b4-8cb4238bcbf3/resource"
    out += [
        File("hydrosheds", "hydroatlas-lka", f"{atlas}/{i}/download/{n}", n, "CC BY")
        for n, i in {
            "lka_basinatlas.gpkg": "b8a12689-c0ed-4d4f-91ad-6d000beaf1c9",
            "lka_lakeatlas.gpkg": "4d1334d1-213c-4e5c-9d0f-d00929103fdf",
            "lka_riveratlas.gpkg": "2c6dfc2a-e4d3-4de1-a194-fedc5e3fcc5a",
            "hydroatlas_techdoc_v10_1.pdf": "44ca3cc8-0b2b-4038-bcc9-85b97d135a99",
        }.items()
    ]
    out += [
        File("worldbank", "worldbank-real-time-prices",
             f"{HDX}/faa148e7-c81d-4bce-a68a-723731208311/resource/"
             "ec5d2a34-3c19-4380-8a76-4d203f4fd0db/download/"
             "real-time-food-prices-for-sri-lanka.csv",
             "real-time-food-prices-for-sri-lanka.csv", "CC BY"),
        File("heigit", "heigit-road-surface",
             "https://downloads.ohsome.org/hdx/mapillary_road_surface/"
             "heigit_lka_roadsurface_lines.gpkg",
             "heigit_lka_roadsurface_lines.gpkg", "ODbL"),
        File("wri", "wri-power-plants",
             "https://raw.githubusercontent.com/wri/global-power-plant-database/master/"
             "output_database/global_power_plant_database.csv",
             "global_power_plant_database.csv", "CC BY 4.0"),
        File("noaa-ncei", "ghcn-daily-stations",
             "https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-stations.txt",
             "ghcnd-stations.txt", "No licence stated; citation asked"),
    ]  # fmt: skip
    out += [
        File("noaa-ncei", "ghcn-daily-stations",
             f"https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_station/{s}.csv.gz",
             f"{s}.csv.gz", "No licence stated; citation asked")
        for s in GHCN
    ]  # fmt: skip
    out += [
        File("worldpop", "worldpop-age-sex",
             "https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/"
             f"{y}/LKA/v1/1km_ua/lka_agesex_structures_{y}_CN_1km_R2025A_UA_v1.zip",
             f"lka_agesex_structures_{y}_CN_1km_R2025A_UA_v1.zip", "CC BY 4.0")
        for y in WORLDPOP_YEARS
    ]  # fmt: skip
    out += [
        File("satpm", "satpm-pm25-annual",
             "https://satpmdata.s3.amazonaws.com/V6GL03/CNNPM25/Annual/AS/"
             f"V6GL03.CNNPM25.AS.{y}01-{y}12.nc",
             f"V6GL03.CNNPM25.AS.{y}01-{y}12.nc", "CC BY 4.0")
        for y in PM25_YEARS
    ]  # fmt: skip
    out.append(
        File("irrigation-department", "irrigation-hydrological-annual",
             "https://irrigation.gov.lk/web/images/Publications/Hydrologyical_Annual_2021-22.pdf",
             "Hydrologyical_Annual_2021-22.pdf", NOT_STATED)
    )  # fmt: skip
    out.append(
        File("nuuuwan", "nuuuwan-river-levels",
             f"https://raw.githubusercontent.com/nuuuwan/lk_irrigation/{RIVER_COMMIT}/data/all.json",
             "all.json", "MIT for the compilation; none found for the department's readings")
    )  # fmt: skip
    return out


def layer_rows(layer: str, fields: str) -> dict[str, Any]:
    """Every row of an ArcGIS layer in object-id order, checked against the layer's own count."""
    rows: list[dict[str, Any]] = []
    last = -1
    while True:
        query = {
            "where": f"objectid>{last}", "outFields": fields, "orderByFields": "objectid",
            "resultRecordCount": PAGE, "outSR": 4326, "f": "json",
        }  # fmt: skip
        page = json.loads(get(f"{layer}/query?{urlencode(query)}"))
        if "error" in page:
            raise RuntimeError(f"{layer}: {page['error']}")
        if not page["features"]:
            break
        rows += page["features"]
        last = max(f["attributes"]["objectid"] for f in page["features"])
    return {"layer": layer, "count": len(rows), "features": rows}


def snapshot_gauges(storage: Storage, now: datetime | None = None) -> list[SnapshotRef]:
    """Capture the river gauge readings on show now. The layer keeps about a week of them.

    Run it at least weekly. Each run is a new immutable snapshot; the build merges them.
    """
    moment = now or datetime.now(UTC)
    refs = []
    for name, layer, fields in (
        ("readings.json", GAUGE_LAYER, GAUGE_FIELDS),
        ("stations.json", STATION_LAYER, "*"),
    ):
        found = layer_rows(layer, fields)
        if not found["features"]:
            raise RuntimeError(f"{layer}: no rows returned")
        refs.append(
            snapshot_bytes(
                storage, source="irrigation-department", dataset=GAUGES, filename=name,
                content=json.dumps(found, separators=(",", ":"), sort_keys=True).encode(),
                url=f"{layer}/query?where=1=1&outFields={fields}",
                licence_note=f"Stated licence: {NOT_STATED}", now=moment,
            )
        )  # fmt: skip
    return refs


def snapshot_gbif(storage: Storage, codes: list[str]) -> list[SnapshotRef]:
    """Counts of openly licensed, located records by district and class, from the public search API.

    Only counts are fetched. Records can name the observer, and no list of them is needed here.
    """
    answers: dict[str, Any] = {}
    for code in ["", *codes]:
        for licence in GBIF_LICENCES:
            query = {
                "country": "LK", "hasCoordinate": "true", "hasGeospatialIssue": "false",
                "license": licence, "limit": 0, "facet": "classKey", "facetLimit": 1000,
                **({"gadmGid": code} if code else {}),
            }  # fmt: skip
            answers[f"{code or 'LK'}|{licence}"] = json.loads(get(f"{GBIF}?{urlencode(query)}"))
    names = {
        c["name"]: json.loads(get(f"https://api.gbif.org/v1/species/{c['name']}"))
        for c in answers["LK|CC_BY_4_0"]["facets"][0]["counts"][:12]
    }
    content = json.dumps({"counts": answers, "classes": names}, sort_keys=True).encode()
    return [
        snapshot_bytes(
            storage, source="gbif", dataset="gbif-occurrence-counts",
            filename="counts-by-district.json", content=content,
            url=f"{GBIF}?country=LK&hasCoordinate=true&hasGeospatialIssue=false&facet=classKey",
            licence_note="Records under CC0 1.0 or CC BY 4.0 only",
        )
    ]  # fmt: skip


def snapshot(
    storage: Storage, only: str | None = None, gadm: list[str] | None = None, workers: int = 4
) -> list[SnapshotRef]:
    """Snapshot every file not yet held (matched by URL). Nothing is overwritten."""
    wanted = [f for f in files() if only in (None, f.dataset)]
    held = set()
    for source, dataset in {(f.source, f.dataset) for f in wanted}:
        for key in storage.list(f"raw/{source}/{dataset}"):
            if key.endswith(".meta.json"):
                held.add(json.loads(storage.get(key)).get("url"))

    def fetch(f: File) -> SnapshotRef:
        return snapshot_bytes(
            storage, source=f.source, dataset=f.dataset, filename=f.name, content=get(f.url),
            url=f.url, licence_note=f"Stated licence: {f.licence}",
        )  # fmt: skip

    refs, failed = [], []
    if only in (None, "gbif-occurrence-counts") and gadm:
        refs += snapshot_gbif(storage, gadm)
    with ThreadPoolExecutor(workers) as pool:
        futures = {pool.submit(fetch, f): f for f in wanted if f.url not in held}
        for future, f in futures.items():
            try:
                refs.append(future.result())
            except Exception as error:  # report every failure at the end, keep the rest
                failed.append(f"{f.dataset}/{f.name}: {error!r}")
    if failed:
        raise RuntimeError(f"{len(failed)} files failed: " + "; ".join(failed))
    return refs
