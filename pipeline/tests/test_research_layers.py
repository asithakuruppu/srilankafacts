import csv
import json
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import rasterio
import yaml
from rasterio.transform import from_origin
from shapely.geometry import Point, box

from slf import research_layers as rl
from slf import research_layers_sources as sources
from slf.schemas import Observation
from slf.spatial import zonal
from slf.spatial.build import Hierarchy, Layer

CATALOG = Path(__file__).resolve().parents[2] / "catalog"


@pytest.fixture
def ctx(tmp_path: Path) -> rl.Context:
    frame = gpd.GeoDataFrame(
        {"geography_id": ["LK1103005", "LK1103010"]},
        geometry=[box(80.0, 7.0, 80.1, 7.1), box(80.1, 7.0, 80.2, 7.1)],
        crs="EPSG:4326",
    )
    zones = zonal.Zones.from_frame(frame)
    both = np.array([0, 1])
    members = {"LK1103005": both[:1], "LK1103010": both[1:], "LK": both}
    hierarchy = Hierarchy([*zones.ids, "LK"], {"LK": 0}, members)
    return rl.Context([tmp_path], CATALOG, zones, hierarchy, tmp_path, tmp_path / "out")


def hold(ctx: rl.Context, source: str, dataset: str, name: str) -> Path:
    folder = ctx.roots[0] / "raw" / source / dataset / "20261223T000000Z"
    folder.mkdir(parents=True, exist_ok=True)
    meta = {"sha256": "0" * 64, "url": "https://example.org", "retrieved_at": "20261223T000000Z"}
    (folder / f"{name}.meta.json").write_text(json.dumps(meta))
    return folder / name


def test_specs_match_the_catalogue() -> None:
    for spec in rl.SPECS.values():
        assert (CATALOG / "indicators" / f"{spec.id}.yaml").exists()
        entry = yaml.safe_load((CATALOG / "datasets" / f"{spec.dataset}.yaml").read_text())
        assert spec.id in entry["indicators"]
        assert spec.distribution == "downloads_only"
    fetched = {f.dataset for f in sources.files()} | {"emsr851-ditwah"}
    for dataset in fetched:
        assert (CATALOG / "datasets" / f"{dataset}.yaml").exists()
    assert set(rl.BUILDERS) <= fetched
    assert set(rl.BUILDERS) >= rl.MODEL_ONLY


def test_gadm_districts_are_complete() -> None:
    with (CATALOG / "geographies/codes/gadm41-gid1.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len({r["geography_id"] for r in rows}) == len({r["external_code"] for r in rows}) == 25


def test_band_reads_the_chosen_band(tmp_path: Path) -> None:
    path = tmp_path / "two.tif"
    with rasterio.open(
        path, "w", driver="GTiff", width=2, height=2, count=2, dtype="uint8", crs="EPSG:4326",
        transform=from_origin(80, 8, 1, 1),
    ) as d:  # fmt: skip
        d.write(np.zeros((2, 2), "uint8"), 1)
        d.write(np.full((2, 2), 7, "uint8"), 2)
    with rasterio.open(path) as d:
        assert rl.Band(d, 2).read(1).tolist() == [[7, 7], [7, 7]]
        assert rl.Band(d, 2).width == 2


def test_points_outside_every_place_are_counted(ctx: rl.Context) -> None:
    points = gpd.GeoDataFrame(
        geometry=[Point(80.05, 7.05), Point(80.15, 7.05), Point(80.16, 7.05), Point(85, 7)],
        crs="EPSG:4326",
    )
    counts, placed, outside = rl._count(ctx, points)
    assert counts.tolist() == [1, 2]
    assert outside == 1
    assert placed.geography_id.isna().tolist() == [False, False, False, True]


def test_overlap_splits_area_between_places(ctx: rl.Context) -> None:
    area = rl._overlap(ctx, gpd.GeoSeries([box(80.05, 7.0, 80.125, 7.1)], crs="EPSG:4326"))
    assert area[0] / area[1] == pytest.approx(2, rel=0.01)
    assert area.sum() == pytest.approx(9150, rel=0.02)  # 0.075 x 0.1 degree in hectares


def test_month_rain_adds_up_and_turns_the_map_over(tmp_path: Path) -> None:
    rows = np.zeros(rl.LINK_SHAPE, "float32")
    rows[0] = 4.0  # mm per hour in the first stored row
    with rasterio.MemoryFile() as memory:
        with memory.open(
            driver="GTiff", width=rl.LINK_SHAPE[1], height=rl.LINK_SHAPE[0], count=1,
            dtype="float32", crs="EPSG:32644", transform=from_origin(0, 0, 1, 1),
        ) as d:  # fmt: skip
            d.write(rows, 1)
        data = memory.read()
    path = tmp_path / "maps.zip"
    with zipfile.ZipFile(path, "w") as z:
        for name in ("201910010000.tif", "201910010015.tif", "201911010000.tif"):
            z.writestr(f"maps/{name}", data)
    month, count, total = rl._month_rain((str(path), "201910"))
    assert (month, count) == ("201910", 2)
    assert total[-1].tolist() == [2.0] * rl.LINK_SHAPE[1]  # two quarter hours at 4 mm per hour
    assert total[0].sum() == 0


def test_series_rows_satisfy_the_schema(ctx: rl.Context) -> None:
    layer = Layer("ceylon-trade-1825-1938", [], "admin-country", "x.xlsx")
    frame = rl._series(
        ctx, layer, "ceylon_imports", {1900: {"LK": 1.5}}, "x.xlsx", data_nature="reconstruction",
        breakdown={"prices": "current"},
    )[0]  # fmt: skip
    row = Observation(**frame.iloc[0].to_dict())
    assert (row.geography_id, row.period, row.value) == ("LK", "1900", 1.5)
    assert row.verification == "machine_extracted"


def test_ceylon_sheet_keeps_only_years(ctx: rl.Context) -> None:
    import openpyxl

    book = openpyxl.Workbook()
    book.active.title = "Ceylon (Sri Lanka)"  # type: ignore[union-attr]
    for row in (["Years", "Population (000)"], [1800, 1289.1], [1801, None], [None, 5], [101, 7]):
        book.active.append(row)  # type: ignore[union-attr]
    assert rl._years(book.active, 1) == {1800: {"LK": 1289.1}}


def test_unknown_migration_region_name_fails_the_check(
    ctx: rl.Context, monkeypatch: pytest.MonkeyPatch
) -> None:
    hold(ctx, "zenodo", "net-migration-2000-2019", "polyg_adm1_dataNetMgr.gpkg").touch()
    years = {f"netMgr_{y}": [1.0] for y in range(2000, 2020)}
    row = {"iso3": ["LKA"], "GID_1": ["LKA.5_1"], "NAME_1": ["Galle"], "netMgr_20yrsum": [20.0]}
    monkeypatch.setattr(rl.gpd, "read_file", lambda *a, **k: pd.DataFrame({**row, **years}))
    out = rl.migration(ctx)
    assert out.checks[0][1] is False
    assert "Galle" in out.checks[0][2]


def test_a_withheld_dataset_leaves_no_old_values(
    ctx: rl.Context, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    old = tmp_path / "out" / "rice-yield-1km" / "observations.parquet"
    old.parent.mkdir(parents=True)
    old.write_bytes(b"old")
    monkeypatch.setattr(rl, "load_zones", lambda _: ctx.zones)
    monkeypatch.setattr(rl.Hierarchy, "from_spine", lambda *_: ctx.hierarchy)
    monkeypatch.setitem(
        rl.BUILDERS, "rice-yield-1km", lambda _: rl.Out("rice-yield-1km", pd.DataFrame(), ["held"])
    )
    rl.build(
        raw_root=tmp_path / "raw", catalog_root=CATALOG, spine_dir=tmp_path, held_dir=tmp_path,
        out_dir=tmp_path / "out", only=["rice-yield-1km"],
    )  # fmt: skip
    assert not old.exists()
    assert "held" in (old.parent / "qa.md").read_text()
