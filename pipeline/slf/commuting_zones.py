"""Commuting zones for Sri Lanka from Data for Good at Meta (March 2023, CC BY).

A commuting zone is an area whose residents mostly live and work inside it, estimated by Meta
from Facebook users with location services on. The file holds polygons, a population estimate
(``win_population``) and an area per zone. It holds **no flows** and no commuter counts.

What this module does, and what it does not:

* keeps the Sri Lanka rows of the raw snapshot, unchanged, plus two things we compute: the area in
  EPSG:5235 and the share of each zone that lies in each district (area overlay of two polygon
  sets, not a name join; Rule 5);
* records the source's own numbers beside ours, and every mismatch, in ``summary.json`` (Rule 6);
* labels the layer ``modelled_estimate`` with its information floor (Rule 7);
* never infers hierarchy or membership from a zone: the district shares are overlap areas, shown as
  context only (Rule 13).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, cast

import geopandas as gpd
import pandas as pd
import shapely
from shapely import wkt

DATASET_ID = "meta-commuting-zones"
SOURCE_ID = "meta-data-for-good"
FILENAME = "data-for-good-at-meta-commuting-zones-march-2023.csv"
COUNTRY = "Sri Lanka"
WORK_CRS = "EPSG:5235"
FLOOR = (
    "Commuting zones from Facebook users with location services, March 2023; modelled by Meta, "
    "boundaries not checked against any official unit"
)
#: Shares of a zone below this are left out of the per-district list (still counted in totals).
MIN_SHARE = 0.01
#: Web geometry is simplified to about 50 m and rounded to 5 decimals (about 1 m).
WEB_TOLERANCE_DEG = 0.0005


def _latest(raw: Path) -> tuple[Path, dict[str, Any]]:
    files = sorted((raw / SOURCE_ID / DATASET_ID).glob(f"*/{FILENAME}"))
    if not files:
        raise FileNotFoundError(f"{SOURCE_ID}/{DATASET_ID}/*/{FILENAME}")
    path = files[-1]
    return path, json.loads(path.with_name(path.name + ".meta.json").read_text())


def read_zones(path: Path) -> tuple[gpd.GeoDataFrame, int]:
    """The Sri Lanka rows as a GeoDataFrame in EPSG:4326, and the file's total row count."""
    csv.field_size_limit(10**9)
    rows: list[dict[str, Any]] = []
    total = 0
    with path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            total += 1
            if row["country"] == COUNTRY:
                rows.append(row)
    if not rows:
        raise ValueError(f"no {COUNTRY} rows in {path.name}")
    frame = gpd.GeoDataFrame(
        {
            "zone_id": [r["fbcz_id"] for r in rows],
            "name": [r["name"].title() for r in rows],
            "population_source": [float(r["win_population"]) for r in rows],
            "area_source": [float(r["area"]) for r in rows],
            "generated": [r["cz_gen_ds"] for r in rows],
        },
        geometry=[wkt.loads(r["geography"]) for r in rows],
        crs="EPSG:4326",
    )
    return frame, total


def district_overlap(
    zones: gpd.GeoDataFrame, spine_dir: Path
) -> tuple[dict[str, list[dict[str, Any]]], list[str]]:
    """Per zone, the districts it overlaps and the share of the zone's area in each.

    Computed in EPSG:5235. Shares sum to less than 1 where a zone reaches the sea or lies outside
    the district polygons; that remainder is reported, not hidden.
    """
    geographies = pd.read_parquet(spine_dir / "geographies.parquet")
    names = {
        str(r["geography_id"]): str(r["name_en"])
        for r in cast(list[dict[str, Any]], geographies.to_dict("records"))
        if r["level"] == 2 and r["status"] == "current"
    }
    versions = gpd.GeoDataFrame(gpd.read_parquet(spine_dir / "geography_versions.geoparquet"))
    districts = versions[versions["geography_id"].isin(names) & (versions["status"] == "current")]
    districts = districts.to_crs(WORK_CRS)[["geography_id", "geometry"]]
    projected = zones.to_crs(WORK_CRS)
    out: dict[str, list[dict[str, Any]]] = {}
    notes: list[str] = []
    for zone_id, geom in zip(zones["zone_id"], projected.geometry, strict=True):
        shares: list[dict[str, Any]] = []
        covered = 0.0
        for gid, dgeom in zip(districts["geography_id"], districts.geometry, strict=True):
            if not geom.intersects(dgeom):
                continue
            share = geom.intersection(dgeom).area / geom.area
            covered += share
            if share >= MIN_SHARE:
                shares.append(
                    {"geography_id": str(gid), "name": names[str(gid)], "share": round(share, 4)}
                )
        shares.sort(key=lambda s: -float(s["share"]))
        out[str(zone_id)] = shares
        if covered < 0.95:
            notes.append(f"{zone_id}: {1 - covered:.1%} of the zone lies outside the districts")
    return out, notes


def build(raw_root: Path, spine_dir: Path, out_dir: Path) -> dict[str, Any]:
    """Write ``zones.geoparquet``, ``summary.json`` and the browser files under ``web/``."""
    path, meta = _latest(raw_root)
    zones, total_rows = read_zones(path)
    problems: list[str] = []

    invalid = [
        str(z) for z, ok in zip(zones["zone_id"], zones.geometry.is_valid, strict=True) if not ok
    ]
    if invalid:
        problems.append(f"invalid geometry, repaired with make_valid: {', '.join(invalid)}")
        zones["geometry"] = zones.geometry.apply(shapely.make_valid)

    zones["area_km2"] = (zones.to_crs(WORK_CRS).area / 1e6).round(2)
    zones["area_ratio_source"] = (zones["area_km2"] / zones["area_source"]).round(3)
    off = zones[(zones["area_ratio_source"] < 0.9) | (zones["area_ratio_source"] > 1.1)]
    for _, r in off.iterrows():
        problems.append(
            f"{r['zone_id']} ({r['name']}): our area {r['area_km2']} km2 "
            f"vs source {r['area_source']}"
        )

    overlap, outside = district_overlap(zones, spine_dir)
    problems += outside
    zones["districts"] = [json.dumps(overlap[str(z)]) for z in zones["zone_id"]]
    zones["dataset_id"] = DATASET_ID
    zones["snapshot_sha256"] = meta["sha256"]
    zones["data_nature"] = "modelled_estimate"
    zones["information_floor"] = FLOOR
    zones["verification"] = "machine_extracted"

    out_dir.mkdir(parents=True, exist_ok=True)
    zones.to_parquet(out_dir / "zones.geoparquet", index=False)

    web = out_dir / "web"
    web.mkdir(exist_ok=True)
    features = []
    for _, r in zones.sort_values("population_source", ascending=False).iterrows():
        geom = shapely.set_precision(
            r.geometry.simplify(WEB_TOLERANCE_DEG, preserve_topology=True), 1e-5
        )
        features.append(
            {
                "type": "Feature",
                "id": r["zone_id"],
                "properties": {
                    "zone_id": r["zone_id"],
                    "name": r["name"],
                    "population": round(float(cast(Any, r["population_source"]))),
                    "area_km2": float(cast(Any, r["area_km2"])),
                    "districts": overlap[str(r["zone_id"])],
                },
                "geometry": json.loads(shapely.to_geojson(geom)),
            }
        )
    (web / "zones.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":"))
        + "\n"
    )
    info = {
        "dataset_id": DATASET_ID,
        "title": "Commuting zones (Data for Good at Meta, March 2023)",
        "licence": "CC BY (HDX licence field; version not stated)",
        "attribution": "Data for Good at Meta",
        "url": meta["url"],
        "retrieved_at": meta["retrieved_at"],
        "sha256": meta["sha256"],
        "data_nature": "modelled_estimate",
        "information_floor": FLOOR,
        "caveats": [
            "Zones, not flows: the file gives no commuter counts and no origin-destination pairs.",
            "Built from Facebook users with location services on; not a census of commuters.",
            "Zone population is Meta's estimate of the people inside the zone, not a count.",
            "District shares are overlap areas for context; a zone is not a union of districts.",
            "Zone names are Meta's own labels (a town inside the zone), not official unit names.",
        ],
        "zones": len(features),
        "geometry_simplified_deg": WEB_TOLERANCE_DEG,
    }
    (web / "commuting.json").write_text(json.dumps(info, indent=2) + "\n")

    summary = {
        "snapshot": {k: meta[k] for k in ("key", "sha256", "url", "retrieved_at", "size_bytes")},
        "file_rows": total_rows,
        "sri_lanka_zones": len(zones),
        "population_sum": round(float(cast(Any, zones["population_source"].sum()))),
        "area_km2_sum": round(float(cast(Any, zones["area_km2"].sum())), 1),
        "problems": problems,
        "web_bytes": (web / "zones.geojson").stat().st_size,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def web_files(build_dir: Path, target: Path) -> dict[str, Any]:
    """Copy the browser files into an atlas bundle under ``commuting/``."""
    import shutil

    src = build_dir / "web"
    if not (src / "zones.geojson").exists():
        return {"available": False, "reason": "no commuting-zones build (`slf commuting-zones`)"}
    dst = target / "commuting"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    info = json.loads((src / "commuting.json").read_text())
    return {
        "available": True,
        "files": sorted(p.name for p in dst.iterdir()),
        "zones": info["zones"],
        "source": {k: info[k] for k in ("dataset_id", "licence", "url", "retrieved_at", "sha256")},
    }
