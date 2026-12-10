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
from dataclasses import dataclass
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
from rasterio.warp import Resampling, reproject, transform_bounds

from slf.spatial.build import Held, digest, held_files
from slf.spatial.layers import WORLDCOVER_CLASSES

TILE = 256
MERCATOR = 20037508.342789244  # half the width of EPSG:3857 in metres
MIN_ZOOM = 6
MAX_ZOOM = 14  # about 9.5 m per pixel at 7° N
REGION_MIN_ZOOM = 12  # region files hold this zoom and closer
REGION_ZOOM = 9  # one region is one tile of this zoom, about 75 km across
MAX_FILE_BYTES = 25 * 1024 * 1024  # Cloudflare's free-plan limit per file

# The ESA WorldCover v200 legend colours.
WORLDCOVER_COLORS = {
    "tree": "#006400",
    "shrubland": "#ffbb22",
    "grassland": "#ffff4c",
    "cropland": "#f096ff",
    "built_up": "#fa0000",
    "bare": "#b4b4b4",
    "water": "#0064c8",
    "wetland": "#0096a0",
    "mangrove": "#00cf75",
}


@dataclass(frozen=True)
class TilesetSpec:
    id: str
    source: str
    dataset: str
    title: str
    year: str
    pixel_m: int
    classes: dict[int, tuple[str, str]]  # value -> (slug, label)
    colors: dict[str, str]
    #: indicator id -> the class slugs it is about
    indicators: dict[str, list[str]]
    locator: str


def _worldcover_indicators() -> dict[str, list[str]]:
    slugs = [slug for slug, _ in WORLDCOVER_CLASSES.values()]
    out = {f"land_cover_{slug}_{kind}": [slug] for slug in slugs for kind in ("share", "area")}
    out["land_cover_mapped_area"] = slugs
    return out


TILESETS: dict[str, TilesetSpec] = {
    "esa-worldcover-2021": TilesetSpec(
        id="esa-worldcover-2021",
        source="esa",
        dataset="esa-worldcover-2021",
        title="ESA WorldCover 2021 v200 land cover",
        year="2021",
        pixel_m=10,
        classes=WORLDCOVER_CLASSES,
        colors=WORLDCOVER_COLORS,
        indicators=_worldcover_indicators(),
        locator="ESA WorldCover 2021 v200 map, band 1 (class value), nearest source pixel",
    ),
}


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


def render_region(files: list[Held], country: Any, z: int, x: int, y: int) -> np.ndarray:
    """The source classes of one region at MAX_ZOOM, 0 outside Sri Lanka."""
    size = TILE * 2 ** (MAX_ZOOM - z)
    bounds = tile_bounds(z, x, y)
    transform = from_bounds(*bounds, size, size)
    array = np.zeros((size, size), dtype=np.uint8)
    west, south, east, north = transform_bounds("EPSG:3857", "EPSG:4326", *bounds)
    for held in files:
        with rasterio.open(held.path) as source:
            b = source.bounds
            if b.left >= east or b.right <= west or b.bottom >= north or b.top <= south:
                continue
            reproject(
                rasterio.band(source, 1),
                array,
                src_nodata=0,
                dst_transform=transform,
                dst_crs="EPSG:3857",
                resampling=Resampling.nearest,
                init_dest_nodata=False,
            )
    outside = geometry_mask([country], out_shape=array.shape, transform=transform)
    array[outside] = 0
    return array


def check_pixels(
    files: list[Held],
    z: int,
    x: int,
    y: int,
    array: np.ndarray,
    count: int,
    rng: np.random.Generator,
) -> tuple[int, int]:
    """Compare rendered pixels with the source value at each pixel centre: (checked, equal)."""
    rows, cols = np.nonzero(array)
    if not len(rows):
        return 0, 0
    pick = rng.choice(len(rows), size=min(count, len(rows)), replace=False)
    west, _, east, north = tile_bounds(z, x, y)
    step = (east - west) / array.shape[1]
    mx = west + (cols[pick] + 0.5) * step
    my = north - (rows[pick] + 0.5) * step
    lon = np.degrees(mx / 6378137.0)
    lat = np.degrees(2 * np.arctan(np.exp(my / 6378137.0)) - math.pi / 2)
    found = np.zeros(len(pick), dtype=np.uint8)
    for held in files:
        with rasterio.open(held.path) as source:
            b = source.bounds
            inside = (lon >= b.left) & (lon < b.right) & (lat > b.bottom) & (lat <= b.top)
            if inside.any():
                points = list(zip(lon[inside], lat[inside], strict=True))
                found[inside] = [value[0] for value in source.sample(points)]
    return len(pick), int((found == array[rows[pick], cols[pick]]).sum())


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
    target = out_dir / spec.id
    target.mkdir(parents=True, exist_ok=True)
    for stale in target.glob("*.pmtiles"):
        stale.unlink()
    metadata = {"dataset_id": spec.dataset, "snapshot_sha256": digest(files)}
    rng = np.random.default_rng(0)
    regions: list[dict[str, Any]] = []
    overview: dict[tuple[int, int], np.ndarray] = {}  # tiles of the finest overview zoom
    top = REGION_MIN_ZOOM - 1
    areas: dict[int, float] = {}
    checked = equal = 0
    wanted = only_regions or [
        (x, y)
        for x, y in tile_range(REGION_ZOOM, country.bounds)
        if country.intersects(shapely.box(*tile_bounds(REGION_ZOOM, x, y)))
    ]
    for x, y in wanted:
        array = render_region(files, country, REGION_ZOOM, x, y)
        if not array.any():
            continue
        n, same = check_pixels(files, REGION_ZOOM, x, y, array, 500, rng)
        checked, equal = checked + n, equal + same
        # Ground area per class: a mercator pixel's ground area shrinks with cos² of latitude.
        west, _, east, north = tile_bounds(REGION_ZOOM, x, y)
        step = (east - west) / array.shape[1]
        my = north - (np.arange(array.shape[0]) + 0.5) * step
        weight = (step / np.cosh(my / 6378137.0)) ** 2
        for value in spec.classes:
            areas[value] = areas.get(value, 0.0) + float(
                ((array == value).sum(axis=1) * weight).sum()
            )
        tiles: dict[tuple[int, int, int], bytes] = {}
        for z in range(MAX_ZOOM, top - 1, -1):
            x0, y0 = x << (z - REGION_ZOOM), y << (z - REGION_ZOOM)
            if z >= REGION_MIN_ZOOM:
                tiles |= split_tiles(array, z, x0, y0)
                array = majority_downsample(array)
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
        level = {key: majority_downsample(canvas) for key, canvas in parents.items()}
    write_pmtiles(target / "overview.pmtiles", low, metadata)
    overview_entry = _file_entry(target / "overview.pmtiles")
    if overview_entry["bytes"] > MAX_FILE_BYTES:
        raise ValueError(f"{spec.id}: the overview file passes {MAX_FILE_BYTES} bytes")

    total = sum(areas.values())
    result = {
        "id": spec.id,
        "dataset_id": spec.dataset,
        "title": spec.title,
        "year": spec.year,
        "pixel_m": spec.pixel_m,
        "min_zoom": MIN_ZOOM,
        "max_zoom": MAX_ZOOM,
        "region_min_zoom": REGION_MIN_ZOOM,
        "classes": [
            {"value": value, "slug": slug, "label": label, "color": spec.colors[slug]}
            for value, (slug, label) in spec.classes.items()
        ],
        "indicators": spec.indicators,
        "locator": spec.locator,
        "snapshot_sha256": digest(files),
        "files": [
            {
                "name": f.path.name,
                "sha256": f.sha256,
                "url": f.url,
                "retrieved_at": f.retrieved_at,
            }
            for f in files
        ],
        "overview": overview_entry,
        "regions": regions,
        "qa": {
            "pixels_checked": checked,
            "pixels_equal_to_source": equal,
            "area_km2": {spec.classes[v][0]: round(a / 1e6, 1) for v, a in sorted(areas.items())},
            "area_share_pct": {
                spec.classes[v][0]: round(100 * a / total, 2) for v, a in sorted(areas.items())
            },
            "bytes_total": overview_entry["bytes"] + sum(r["bytes"] for r in regions),
            "largest_file_bytes": max([overview_entry["bytes"], *(r["bytes"] for r in regions)]),
        },
    }
    (target / "tileset.json").write_text(json.dumps(result, indent=1) + "\n")
    return result
