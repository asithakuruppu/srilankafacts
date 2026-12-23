"""Files of the official yearly series: DCS district handbooks and other reports, all editions."""

from __future__ import annotations

import csv
import json
import time
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from slf.research_layers_sources import File, get
from slf.snapshot import SnapshotRef, snapshot_bytes
from slf.storage import Storage

HANDBOOKS = "dcs-district-handbooks"
HANDBOOK_ROOT = "https://www.statistics.gov.lk/statistical%20Hbook"
FOLDERS = ("file-lists", "dcs-district-handbooks.csv")
NOT_STATED = "none found"
EDITIONS = range(2018, 2026)  # one template; figures are for the year before the edition
WINDOW_EDITIONS = (2018, 2020, 2025)  # five-year tables; together they cover 2013 to 2024
# Table 7.2 (assistance by illness) and 8.16 (maternal deaths) hold cells of one person. They are
# left out on purpose.
YEARLY = {
    "births": "2.14", "livestock": "4.9", "milk": "4.11", "business": "5.1", "schools": "6.2",
    "teachers": "6.8", "samurdhi": "7.6", "aswesuma": "7.8", "vehicles": "9.2",
    "pensioners": "12.7",
}  # fmt: skip
WINDOWS = {"crimes": "12.1", "accidents": "12.2"}


def table_number(topic: str, edition: int) -> str | None:
    """Where the edition prints the topic, or None if it does not have it."""
    if topic in WINDOWS:
        return WINDOWS[topic] if edition in WINDOW_EDITIONS else None
    if topic == "aswesuma" and edition < 2024:  # the scheme began in 2023
        return None
    if topic == "pensioners" and edition < 2020:
        return "12.8"
    return YEARLY[topic]


@dataclass(frozen=True)
class HandbookTable:
    edition: int
    district: str
    topic: str
    number: str
    folder: str

    @property
    def name(self) -> str:
        return f"{self.edition}-{self.district}-{self.topic}.pdf"

    @property
    def urls(self) -> list[str]:
        """File names differ between districts and editions, so try each style in turn."""
        place = self.folder.rsplit("/", 1)[1]
        styles = [f"{self.number}.pdf", f"Table {self.number}.pdf", f"Table{self.number}.pdf",
                  f"table {self.number}.pdf", f"{place}_Table{self.number}.pdf"]  # fmt: skip
        if self.edition == 2018:
            styles[:2] = styles[1::-1]
        return [f"{HANDBOOK_ROOT}/{quote(self.folder)}/{quote(s)}" for s in styles]


def handbook_tables(catalog: Path) -> list[HandbookTable]:
    with catalog.joinpath(*FOLDERS).open(encoding="utf-8") as f:
        folders = [(int(r["edition"]), r["geography_id"], r["folder"]) for r in csv.DictReader(f)]
    out = []
    for edition, district, folder in folders:
        if edition in EDITIONS:
            for topic in (*YEARLY, *WINDOWS):
                number = table_number(topic, edition)
                if number:
                    out.append(HandbookTable(edition, district, topic, number, folder))
    return out


def _livestock() -> list[File]:
    root = "https://daph.gov.lk/files/uploads/documents/downloads"
    names = {
        2013: "livestock_statistical_bulletin_2013.pdf", 2014: "livestock_stat_bulletin_2014.pdf",
        2015: "stat_bulletin_2015.PDF", 2016: "livestock_statistical_bulletin_2016.pdf",
        2017: "live_stat_bul_2017.pdf", 2019: "Statistical_Bulletin_2019_2020.10.06.pdf",
        2020: "StatBulletin2020Print.pdf", 2021: "Stat_Bulletin_2021.pdf",
        2022: "LivestockStatistical_Bulletin_2022_com.pdf",
        2023: "Statistical_Bulletin_2023_compressed_A.pdf",
        2024: "stat_bull_2024_compressed.pdf", 2025: "Stat Bulletin 2025.pdf",
    }  # fmt: skip
    return [File("daph", "daph-livestock-bulletins", f"{root}/{quote(n)}", f"livestock-{y}.pdf",
                 NOT_STATED) for y, n in names.items()]  # fmt: skip


def _migration() -> list[File]:
    root = "https://www.slbfe.lk/wp-content/uploads"
    names = {
        2018: "2023/09/Statistics-2018.pdf", 2020: "2023/09/Statistics-2020.pdf",
        2021: "2023/09/Statistics-2021.pdf", 2022: "2023/09/Statistics-2022.pdf",
        2023: "2024/10/sodapdf-converted-18_compressed.pdf",
        2024: "2026/11/WEB-SITE-UPLOAD-2024.pdf", 2025: "2026/11/ASR-2025-WEB-SITE-REVISED.pdf",
    }  # fmt: skip
    return [File("slbfe", "slbfe-foreign-employment", f"{root}/{n}", f"migration-{y}.pdf",
                 NOT_STATED) for y, n in names.items()]  # fmt: skip


def _universities() -> list[File]:
    root = "https://www.ugc.ac.lk/downloads/statistics"
    years = (2010, *range(2014, 2025))
    return [
        File("ugc", "ugc-university-admissions",
             f"{root}/stat_{y}/{'Chapter2' if y in (2010, 2018, 2019) else 'Chapter%202'}.pdf",
             f"admissions-{y}.pdf", NOT_STATED)
        for y in years
    ]  # fmt: skip


def _electricity() -> list[File]:
    root = "https://www.ceb.lk/front_img/img_reports"
    names = {
        2015: "1532063565Sales_Generation_Data_Book_2015",
        2016: "1532062746Sales_Generation_Data_Book_2016",
        2017: "1546506487Sales_and_Generation_Data_Book_2017",
        2018: "1581009281Sales_and_Generation_Data_Book_2018",
        2019: "1637771317Sales_and_Generation_Data_Book_2019",
        2020: "1642757328Sales_and_Generation_Data_Book_2020",
        2021: "1664784123Sales_and_Generation_Data_Book_2021",
        2022: "1696388777Sales_and_Generation_Data_Book_2022",
        2023: "1727249407Sales_and_Generation_Data_Book_2023",
        2024: "1763693515Sales_and_Generation_Data_Book_2024",
    }
    return [File("ceb", "ceb-electricity-sales", f"{root}/{n}.pdf", f"sales-{y}.pdf", NOT_STATED)
            for y, n in names.items()]  # fmt: skip


ABSTRACT_YEARS = (2022, 2023, 2025)  # the 2024 edition is its own dataset
_NAMES = {(2025, "14.2"): "14.1%2014.2"}
ABSTRACT_TABLES = ("5.17", "5.34", "6.7", "7.20", "8.5", "14.2", "14.11", "15.1", "16.5")


def _abstracts() -> list[File]:
    return [
        File("dcs", "dcs-statistical-abstract-series",
             f"https://www.statistics.gov.lk/abstract{y}/CHAP{t.split('.')[0]}/{_NAMES.get((y, t), t)}.pdf",
             f"{y}-{t}.pdf", NOT_STATED)
        for y in ABSTRACT_YEARS for t in ABSTRACT_TABLES
    ]  # fmt: skip


def _open_sources() -> list[File]:
    seagrass = "https://zenodo.org/api/records/18612240/files"
    psmsl = "https://psmsl.org/data/obtaining"
    return [
        File("fews-net", "fews-net-food-insecurity",
             "https://fdw.fews.net/api/ipcphase?country_code=LK&format=csv&preference=best",
             "ipcphase-lk.csv", "CC BY"),
        *(File("zenodo", "global-seagrass-10m", f"{seagrass}/{n}/content", n, "CC BY 4.0")
          for n in ("GlobalSeagrass2019_2020.zip", "GlobalSeagrass2023_2024.zip")),
        *(File("psmsl", "psmsl-colombo-sea-level", f"{psmsl}/{kind}.monthly.data/{i}.{kind}data",
               f"{i}.{kind}data", "No licence seen; citation asked")
          for i in (2194, 2494) for kind in ("rlr", "met")),
        File("nddcb", "nddcb-treatment-admissions",
             "https://www.nddcb.gov.lk/Docs/research/"
             "Annual_Statistical_Report_on_Treatment_Admissions_for_Drug_Use_Disorders.pdf",
             "treatment-admissions-2025.pdf", NOT_STATED),
    ]  # fmt: skip


def files() -> list[File]:
    return [*_abstracts(), *_livestock(), *_migration(), *_universities(), *_electricity(),
            *_open_sources()]  # fmt: skip


def fetch_pdf(urls: Iterable[str]) -> tuple[str, bytes] | None:
    """The first URL that answers with a PDF. DCS answers 200 with text for a missing file."""
    for url in urls:
        content = b""
        for attempt in range(3):
            try:
                content = get(url, timeout=60)
                break
            except OSError as error:
                if getattr(error, "code", None) == 404:
                    break
                if attempt == 2:
                    raise
                time.sleep(2 * (attempt + 1))
        if content.startswith(b"%PDF"):
            return url, content
    return None


def snapshot(
    storage: Storage, catalog: Path, only: str | None = None, workers: int = 5
) -> tuple[list[SnapshotRef], list[str]]:
    """Fetch what is not held yet. Returns the new snapshots and the files the source lacks."""
    wanted: list[File | HandbookTable] = [f for f in files() if only in (None, f.dataset)]
    if only in (None, HANDBOOKS):
        wanted += handbook_tables(catalog)
    known: dict[tuple[str, str], dict[str, SnapshotRef]] = {}
    names: set[tuple[str, str]] = set()

    def place(item: File | HandbookTable) -> tuple[str, str]:
        if isinstance(item, HandbookTable):
            return "dcs", HANDBOOKS
        return item.source, item.dataset

    for source, dataset in {place(w) for w in wanted}:
        found = known.setdefault((source, dataset), {})
        for key in storage.list(f"raw/{source}/{dataset}"):
            if key.endswith(".meta.json"):
                ref = SnapshotRef(**json.loads(storage.get(key)))
                found[ref.sha256] = ref
                names.add((dataset, ref.key.rsplit("/", 1)[1]))

    def fetch(item: File | HandbookTable) -> SnapshotRef | str:
        source, dataset = place(item)
        if isinstance(item, HandbookTable):
            got = fetch_pdf(item.urls)
            if got is None:
                return f"{item.name} (table {item.number})"
            url, content, licence = *got, NOT_STATED
        else:
            url, content, licence = item.url, get(item.url, timeout=300), item.licence
            if item.name.endswith(".pdf") and not content.startswith(b"%PDF"):
                return f"{dataset}/{item.name}"
        return snapshot_bytes(
            storage, source=source, dataset=dataset, filename=item.name, content=content, url=url,
            licence_note=f"Stated licence: {licence}", known=known[source, dataset],
        )  # fmt: skip

    refs, missing = [], []
    with ThreadPoolExecutor(workers) as pool:
        todo = [w for w in wanted if (place(w)[1], w.name) not in names]
        jobs = {pool.submit(fetch, w): w for w in todo}
        for job, item in jobs.items():
            try:
                result = job.result()
            except Exception as error:  # keep the rest, report every failure
                result = f"{item.name}: {error!r}"
            if isinstance(result, str):
                missing.append(result)
            else:
                refs.append(result)
    return refs, missing
