"""Files of the research layers (Zenodo, Mendeley, Figshare, 4TU, e-cienciaDatos, USGS, Copernicus).

Large global archives are not downloaded whole: ``zip_member`` reads one file out of a remote zip
with HTTP range requests, and the snapshot is that file's exact bytes. Its URL is recorded as
``<archive url>#<member>``.
"""

from __future__ import annotations

import io
import json
import ssl
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import certifi

from slf.snapshot import USER_AGENT, SnapshotRef, snapshot_bytes
from slf.storage import Storage

EMSR_API = (
    "https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api/"
    "public-activations/?code=EMSR851"
)
GHW_PARTS = ("shp", "dbf", "shx", "prj", "cpg")
# 5-degree tiles named by their west and north edges; these two cover Sri Lanka.
TILES = ("E75N10", "E80N10")


@dataclass(frozen=True)
class File:
    source: str
    dataset: str
    url: str
    name: str
    licence: str = "CC BY 4.0"
    member: str | None = None

    @property
    def ref_url(self) -> str:
        return f"{self.url}#{self.member}" if self.member else self.url


def zenodo(record: int, name: str) -> str:
    return f"https://zenodo.org/api/records/{record}/files/{name}/content"


def _zenodo(dataset: str, record: int, *names: str) -> list[File]:
    return [File("zenodo", dataset, zenodo(record, n), n) for n in names]


def _members(dataset: str, record: int, archive: str, *members: str) -> list[File]:
    url = zenodo(record, archive)
    return [File("zenodo", dataset, url, m.rsplit("/", 1)[-1], member=m) for m in members]


def _mendeley(dataset: str, record: str, files: dict[str, str]) -> list[File]:
    base = f"https://data.mendeley.com/public-files/datasets/{record}/files"
    return [File("mendeley", dataset, f"{base}/{i}/file_downloaded", n) for n, i in files.items()]


def files() -> list[File]:
    out = _zenodo("coconut-palm-2020", 8128183, "GlobalCoconutLayer_2020_v1-2.zip")
    out += _zenodo("global-dam-tracker", 7616852, "GDAT_data_v1.zip")
    out += _zenodo(
        "human-water-bodies", 14990098, *(f"GHW_2025_03_01.{x}" for x in reversed(GHW_PARTS))
    )
    for y in range(2000, 2023):
        out += _members(
            "wetlands-gwl-fcs30", 10068479, f"GWL_FCS30_{y}.zip",
            *(f"{y}/GWL_FCS30D_{y}Maps_{t}.tif" for t in TILES),
        )  # fmt: skip
    out += _members(
        "tidal-flats-gtf30", 8278382, "GTF30D_20002022_AnnualMaps_E0-E175.zip",
        *(f"GTF30_20002022_AnnualRFmaps_V1_{t}.tif" for t in TILES),
    )  # fmt: skip
    months = "January February March April May June July August September October November December"
    out += _members(
        "rainfall-erosivity-gloreda", 8036998, "GloREDa.zip",
        "_Readme.txt", "Explanation of fields.xlsx", "GloREDa.xlsx",
        *(f"Rfactor_{m}.tif" for m in months.split()),
    )  # fmt: skip
    out += [
        File(
            "zenodo", "rice-yield-1km", zenodo(17076061, "1km_rice_yield_MG_LK_PH.zip"),
            f"yield_rice_2012_2023_{s}.nc4",
            member=f"1km_rice_yield_MG_LK_PH/LK/{s}/yield_rice_2012_2023.nc4",
        )
        for s in ("gcomc", "modis", "viirs")
    ]  # fmt: skip
    out += _zenodo("pm25-western-province", 21836775, "Upload_Outputs.zip")
    out += _zenodo(
        "gdp-per-capita-downscaled", 18429133, "tabulated_adm1_gdp_perCapita.csv",
        "tabulated_adm2_gdp_perCapita.csv", "adm1_metaData.csv",
        "polyg_adm2_gdp_perCapita_1990_2024.gpkg",
    )  # fmt: skip
    out += _zenodo(
        "net-migration-2000-2019",
        7997134,
        "polyg_adm1_dataNetMgr.gpkg",
        "polyg_adm2_dataNetMgr.gpkg",
    )
    out += _zenodo("gsm-gdp", 25039427, "GSM_GDP_2001_2025.xlsx", "Model.py")
    out += _mendeley(
        "soil-depth", "z4p8d2j2rt",
        {
            "OK.grd": "b25891ee-67b2-4561-b4ca-cd1b36bcb713",
            "OK.gri": "de230f0a-b7aa-4101-85af-6b75c13b52f1",
            "OK_var.grd": "14b443ac-e4a0-4bd8-9377-64711094efb5",
            "OK_var.gri": "f9de62c8-cde2-4076-a049-d9f288cbd453",
            "RFR.grd": "a98e7be4-e5fb-42e1-9dfe-fb4445e3a25e",
            "RFR.gri": "ebfffd54-572f-4b1a-b4c3-92a2c581ed07",
        },
    )  # fmt: skip
    out += _mendeley(
        "moh-areas-puttalam", "frj7sv7f85",
        {
            "shapefile.zip": "3a36bfba-25bd-4c22-a0de-51c92b792151",
        },
    )  # fmt: skip
    for dataset, ids in {
        "groundwater-ckdu": {f"table-{i + 1}-sup.docx": 9409486 + 3 * i for i in range(4)},
        "groundwater-jaffna": {"gieh_a_1766457_sm5047.docx": 22800872},
        "reservoir-sediment-metals": {"ulrm_a_2509224_sm8768.xls": 56386605},
    }.items():
        out += [
            File("figshare", dataset, f"https://ndownloader.figshare.com/files/{i}", n)
            for n, i in ids.items()
        ]
    madrono = "https://edatos.consorciomadrono.es/api/access/datafile"
    for dataset, parts in {
        "ceylon-trade-1825-1938": {
            1624: "ceylon_1825_1938_FTWTHD_201710_v01.pdf",
            1625: "ceylon_1825_1938_FTWTHD_201710_v01.xlsx",
        },
        "ceylon-population-1800-1938": {
            11664: "ceylon_1800-1938_FTWPHD_2023_v01_readme.pdf",
            11665: "ceylon_1800-1938_FTWPHD_2023_v01.xlsx",
        },
    }.items():
        out += [File("e-cienciadatos", dataset, f"{madrono}/{i}", n) for i, n in parts.items()]
    tu = "https://data.4tu.nl/file/ed60bd81-cf48-4bbc-9934-ed730c5dbd5e"
    out += [
        File("4tu", "rainfall-phone-links", f"{tu}/{i}", n)
        for n, i in {
            "README.txt": "6cc4934a-c4f7-4d31-b588-f07e8eaeab9b",
            "mask_2019.csv": "580b91f9-0f1d-44f6-b092-bb846d688f48",
            "mask_2020.csv": "0a0461ac-e7ab-4b2d-a85e-c6b3e99a58c0",
            "Tiff_files_from_linkmaps.zip": "3d4fd371-1667-4359-ae56-caee606632e2",
        }.items()
    ]
    usgs = "https://www.sciencebase.gov/catalog/file/get/65caa1aed34ef4b119cb3427?f=__disk__"
    out += [
        File("usgs", "mineral-industries-indopacific", usgs + p, n, "US public domain / CC0")
        for n, p in {
            "INDOPAC_GIS_metadata.xml": "f9%2Fa9%2F33%2Ff9a933377a7dc7883828a697fc4f6af6093f96e9",
            "INDOPAC_GIS.gdb.zip": "7e%2F39%2Fc4%2F7e39c456982e2fd5f0d58e3b806e2fcde3b0cc1b",
        }.items()
    ]
    return out


# Verifying context with certifi's roots: one host's root is missing from Python's default bundle.
TLS = ssl.create_default_context(cafile=certifi.where())


def get(url: str, headers: dict[str, str] | None = None, timeout: float = 120) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urllib.request.urlopen(request, timeout=timeout, context=TLS) as response:
        return response.read()


class RemoteFile(io.RawIOBase):
    """A read-only, seekable view of a URL, fetched by HTTP ranges."""

    def __init__(self, url: str) -> None:
        self.url, self.pos = url, 0
        request = urllib.request.Request(
            url, headers={"User-Agent": USER_AGENT, "Range": "bytes=0-0"}
        )
        with urllib.request.urlopen(request, timeout=60, context=TLS) as response:
            if response.status != 206:
                raise ValueError(f"{url}: the server ignores range requests")
            self.size = int(response.headers["Content-Range"].rsplit("/", 1)[1])

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = 0) -> int:
        self.pos = offset + (0, self.pos, self.size)[whence]
        return self.pos

    def readinto(self, buffer) -> int:  # type: ignore[no-untyped-def]
        end = min(self.size, self.pos + len(buffer))
        if self.pos >= end:
            return 0
        data = get(self.url, {"Range": f"bytes={self.pos}-{end - 1}"})
        buffer[: len(data)] = data
        self.pos += len(data)
        return len(data)


def zip_member(url: str, member: str) -> bytes:
    """One file out of a remote zip; zipfile checks its CRC while reading."""
    with (
        io.BufferedReader(RemoteFile(url), buffer_size=8 << 20) as remote,
        zipfile.ZipFile(remote) as archive,
    ):
        return archive.read(member)


def copernicus_products() -> tuple[bytes, list[File]]:
    """The activation record and every published product of EMSR851 (Cyclone Ditwah)."""
    record = get(EMSR_API)
    out = []
    for aoi in json.loads(record)["results"][0]["aois"]:
        for product in aoi["products"]:
            url = product.get("downloadPath")
            if url:
                name = url.rsplit("/", 1)[-1]
                out.append(File("copernicus-ems", "emsr851-ditwah", url, name, "Copernicus EMS"))
    return record, out


def snapshot(storage: Storage, only: str | None = None, workers: int = 2) -> list[SnapshotRef]:
    """Snapshot every file not yet held (matched by URL). Nothing is overwritten."""
    record, products = b"", []
    if only in (None, "emsr851-ditwah"):
        record, products = copernicus_products()
    wanted = [f for f in files() + products if only in (None, f.dataset)]
    held = set()
    for source, dataset in {(f.source, f.dataset) for f in wanted}:
        for key in storage.list(f"raw/{source}/{dataset}"):
            if key.endswith(".meta.json"):
                held.add(json.loads(storage.get(key)).get("url"))

    def fetch(f: File) -> SnapshotRef:
        content = zip_member(f.url, f.member) if f.member else get(f.url)
        return snapshot_bytes(
            storage,
            source=f.source,
            dataset=f.dataset,
            filename=f.name,
            content=content,
            url=f.ref_url,
            licence_note=f"Stated licence: {f.licence}",
        )

    refs = []
    if record:
        refs.append(
            snapshot_bytes(
                storage, source="copernicus-ems", dataset="emsr851-ditwah",
                filename="activation.json", content=record, url=EMSR_API,
                licence_note="Stated licence: Copernicus EMS",
            )
        )  # fmt: skip
    with ThreadPoolExecutor(workers) as pool:
        futures = {pool.submit(fetch, f): f for f in wanted if f.ref_url not in held}
        failed = []
        for future, f in futures.items():
            try:
                refs.append(future.result())
            except Exception as error:  # report every failure at the end, keep the rest
                failed.append(f"{f.dataset}/{f.name}: {error!r}")
    if failed:
        raise RuntimeError(f"{len(failed)} files failed: " + "; ".join(failed))
    return refs
