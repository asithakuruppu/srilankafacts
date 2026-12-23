"""Change over time in the official yearly series: like with like, with doubtful steps flagged.

A change is only worked out between places that have a value at both ends. DS divisions that were
split are added back together first. See docs/methods/official-series.md.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

JUMP = 5.0  # a step this many times up or down between two editions is flagged, not explained
JUMP_FLOOR = 50.0


@dataclass(frozen=True)
class Comparison:
    dataset: str
    indicator: str
    start: str
    end: str
    level: str  # "district", "ds" or "own" (the source's own areas)
    part: str = ""  # breakdown value
    caution: str = ""


A, L, H = "dcs-statistical-abstract-series", "daph-livestock-bulletins", "dcs-district-handbooks"
COMPARISONS = (
    Comparison(A, "government_school_pupils", "2016", "2024", "district"),
    Comparison(A, "government_schools", "2016", "2024", "district"),
    Comparison(A, "marine_fish_catch", "2014", "2024", "own"),
    Comparison(L, "livestock_animals", "2013", "2024", "district", "goats"),
    Comparison(L, "livestock_animals", "2013", "2024", "district", "cattle"),
    Comparison(L, "livestock_animals", "2013", "2024", "district", "buffalo"),
    Comparison(L, "livestock_animals", "2013", "2023", "district", "pigs"),
    Comparison(L, "livestock_animals", "2023", "2024", "district", "pigs", "One year only: the count fell sharply. The bulletin's reason was not checked."),
    Comparison(L, "milk_production", "2013", "2024", "district", "cow"),
    Comparison(L, "milk_production", "2013", "2024", "district", "buffalo"),
    Comparison("slbfe-foreign-employment", "foreign_employment_departures", "2017", "2025", "district", "", "Registrations collapsed in 2020 and 2021."),
    Comparison("ugc-university-admissions", "university_admissions", "2013", "2023", "district", "", "Academic years. Special intake is left out."),
    Comparison("global-seagrass-10m", "seagrass_area", "2020", "2024", "district", "", "Mapping error is not known, so this may not be a real loss."),
    Comparison(H, "government_pensioners", "2017", "2024", "ds"),
    Comparison(H, "government_school_pupils", "2017", "2024", "ds"),
    Comparison(H, "vehicle_revenue_licences", "2019", "2024", "ds", "motor_cycle", "Licences renewed at the division's office, not vehicles kept there."),
    Comparison(H, "vehicle_revenue_licences", "2019", "2024", "ds", "car", "Licences renewed at the division's office, not vehicles kept there."),
    Comparison(H, "livestock_animals", "2017", "2024", "ds", "goats"),
)  # fmt: skip


def load(build_dir: Path) -> pd.DataFrame:
    keep = ["dataset_id", "indicator_id", "geography_id", "period", "breakdown", "value", "source_locator"]  # fmt: skip
    files = sorted(build_dir.glob("*/observations.parquet"))
    data = pd.concat([pd.read_parquet(f, columns=keep) for f in files])
    data["part"] = [
        "/".join(map(str, json.loads(b).values())) if isinstance(b, str) else ""
        for b in data["breakdown"]
    ]
    return data.drop(columns="breakdown")


def undivided(catalog_root: Path) -> dict[str, tuple[str, set[str]]]:
    """New DS division to (id of the 2012 division, all its parts)."""
    parts: dict[str, set[str]] = {}
    with (catalog_root / "geographies/relations/succession_ds_2012-2024.csv").open() as f:
        for r in csv.DictReader(f):
            if r["relation"] == "succeeded_by":
                parts.setdefault(r["geography_id"], set()).add(r["related_id"])
    return {new: (old, news) for old, news in parts.items() if len(news) > 1 for new in news}


def join_split(values: pd.Series, split: dict[str, tuple[str, set[str]]]) -> pd.Series:
    """Adds the parts of a split division. An incomplete set of parts is left out."""
    out: dict[str, float] = {}
    for place, value in values.items():
        old, parts = split.get(str(place), (str(place), {str(place)}))
        if parts <= set(values.index):
            out[old] = out.get(old, 0.0) + float(value)
    return pd.Series(out, dtype=float)


def jumps(data: Any) -> pd.DataFrame:
    """Steps between two years of one place that are too large to take at face value."""
    keys = ["dataset_id", "indicator_id", "part", "geography_id"]
    rows = data.dropna(subset=["value"]).sort_values([*keys, "period"])
    before = rows.groupby(keys)[["value", "period", "source_locator"]].shift()
    rows = rows.assign(from_value=before["value"], from_period=before["period"], from_locator=before["source_locator"])  # fmt: skip
    both = (rows["value"] >= JUMP_FLOOR) & (rows["from_value"] >= JUMP_FLOOR)
    ratio = rows["value"] / rows["from_value"]
    rows = rows.assign(ratio=ratio.round(3))[both & ((ratio >= JUMP) | (ratio <= 1 / JUMP))]
    return rows[[*keys, "from_period", "from_value", "period", "value", "ratio", "from_locator", "source_locator"]]  # fmt: skip


def compare(data: Any, c: Comparison, split: dict[str, tuple[str, set[str]]], doubtful: set[tuple[str, str, str, str]]) -> pd.DataFrame:  # fmt: skip
    rows = data[(data.dataset_id == c.dataset) & (data.indicator_id == c.indicator) & (data.part == c.part)]  # fmt: skip
    ids = rows["geography_id"]
    if c.level == "district":
        rows = rows[ids.str.fullmatch(r"LK\d\d")]
    elif c.level == "ds":
        rows = rows[ids.str.fullmatch(r"LK\d{4}") | ids.str.startswith("LK-ADM3")]
    ends = []
    for period in (c.start, c.end):
        values = rows[rows.period == period].dropna(subset=["value"]).set_index("geography_id")["value"]  # fmt: skip
        ends.append(join_split(values, split) if c.level == "ds" else values)
    both = pd.concat(ends, axis=1, keys=["start_value", "end_value"]).dropna()
    parts = {old: news for old, news in split.values()}
    flag = [any((c.dataset, c.indicator, c.part, p) in doubtful for p in {str(g), *parts.get(str(g), set())}) for g in both.index]  # fmt: skip
    return (
        both.assign(
            change=both.end_value - both.start_value,
            percent=(
                100 * (both.end_value / both.start_value.where(both.start_value > 0) - 1)
            ).round(1),
            doubtful_step=flag,
            dataset_id=c.dataset,
            indicator_id=c.indicator,
            part=c.part,
            start=c.start,
            end=c.end,
            level=c.level,
        )
        .rename_axis("geography_id")
        .reset_index()
    )


def changes(build_dir: Path, catalog_root: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(one row per place and comparison, one row per comparison, doubtful steps)."""
    data = load(build_dir)
    split = undivided(catalog_root)
    odd = jumps(data)
    doubtful = set(zip(odd.dataset_id, odd.indicator_id, odd.part, odd.geography_id, strict=True))
    tables = [compare(data, c, split, doubtful) for c in COMPARISONS]
    summary = []
    for c, t in zip(COMPARISONS, tables, strict=True):
        clean = t[~t.doubtful_step]
        a, b = clean.start_value.sum(), clean.end_value.sum()
        summary.append({
            "indicator_id": c.indicator, "part": c.part, "dataset_id": c.dataset, "level": c.level,
            "start": c.start, "end": c.end, "places": len(clean), "left_out_doubtful": len(t) - len(clean),
            "start_total": a, "end_total": b, "percent": round(100 * (b / a - 1), 1) if a else None,
            "places_up": int((clean.change > 0).sum()), "places_down": int((clean.change < 0).sum()),
            "caution": c.caution,
        })  # fmt: skip
    return pd.concat(tables), pd.DataFrame(summary), odd


def pupils_check(data: Any, split: dict[str, tuple[str, set[str]]]) -> pd.DataFrame:
    """Handbook pupils added up by district, against the Statistical Abstract (another office)."""
    pupils = data[(data.indicator_id == "government_school_pupils") & data.value.notna()]
    abstract = pupils[pupils.dataset_id == A].set_index(["geography_id", "period"])["value"]
    ds = pupils[(pupils.dataset_id == H) & ~pupils.geography_id.str.fullmatch(r"LK\d\d")]
    listed = data[(data.indicator_id == "government_school_pupils") & (data.dataset_id == H)]
    listed = listed[~listed.geography_id.str.fullmatch(r"LK\d\d")]
    home = {old: next(iter(parts))[:4] for old, parts in split.values()}
    home["LK-ADM3-P0001"] = "LK52"

    def district(ids: Any) -> Any:
        return ids.map(lambda g: home.get(g, g[:4]))

    found = ds.groupby([district(ds.geography_id), "period"])["value"].agg(["sum", "count"])
    wanted = listed.groupby([district(listed.geography_id), "period"]).size()
    found = found[found["count"] == wanted]  # only where no division is withheld
    found["abstract"] = abstract.reindex(found.index)
    found["ratio"] = (found["sum"] / found["abstract"]).round(4)
    return found.dropna().rename_axis(["district_id", "period"]).reset_index()


def write(build_dir: Path, catalog_root: Path) -> pd.DataFrame:
    places, summary, odd = changes(build_dir, catalog_root)
    out = build_dir / "changes"
    out.mkdir(exist_ok=True)
    places.to_csv(out / "changes_by_place.csv", index=False)
    check = pupils_check(load(build_dir), undivided(catalog_root))
    check.to_csv(out / "pupils_crosscheck.csv", index=False)
    summary.to_csv(out / "changes_summary.csv", index=False)
    odd.to_csv(out / "doubtful_steps.csv", index=False)
    return summary
