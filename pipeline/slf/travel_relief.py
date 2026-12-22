"""Shaded relief for the travel-time maps and cartograms (D-066).

- Sri Lanka: hillshade computed from the Copernicus DEM GLO-30 tiles already held, averaged to
  ``LK_RELIEF_STEP`` degrees first (so the shading shows hills and valleys, not 30 m noise).
- World: Natural Earth's 1:50m shaded relief raster, averaged to ``WORLD_RELIEF_STEP`` degrees.

Both are written as 8-bit greyscale PNGs (0 = no data, 1-255 = shade, 128 flat) on a regular
lon/lat grid whose corners are recorded in ``travel.json``. The page warps them through the
same cartogram mapping as the travel times. Relief is decoration for reading the shape of the
land: no travel time depends on it.
"""

from __future__ import annotations

import io
import math
from pathlib import Path
from typing import Any

import numpy as np

from slf.storage import Storage

LK_RELIEF_STEP = 0.003  # about 330 m
LK_EXAGGERATION = 4.0  # vertical exaggeration so hills read at this cell size
WORLD_RELIEF_STEP = 0.125
WORLD_LAT = (-60.0, 85.0)
WORLD_CONTRAST = 2.0
FLAT = 181  # flat ground in both relief files (1 + 254 x sin 45°); the page relies on it


def _latest_tiles(storage: Storage, source: str, dataset: str, suffix: str) -> list[str]:
    best: dict[str, str] = {}
    for key in storage.list(f"raw/{source}/{dataset}"):
        if not key.endswith(suffix):
            continue
        name = key.rsplit("/", 1)[-1]
        if name not in best or key > best[name]:
            best[name] = key
    return sorted(best.values())


def hillshade(
    dem: np.ndarray, cell_m: tuple[float, float], azimuth: float = 315.0, altitude: float = 45.0
) -> np.ndarray:
    """Standard hillshade (0..1) of a DEM in metres on a grid of (dx, dy) metres per cell."""
    dx, dy = cell_m
    gy, gx = np.gradient(dem, dy, dx)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az = math.radians(360.0 - azimuth + 90.0)
    alt = math.radians(altitude)
    shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    return np.clip(shade, 0.0, 1.0)


def _png(grey: np.ndarray) -> bytes:
    import importlib

    pil: Any = importlib.import_module("PIL.Image")
    buf = io.BytesIO()
    pil.fromarray(grey.astype(np.uint8), mode="L").save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _to_grey(shade: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """0..1 shade to 1..255 (flat ground ~ 181 for a 45° sun); 0 where there is no data."""
    g = np.clip(np.round(1 + shade * 254), 1, 255)
    return np.where(valid, g, 0).astype(np.uint8)


def lk_relief(
    storage: Storage, tmp: Path, bounds: tuple[float, float, float, float], country: Any
) -> tuple[bytes, dict[str, Any]]:
    """Hillshade PNG for Sri Lanka from Copernicus DEM tiles, masked to the country."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.warp import reproject
    from shapely import contains_xy

    from slf.travel_time import local_path

    minx, miny, maxx, maxy = bounds
    lon0 = math.floor(minx / LK_RELIEF_STEP) * LK_RELIEF_STEP
    lat1 = math.ceil(maxy / LK_RELIEF_STEP) * LK_RELIEF_STEP
    ncol = math.ceil((maxx - lon0) / LK_RELIEF_STEP)
    nrow = math.ceil((lat1 - miny) / LK_RELIEF_STEP)
    dst = np.full((nrow, ncol), np.nan, dtype=np.float32)
    transform = from_origin(lon0, lat1, LK_RELIEF_STEP, LK_RELIEF_STEP)
    tiles = _latest_tiles(storage, "copernicus", "copernicus-dem-glo30", "_DEM.tif")
    for key in tiles:
        part = np.full((nrow, ncol), np.nan, dtype=np.float32)
        with rasterio.open(local_path(storage, key, tmp)) as src:
            reproject(
                source=rasterio.band(src, 1),
                destination=part,
                dst_transform=transform,
                dst_crs="EPSG:4326",
                dst_nodata=np.nan,
                resampling=Resampling.average,
            )
        dst = np.where(np.isnan(dst), part, dst)
    lat_mid = math.radians((miny + maxy) / 2)
    cell = (LK_RELIEF_STEP * 111_320 * math.cos(lat_mid), LK_RELIEF_STEP * 110_570)
    filled = np.nan_to_num(dst, nan=0.0) * LK_EXAGGERATION
    shade = hillshade(filled, cell)
    cols, rows = np.meshgrid(np.arange(ncol), np.arange(nrow))
    cx = lon0 + (cols + 0.5) * LK_RELIEF_STEP
    cy = lat1 - (rows + 0.5) * LK_RELIEF_STEP
    land = contains_xy(country.buffer(0.01), cx.ravel(), cy.ravel()).reshape(nrow, ncol)
    grey = _to_grey(shade, land & np.isfinite(dst))
    meta = {
        "lon0": round(lon0, 6),
        "lat1": round(lat1, 6),
        "step": LK_RELIEF_STEP,
        "ncols": ncol,
        "nrows": nrow,
        "tiles": len(tiles),
        "tile_keys": tiles,
        "source": "Copernicus DEM GLO-30, averaged to the grid, hillshade sun 315°/45°, "
        f"vertical exaggeration x{LK_EXAGGERATION:g}",
    }
    return _png(grey), meta


def world_relief_from_zip(path: Path) -> tuple[bytes, dict[str, Any]]:
    import tempfile
    import zipfile

    with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(path) as zf:
        zf.extractall(td)
        tif = sorted(Path(td).rglob("*.tif"))[0]
        return world_relief(tif)


def world_relief(path: Path) -> tuple[bytes, dict[str, Any]]:
    """Natural Earth shaded relief, averaged to WORLD_RELIEF_STEP over 60°S to 85°N."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.warp import reproject

    lat0, lat1 = WORLD_LAT
    ncol = int(360 / WORLD_RELIEF_STEP)
    nrow = int((lat1 - lat0) / WORLD_RELIEF_STEP)
    dst = np.zeros((nrow, ncol), dtype=np.float32)
    with rasterio.open(path) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=dst,
            src_crs=src.crs or "EPSG:4326",
            dst_transform=from_origin(-180.0, lat1, WORLD_RELIEF_STEP, WORLD_RELIEF_STEP),
            dst_crs="EPSG:4326",
            resampling=Resampling.average,
        )
    # Natural Earth relief: flat ground and water sit at its most common value (206 in SR_50M).
    # Re-centre so flat ground is FLAT, as in the Sri Lanka hillshade, and stretch the contrast
    # (the averaging to WORLD_RELIEF_STEP flattens it).
    vals, counts = np.unique(np.round(dst).astype(int), return_counts=True)
    flat_src = int(vals[np.argmax(counts)])
    grey = np.clip(np.round(FLAT + (dst - flat_src) * WORLD_CONTRAST), 1, 255).astype(np.uint8)
    meta = {
        "lon0": -180.0,
        "lat1": lat1,
        "step": WORLD_RELIEF_STEP,
        "ncols": ncol,
        "nrows": nrow,
        "source": "Natural Earth 1:50m shaded relief (SR_50M), averaged to the grid, "
        f"re-centred so flat ground is {FLAT}, contrast x{WORLD_CONTRAST:g}",
    }
    return _png(grey), meta
