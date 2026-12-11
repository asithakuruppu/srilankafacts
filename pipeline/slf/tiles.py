"""Native-resolution map tiles from held raster snapshots (D-067).

Each tileset is one overview PMTiles file for the whole island (zoom 6 to 11, a majority
resample) and region files for zoom 12 to 14, one per square of the web-map grid, so that every
file stays under the free hosting limit and a browser fetches only the area on screen. Pixels
hold the source class code (0 = no data or outside Sri Lanka), never a colour: the web app
colours them. Raw snapshots are read, never written.
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
import zlib
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import rasterio
import shapely
from pmtiles.tile import Compression, TileType, zxy_to_tileid
from pmtiles.writer import Writer
from rasterio.features import geometry_mask
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject, transform, transform_bounds
from rasterio.windows import Window
from rasterio.windows import from_bounds as window_from_bounds

from slf.spatial.build import digest, held_files
from slf.tile_layers import TILESETS as TILESETS
from slf.tile_layers import TilesetSpec

TILE = 256
MERCATOR = 20037508.342789244  # half the width of EPSG:3857 in metres
MIN_ZOOM = 6
MAX_ZOOM = 14  # about 9.5 m per pixel at 7° N
REGION_MIN_ZOOM = 12  # region files hold this zoom and closer
REGION_ZOOM = 9  # one region is one tile of this zoom, about 75 km across
MAX_FILE_BYTES = 25 * 1024 * 1024  # Cloudflare's free-plan limit per file


def tile_bounds(z: int, x: int, y: int) -> tuple[float, float, float, float]:
    """Bounds of a web-map tile in EPSG:3857 metres: west, south, east, north."""
    size = 2 * MERCATOR / 2**z
    west = -MERCATOR + x * size
    north = MERCATOR - y * size
    return west, north - size, west + size, north


def tile_range(z: int, bounds: tuple[float, float, float, float]) -> Iterable[tuple[int, int]]:
    """The (x, y) of every tile of zoom z that touches EPSG:3857 bounds."""
    size = 2 * MERCATOR / 2**z
    west, south, east, north = bounds
    for x in range(int((west + MERCATOR) // size), int((east + MERCATOR) // size) + 1):
        for y in range(int((MERCATOR - north) // size), int((MERCATOR - south) // size) + 1):
            yield x, y


def mean_downsample(array: np.ndarray) -> np.ndarray:
    """Halve a value raster: the mean of the non-zero values of each 2x2 block (0 if all 0)."""
    total = np.zeros((array.shape[0] // 2, array.shape[1] // 2), dtype=np.uint16)
    count = np.zeros(total.shape, dtype=np.uint8)
    for row in (0, 1):
        for col in (0, 1):
            part = array[row::2, col::2]
            total += part
            count += part > 0
    return ((total + count // 2) // np.maximum(count, 1)).astype(np.uint8)


def encode_values(values: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """Spread lo..hi over 1..255 (values outside are clipped); NaN becomes 0, no data."""
    out = np.zeros(values.shape, dtype=np.uint8)
    for start in range(0, values.shape[0], 1024):  # in strips: the arrays are large
        part = values[start : start + 1024]
        scaled = 1 + np.rint((np.clip(part, lo, hi) - lo) / (hi - lo) * 254)
        out[start : start + 1024] = np.where(np.isnan(part), 0, scaled).astype(np.uint8)
    return out


def decode_values(codes: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return lo + (codes.astype(np.float64) - 1) / 254 * (hi - lo)


def majority_downsample(array: np.ndarray) -> np.ndarray:
    """Halve a class raster: the most common non-zero value of each 2x2 block (0 if all 0)."""
    blocks = [array[0::2, 0::2], array[0::2, 1::2], array[1::2, 0::2], array[1::2, 1::2]]
    best = blocks[0].copy()
    best_count = np.zeros(best.shape, dtype=np.uint8)
    for value in blocks:
        count = np.zeros(best.shape, dtype=np.uint8)
        for other in blocks:
            count += value == other
        count[value == 0] = 0
        better = count > best_count
        best[better] = value[better]
        best_count[better] = count[better]
    return best


def encode_png(array: np.ndarray) -> bytes:
    """An 8-bit greyscale PNG with no colour profile, so a browser reads the values unchanged."""
    height, width = array.shape

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        )

    rows = np.zeros((height, width + 1), dtype=np.uint8)  # leading 0 = no row filter
    rows[:, 1:] = array
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows.tobytes(), 9))
        + chunk(b"IEND", b"")
    )


def split_tiles(array: np.ndarray, z: int, x0: int, y0: int) -> dict[tuple[int, int, int], bytes]:
    """Cut a raster whose top-left tile is (x0, y0) into encoded tiles; empty tiles are left out."""
    out: dict[tuple[int, int, int], bytes] = {}
    for row in range(array.shape[0] // TILE):
        for col in range(array.shape[1] // TILE):
            part = array[row * TILE : (row + 1) * TILE, col * TILE : (col + 1) * TILE]
            if part.any():
                out[(z, x0 + col, y0 + row)] = encode_png(part)
    return out


def write_pmtiles(
    path: Path, tiles: dict[tuple[int, int, int], bytes], metadata: dict[str, Any]
) -> None:
    lonlat = (79.4, 5.8, 82.1, 9.95)
    ordered = sorted((zxy_to_tileid(*key), data) for key, data in tiles.items())
    with path.open("wb") as handle:
        writer = Writer(handle)
        for tile_id, data in ordered:
            writer.write_tile(tile_id, data)
        writer.finalize(
            {
                "tile_type": TileType.PNG,
                "tile_compression": Compression.NONE,
                "min_lon_e7": int(lonlat[0] * 1e7),
                "min_lat_e7": int(lonlat[1] * 1e7),
                "max_lon_e7": int(lonlat[2] * 1e7),
                "max_lat_e7": int(lonlat[3] * 1e7),
                "center_zoom": 7,
                "center_lon_e7": int(80.7 * 1e7),
                "center_lat_e7": int(7.8 * 1e7),
            },
            metadata,
        )


def write_region(
    out_dir: Path,
    tiles: dict[tuple[int, int, int], bytes],
    z: int,
    x: int,
    y: int,
    metadata: dict[str, Any],
    limit: int = MAX_FILE_BYTES,
) -> list[dict[str, Any]]:
    """Write one region's tiles; if the file would pass the limit, split the region in four."""
    path = out_dir / f"r{z}-{x}-{y}.pmtiles"
    write_pmtiles(path, tiles, metadata)
    if path.stat().st_size <= limit:
        return [{"z": z, "x": x, "y": y, **_file_entry(path)}]
    path.unlink()
    if z + 1 >= REGION_MIN_ZOOM:
        raise ValueError(f"region {z}/{x}/{y} cannot be split below the {limit} byte limit")
    out: list[dict[str, Any]] = []
    for cx in (2 * x, 2 * x + 1):
        for cy in (2 * y, 2 * y + 1):
            part = {
                key: data
                for key, data in tiles.items()
                if (key[1] >> (key[0] - z - 1), key[2] >> (key[0] - z - 1)) == (cx, cy)
            }
            if part:
                out += write_region(out_dir, part, z + 1, cx, cy, metadata, limit)
    return out


def _file_entry(path: Path) -> dict[str, Any]:
    content = path.read_bytes()
    return {
        "file": path.name,
        "bytes": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
    }


def country_geometry(spine_dir: Path) -> Any:
    versions = gpd.read_parquet(spine_dir / "geography_versions.geoparquet")
    rows = versions[versions["level"] == 0]
    if rows.empty:
        rows = versions[versions["level"] == 4]
    return shapely.union_all(np.asarray(rows.to_crs(3857).geometry.values, dtype=object))


def read_window(source: Any, bounds: tuple[float, float, float, float], halo: int) -> Window | None:
    """The window of a source that covers EPSG:4326 bounds, padded, or None if outside it."""
    left, bottom, right, top = transform_bounds("EPSG:4326", source.crs, *bounds, densify_pts=21)
    wanted = window_from_bounds(left, bottom, right, top, source.transform)
    pad = halo + 2
    col0 = max(math.floor(wanted.col_off) - pad, 0)
    row0 = max(math.floor(wanted.row_off) - pad, 0)
    col1 = min(math.ceil(wanted.col_off + wanted.width) + pad, source.width)
    row1 = min(math.ceil(wanted.row_off + wanted.height) + pad, source.height)
    if col1 <= col0 or row1 <= row0:
        return None
    return Window(col0, row0, col1 - col0, row1 - row0)  # type: ignore[call-arg]


def render_region(
    spec: TilesetSpec,
    groups: list[list[str]],
    country: Any,
    z: int,
    x: int,
    y: int,
) -> np.ndarray:
    """One region at the tileset's finest zoom, 0 / NaN outside Sri Lanka and where no data."""
    size = TILE * 2 ** (spec.max_zoom - z)
    bounds = tile_bounds(z, x, y)
    dst = from_bounds(*bounds, size, size)
    classes = spec.kind == "classes"
    array = (
        np.zeros((size, size), dtype=np.uint8)
        if classes
        else np.full((size, size), np.nan, dtype=np.float32)
    )
    lonlat = transform_bounds("EPSG:3857", "EPSG:4326", *bounds)
    nodata = 0 if classes else np.nan
    for group in groups:
        sources = [rasterio.open(uri) for uri in group]
        try:
            window = read_window(sources[0], lonlat, spec.halo)
            if window is None:
                continue
            if spec.average_nodata is not None:
                reproject(
                    rasterio.band(sources[0], 1),
                    array,
                    src_nodata=spec.average_nodata,
                    dst_transform=dst,
                    dst_crs="EPSG:3857",
                    dst_nodata=nodata,
                    resampling=Resampling.average,
                    init_dest_nodata=False,
                )
                continue
            arrays = [s.read(1, window=window) for s in sources]
            src_transform = sources[0].window_transform(window)
            reproject(
                spec.convert(arrays, src_transform, sources[0].crs),
                array,
                src_transform=src_transform,
                src_crs=sources[0].crs,
                src_nodata=nodata,
                dst_transform=dst,
                dst_crs="EPSG:3857",
                dst_nodata=nodata,
                resampling=Resampling.nearest,
                init_dest_nodata=False,
            )
        finally:
            for source in sources:
                source.close()
    outside = geometry_mask([country], out_shape=array.shape, transform=dst)
    array[outside] = nodata
    return array


def auto_range(
    spec: TilesetSpec, groups: list[list[str]], bounds: tuple[float, float, float, float]
) -> tuple[float, float]:
    """The 1st and 99th percentile of the source values over the country's bounding box."""
    found = []
    for group in groups:
        with rasterio.open(group[0]) as source:
            window = read_window(source, bounds, 0)
            if window is None:
                continue
            values = spec.convert(
                [source.read(1, window=window)], source.window_transform(window), source.crs
            )
            found.append(values[np.isfinite(values)])
    low, high = np.percentile(np.concatenate(found), [1, 99])
    return (
        spec.lo if spec.lo is not None else math.floor(low * 10) / 10,
        spec.hi if spec.hi is not None else math.ceil(high * 10) / 10,
    )


def check_pixels(
    spec: TilesetSpec,
    groups: list[list[str]],
    z: int,
    x: int,
    y: int,
    array: np.ndarray,
    count: int,
    rng: np.random.Generator,
) -> tuple[int, int]:
    """Compare tile codes with the source value at each pixel centre: (checked, equal). Not
    possible where a value comes from neighbouring pixels (slope) or an average."""
    if spec.halo or spec.average_nodata is not None:
        return 0, 0
    rows, cols = np.nonzero(array)
    if not len(rows):
        return 0, 0
    pick = rng.choice(len(rows), size=min(count, len(rows)), replace=False)
    west, _, east, north = tile_bounds(z, x, y)
    step = (east - west) / array.shape[1]
    mx = west + (cols[pick] + 0.5) * step
    my = north - (rows[pick] + 0.5) * step
    classes = spec.kind == "classes"
    found = np.zeros(len(pick)) if classes else np.full(len(pick), np.nan)
    for group in groups:
        sources = [rasterio.open(uri) for uri in group]
        try:
            xs, ys = transform("EPSG:3857", sources[0].crs, mx.tolist(), my.tolist())[:2]
            b = sources[0].bounds
            px, py = np.asarray(xs), np.asarray(ys)
            inside = (px >= b.left) & (px < b.right) & (py > b.bottom) & (py <= b.top)
            if not inside.any():
                continue
            points = list(zip(px[inside], py[inside], strict=True))
            arrays = [np.array([v[0] for v in s.sample(points)]).reshape(-1, 1) for s in sources]
            value = spec.convert(arrays, sources[0].transform, sources[0].crs).ravel()
            has = value != 0 if classes else np.isfinite(value)
            found[np.flatnonzero(inside)[has]] = value[has]
        finally:
            for source in sources:
                source.close()
    expected = array[rows[pick], cols[pick]]
    if not classes:
        assert spec.lo is not None and spec.hi is not None
        found = encode_values(found.reshape(-1, 1).astype(np.float32), spec.lo, spec.hi).ravel()
    return len(pick), int((found == expected).sum())


def build_tileset(
    spec: TilesetSpec,
    data_root: Path,
    spine_dir: Path,
    out_dir: Path,
    only_regions: list[tuple[int, int]] | None = None,
) -> dict[str, Any]:
    files = held_files([data_root], spec.source, spec.dataset)
    if not files:
        raise ValueError(f"no snapshot of {spec.dataset} under {data_root / 'raw'}")
    for held in files:
        with held.path.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != held.sha256:
                raise ValueError(f"{held.path.name} does not match its recorded sha256")
    country = country_geometry(spine_dir)
    groups = spec.uris(files)
    classes = spec.kind == "classes"
    if not classes:
        lonlat = transform_bounds("EPSG:3857", "EPSG:4326", *country.bounds)
        lo, hi = (spec.lo, spec.hi)
        if lo is None or hi is None:
            lo, hi = auto_range(spec, groups, lonlat)
        spec = replace(spec, lo=lo, hi=hi)
    shrink = majority_downsample if classes else mean_downsample
    target = out_dir / spec.id
    target.mkdir(parents=True, exist_ok=True)
    for stale in target.glob("*.pmtiles"):
        stale.unlink()
    metadata = {"dataset_id": spec.dataset, "snapshot_sha256": digest(files)}
    rng = np.random.default_rng(0)
    regions: list[dict[str, Any]] = []
    overview: dict[tuple[int, int], np.ndarray] = {}  # tiles of the finest overview zoom
    top = REGION_MIN_ZOOM - 1
    areas = np.zeros(256)  # ground area (m²) per tile code
    checked = equal = 0
    wanted = only_regions or [
        (x, y)
        for x, y in tile_range(REGION_ZOOM, country.bounds)
        if country.intersects(shapely.box(*tile_bounds(REGION_ZOOM, x, y)))
    ]
    for x, y in wanted:
        array = render_region(spec, groups, country, REGION_ZOOM, x, y)
        if not classes:
            assert spec.lo is not None and spec.hi is not None
            array = encode_values(array, spec.lo, spec.hi)
        if not array.any():
            continue
        n, same = check_pixels(spec, groups, REGION_ZOOM, x, y, array, 500, rng)
        checked, equal = checked + n, equal + same
        # Ground area per code: a mercator pixel's ground area shrinks with cos² of latitude.
        west, _, east, north = tile_bounds(REGION_ZOOM, x, y)
        step = (east - west) / array.shape[1]
        my = north - (np.arange(array.shape[0]) + 0.5) * step
        weight = (step / np.cosh(my / 6378137.0)) ** 2
        for row in range(0, array.shape[0], 512):
            strip = array[row : row + 512]
            areas += np.bincount(
                strip.ravel(),
                weights=np.repeat(weight[row : row + 512], strip.shape[1]),
                minlength=256,
            )
        tiles: dict[tuple[int, int, int], bytes] = {}
        for z in range(spec.max_zoom, top - 1, -1):
            x0, y0 = x << (z - REGION_ZOOM), y << (z - REGION_ZOOM)
            if z >= REGION_MIN_ZOOM:
                tiles |= split_tiles(array, z, x0, y0)
                array = shrink(array)
            else:
                for row in range(array.shape[0] // TILE):
                    for col in range(array.shape[1] // TILE):
                        part = array[row * TILE : (row + 1) * TILE, col * TILE : (col + 1) * TILE]
                        if part.any():
                            overview[(x0 + col, y0 + row)] = part.copy()
        if tiles:
            regions += write_region(target, tiles, REGION_ZOOM, x, y, metadata)

    low: dict[tuple[int, int, int], bytes] = {}
    level = overview
    for z in range(top, MIN_ZOOM - 1, -1):
        low |= {(z, x, y): encode_png(part) for (x, y), part in level.items()}
        parents: dict[tuple[int, int], np.ndarray] = {}
        for (x, y), part in level.items():
            canvas = parents.setdefault((x // 2, y // 2), np.zeros((2 * TILE, 2 * TILE), np.uint8))
            r, c = (y % 2) * TILE, (x % 2) * TILE
            canvas[r : r + TILE, c : c + TILE] = part
        level = {key: shrink(canvas) for key, canvas in parents.items()}
    write_pmtiles(target / "overview.pmtiles", low, metadata)
    overview_entry = _file_entry(target / "overview.pmtiles")
    if overview_entry["bytes"] > MAX_FILE_BYTES:
        raise ValueError(f"{spec.id}: the overview file passes {MAX_FILE_BYTES} bytes")

    total = float(areas[1:].sum())
    summary: dict[str, Any] = {}
    if spec.classes is not None:
        summary["area_share_pct"] = {
            slug: round(100 * float(areas[v]) / total, 2) for v, (slug, _) in spec.classes.items()
        }
    else:
        assert spec.lo is not None and spec.hi is not None
        codes = np.arange(1, 256)
        summary["mean"] = round(
            float((decode_values(codes, spec.lo, spec.hi) * areas[1:]).sum() / total), 3
        )
        summary["share_at_top_pct"] = round(100 * float(areas[255]) / total, 3)
    result = {
        "id": spec.id,
        "dataset_id": spec.dataset,
        "title": spec.title,
        "year": spec.year,
        "pixel_m": spec.pixel_m,
        "kind": spec.kind,
        "note": spec.note,
        "min_zoom": MIN_ZOOM,
        "max_zoom": spec.max_zoom,
        "region_min_zoom": REGION_MIN_ZOOM,
        "classes": [
            {"value": value, "slug": slug, "label": label, "color": spec.colors[slug]}
            for value, (slug, label) in (spec.classes or {}).items()
        ],
        "scale": None
        if classes
        else {"lo": spec.lo, "hi": spec.hi, "unit": spec.unit, "colors": spec.ramp},
        "indicators": spec.indicators,
        "locator": spec.locator,
        "snapshot_sha256": digest(files),
        "files": [
            {"name": f.path.name, "sha256": f.sha256, "url": f.url, "retrieved_at": f.retrieved_at}
            for f in files
        ],
        "overview": overview_entry,
        "regions": regions,
        "qa": {
            "pixels_checked": checked,
            "pixels_equal_to_source": equal,
            **summary,
            "bytes_total": overview_entry["bytes"] + sum(r["bytes"] for r in regions),
            "largest_file_bytes": max([overview_entry["bytes"], *(r["bytes"] for r in regions)]),
        },
    }
    (target / "tileset.json").write_text(json.dumps(result, indent=1) + "\n")
    return result
