"""Commuting zones on a synthetic file and spine: country filter, overlap shares, outputs."""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box

from slf import commuting_zones as cz

HEADER = (
    "region,fbcz_id,name,fbcz_id_num,cz_gen_ds,win_population,win_roads_km,area,country,geography\n"
)


def _row(zone: str, name: str, country: str, minx: float, maxx: float) -> str:
    ring = f"{minx} 7.0, {maxx} 7.0, {maxx} 7.1, {minx} 7.1, {minx} 7.0"
    return f'Asia,{zone},{name},1,3/5/23,1000,10,120.0,{country},"POLYGON (({ring}))"\n'


def _spine(path: Path) -> Path:
    path.mkdir(parents=True)
    pd.DataFrame(
        [
            {"geography_id": "LK11", "level": 2, "name_en": "West", "status": "current"},
            {"geography_id": "LK12", "level": 2, "name_en": "East", "status": "current"},
        ]
    ).to_parquet(path / "geographies.parquet")
    gpd.GeoDataFrame(
        {"geography_id": ["LK11", "LK12"], "level": [2, 2], "status": ["current", "current"]},
        geometry=[box(80.0, 7.0, 80.1, 7.1), box(80.1, 7.0, 80.2, 7.1)],
        crs=4326,
    ).to_parquet(path / "geography_versions.geoparquet")
    return path


def _raw(root: Path, rows: str) -> Path:
    folder = root / cz.SOURCE_ID / cz.DATASET_ID / "20261220T000000Z"
    folder.mkdir(parents=True)
    (folder / cz.FILENAME).write_text(HEADER + rows, encoding="utf-8-sig")
    (folder / f"{cz.FILENAME}.meta.json").write_text(
        json.dumps(
            {"key": "k", "sha256": "a" * 64, "url": "u", "retrieved_at": "t", "size_bytes": 1}
        )
    )
    return root


def test_only_sri_lanka_zones_are_kept_with_district_shares(tmp_path: Path) -> None:
    rows = _row("Asia1", "WESTERN TOWN", "Sri Lanka", 80.0, 80.15) + _row(
        "Asia2", "elsewhere", "Canada", 80.0, 80.1
    )
    raw = _raw(tmp_path / "raw", rows)
    summary = cz.build(raw, _spine(tmp_path / "spine"), tmp_path / "out")
    assert summary["file_rows"] == 2
    assert summary["sri_lanka_zones"] == 1
    collection = json.loads((tmp_path / "out/web/zones.geojson").read_text())
    (feature,) = collection["features"]
    assert feature["properties"]["name"] == "Western Town"
    shares = {d["geography_id"]: d["share"] for d in feature["properties"]["districts"]}
    assert shares == pytest.approx({"LK11": 0.6667, "LK12": 0.3333}, abs=0.001)
    frame = gpd.read_parquet(tmp_path / "out/zones.geoparquet")
    assert frame.loc[0, "data_nature"] == "modelled_estimate"
    assert frame.loc[0, "snapshot_sha256"] == "a" * 64


def test_zone_outside_the_districts_is_reported_not_dropped(tmp_path: Path) -> None:
    raw = _raw(tmp_path / "raw", _row("Asia1", "at sea", "Sri Lanka", 81.0, 81.1))
    summary = cz.build(raw, _spine(tmp_path / "spine"), tmp_path / "out")
    assert summary["sri_lanka_zones"] == 1
    assert any("outside the districts" in p for p in summary["problems"])


def test_missing_snapshot_and_missing_country_fail_loudly(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        cz.build(tmp_path / "none", _spine(tmp_path / "spine"), tmp_path / "out")
    raw = _raw(tmp_path / "raw", _row("Asia2", "elsewhere", "Canada", 80.0, 80.1))
    with pytest.raises(ValueError):
        cz.build(raw, _spine(tmp_path / "spine2"), tmp_path / "out")


def test_web_files_copy_into_the_bundle(tmp_path: Path) -> None:
    raw = _raw(tmp_path / "raw", _row("Asia1", "town", "Sri Lanka", 80.0, 80.1))
    cz.build(raw, _spine(tmp_path / "spine"), tmp_path / "out")
    info = cz.web_files(tmp_path / "out", tmp_path / "bundle")
    assert info["available"] and info["zones"] == 1
    assert (tmp_path / "bundle/commuting/zones.geojson").exists()
    assert cz.web_files(tmp_path / "nothing", tmp_path / "b2")["available"] is False
