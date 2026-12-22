"""Which held rasters become map tilesets, and how each source pixel becomes a tile value.

Every definition follows the one used for the per-GN figures (`slf.spatial.build`), so the
pixels on the map are the pixels behind the numbers.
"""

from __future__ import annotations

import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from slf.spatial.build import Held, gmw_tile_box, io_tile
from slf.spatial.layers import IO_CLASSES, SMOD_GROUPS, WORLDCOVER_CLASSES

#: (arrays of one co-registered group, their affine transform, their CRS) -> class codes
#: (uint8, 0 = no data) or physical values (float32, NaN = no data).
Convert = Callable[[list[np.ndarray], Any, Any], np.ndarray]

MODELLED = "a modelled classification of satellite images, not a survey"


@dataclass(frozen=True)
class TilesetSpec:
    id: str
    source: str
    dataset: str
    title: str
    year: str
    pixel_m: int
    #: indicator id -> the class slugs it is about (empty for value layers)
    indicators: dict[str, list[str]]
    locator: str
    #: held files -> groups of raster URIs; the rasters of one group share a grid
    uris: Callable[[list[Held]], list[list[str]]]
    convert: Convert
    note: str = MODELLED
    max_zoom: int = 14
    classes: dict[int, tuple[str, str]] | None = None  # value -> (slug, label)
    colors: dict[str, str] = field(default_factory=dict)
    # value layers: the range spread over the tile values (None: 1st to 99th percentile)
    lo: float | None = None
    hi: float | None = None
    unit: str = ""
    ramp: list[str] = field(default_factory=list)
    halo: int = 0  # source pixels needed around a window (slope)
    #: resample by averaging the source file directly (source much finer than the tiles);
    #: the value is the source no-data code
    average_nodata: int | None = None

    @property
    def kind(self) -> str:
        return "classes" if self.classes is not None else "values"


def _plain(held: list[Held]) -> list[list[str]]:
    return [[str(f.path)] for f in held]


def _zip_tif(held: Held, ending: str = ".tif") -> str:
    with zipfile.ZipFile(held.path) as archive:
        name = next(n for n in archive.namelist() if n.endswith(ending))
    return f"zip://{held.path}!{name}"


def _zips(token: str) -> Callable[[list[Held]], list[list[str]]]:
    return lambda held: [[_zip_tif(f)] for f in held if token in f.path.name]


def _lut(mapping: dict[int, int]) -> Convert:
    table = np.zeros(65536, dtype=np.uint8)
    for value, code in mapping.items():
        table[value] = code
    return lambda arrays, _t, _c: table[np.clip(arrays[0], 0, 65535).astype(np.uint16)]


def _same(codes: dict[int, tuple[str, str]]) -> Convert:
    return _lut({value: value for value in codes})


def _values(valid: Callable[[np.ndarray], np.ndarray], scale: float = 1.0) -> Convert:
    def convert(arrays: list[np.ndarray], _t: Any, _c: Any) -> np.ndarray:
        a = arrays[0].astype(np.float32)
        return np.where(valid(a), a * scale, np.nan).astype(np.float32)

    return convert


def slope_degrees(dem: np.ndarray, transform: Any) -> np.ndarray:
    """Slope of a geographic elevation raster, as `zonal.Terrain` computes it."""
    a, e2 = 6378137.0, 0.00669437999014
    lats = np.radians(transform.f + transform.e * (np.arange(dem.shape[0]) + 0.5))
    dy = np.radians(-transform.e) * a * (1 - e2) / (1 - e2 * np.sin(lats) ** 2) ** 1.5
    dx = np.radians(transform.a) * a * np.cos(lats) / np.sqrt(1 - e2 * np.sin(lats) ** 2)
    gy, gx = np.gradient(dem.astype(np.float64))
    return np.degrees(np.arctan(np.hypot(gx / dx[:, None], gy / dy[:, None]))).astype(np.float32)


def _slope(arrays: list[np.ndarray], transform: Any, _c: Any) -> np.ndarray:
    return slope_degrees(arrays[0], transform)


def _steep(arrays: list[np.ndarray], transform: Any, _c: Any) -> np.ndarray:
    return np.where(slope_degrees(arrays[0], transform) > 15.0, 1, 2).astype(np.uint8)


def _hansen_pairs(held: list[Held]) -> list[list[str]]:
    by_tile: dict[str, dict[str, str]] = {}
    for f in held:
        parts = f.path.stem.split("_")
        by_tile.setdefault("_".join(parts[-2:]), {})[parts[-3]] = str(f.path)
    return [[p["treecover2000"], p["lossyear"]] for _, p in sorted(by_tile.items())]


def _hansen(arrays: list[np.ndarray], _t: Any, _c: Any) -> np.ndarray:
    cover, loss = arrays
    return np.where(cover >= 30, np.where(loss > 0, 1, 2), 3).astype(np.uint8)


def _gmw(held: list[Held]) -> list[list[str]]:
    zipped = next(f for f in held if f.path.name == "gmw_v3_2020_gtiff.zip")
    out = []
    with zipfile.ZipFile(zipped.path) as archive:
        for name in sorted(archive.namelist()):
            box = gmw_tile_box(name)
            if name.endswith(".tif") and box and box[2] > 79 and box[0] < 83 and box[1] < 10:
                out.append([f"zip://{zipped.path}!{name}"])
    return out


def _solar(tag: str) -> Callable[[list[Held]], list[list[str]]]:
    return lambda held: [
        [_zip_tif(next(f for f in held if f"World_{tag}_" in f.path.name), f"/{tag}.tif")]
    ]


def _shares(prefix: str, classes: dict[str, list[str]], kinds: tuple[str, ...]) -> dict:
    return {f"{prefix}{name}_{kind}": slugs for name, slugs in classes.items() for kind in kinds}


GREENS = ["#f7f4e0", "#c6dd8f", "#78b455", "#2f7d32", "#0b4a22"]
EARTH = ["#2b6a4d", "#9dbb62", "#e8d28a", "#b9794a", "#f4efe9"]
HEAT = ["#fdf0d5", "#f7c66a", "#e8833a", "#c0362c", "#6e1423"]

_WORLDCOVER_SLUGS = [slug for slug, _ in WORLDCOVER_CLASSES.values()]
_IO_SLUGS = [slug for slug, _ in IO_CLASSES.values()]


def _specs() -> list[TilesetSpec]:
    return [
        TilesetSpec(
            "esa-worldcover-2021",
            "esa",
            "esa-worldcover-2021",
            "ESA WorldCover 2021 v200 land cover",
            "2021",
            10,
            _shares("land_cover_", {s: [s] for s in _WORLDCOVER_SLUGS}, ("share", "area"))
            | {"land_cover_mapped_area": _WORLDCOVER_SLUGS},
            "ESA WorldCover 2021 v200 map, band 1 (class value), nearest source pixel",
            _plain,
            _same(WORLDCOVER_CLASSES),
            classes=WORLDCOVER_CLASSES,
            colors={
                "tree": "#006400",
                "shrubland": "#ffbb22",
                "grassland": "#ffff4c",
                "cropland": "#f096ff",
                "built_up": "#fa0000",
                "bare": "#b4b4b4",
                "water": "#0064c8",
                "wetland": "#0096a0",
                "mangrove": "#00cf75",
            },
        ),
        TilesetSpec(
            "io-lulc-annual-v02",
            "impact-observatory",
            "io-lulc-annual-v02",
            "Impact Observatory 10 m annual land cover v02",
            "2024",
            10,
            _shares("io_land_cover_", {s: [s] for s in _IO_SLUGS}, ("share", "area"))
            | {"io_land_cover_mapped_area": _IO_SLUGS},
            "Impact Observatory annual LULC v02, 2024 tiles, band 1 (class value)",
            lambda held: [
                [str(f.path)] for f in held if (io_tile(f.path.name) or (0, 0, 0, 0))[3] == 2024
            ],
            _same(IO_CLASSES),
            classes=IO_CLASSES,
            colors={
                "water": "#419bdf",
                "trees": "#397d49",
                "flooded_vegetation": "#7a87c6",
                "crops": "#e49635",
                "built": "#c4281b",
                "bare": "#a59b8f",
                "rangeland": "#e3e2c3",
            },
        ),
        TilesetSpec(
            "hansen-global-forest-change",
            "umd-glad",
            "hansen-global-forest-change",
            "Global Forest Change v1.12",
            "2000-2024",
            30,
            _shares("tree_cover_2000", {"": ["lost", "remaining"]}, ("share", "area"))
            | {
                "tree_cover_loss_total_share": ["lost"],
                "tree_cover_loss_total_area": ["lost"],
                "tree_cover_loss_area": ["lost"],
            },
            "Global Forest Change v1.12, treecover2000 (canopy >= 30%) with lossyear 2001-2024",
            _hansen_pairs,
            _hansen,
            note="a modelled reading of Landsat images; tree cover includes plantations",
            max_zoom=13,
            classes={
                1: ("lost", "Tree cover in 2000, lost since"),
                2: ("remaining", "Tree cover in 2000, no loss recorded"),
                3: ("other", "No tree cover in 2000"),
            },
            colors={"lost": "#d7301f", "remaining": "#2f7d32", "other": "#8c8c8c"},
        ),
        TilesetSpec(
            "jrc-global-surface-water",
            "jrc",
            "jrc-global-surface-water",
            "JRC Global Surface Water v1.4",
            "1984-2021",
            30,
            _shares("surface_water_ever", {"": ["permanent", "seasonal"]}, ("share", "area"))
            | _shares("surface_water_permanent", {"": ["permanent"]}, ("share", "area")),
            "JRC Global Surface Water v1.4 occurrence, band 1 (percent of observations with water)",
            _plain,
            _lut({0: 3} | {v: 2 for v in range(1, 75)} | {v: 1 for v in range(75, 101)}),
            note="seen from Landsat satellites, 1984 to 2021",
            max_zoom=13,
            classes={
                1: ("permanent", "Water in 75% of observations or more"),
                2: ("seasonal", "Water sometimes (1 to 74%)"),
                3: ("dry", "Never water"),
            },
            colors={"permanent": "#08306b", "seasonal": "#4aa3df", "dry": "#8c8c8c"},
        ),
        TilesetSpec(
            "copernicus-dem-elevation",
            "copernicus",
            "copernicus-dem-glo30",
            "Copernicus DEM GLO-30 elevation",
            "2011-2015",
            30,
            {"elevation_mean": [], "elevation_min": [], "elevation_max": []},
            "Copernicus DEM GLO-30, band 1 (metres above EGM2008)",
            _plain,
            _values(np.isfinite),
            note="a radar surface model: it includes treetops and buildings",
            max_zoom=13,
            lo=-10,
            hi=2530,
            unit="m",
            ramp=EARTH,
        ),
        TilesetSpec(
            "copernicus-dem-slope",
            "copernicus",
            "copernicus-dem-glo30",
            "Slope from Copernicus DEM GLO-30",
            "2011-2015",
            30,
            {"slope_mean": []},
            "Slope computed from Copernicus DEM GLO-30 on its own grid",
            _plain,
            _slope,
            note="computed from a radar surface model: treetops and buildings affect it",
            max_zoom=13,
            lo=0,
            hi=45,
            unit="°",
            ramp=HEAT,
            halo=2,
        ),
        TilesetSpec(
            "copernicus-dem-steep",
            "copernicus",
            "copernicus-dem-glo30",
            "Slopes over 15 degrees (Copernicus DEM GLO-30)",
            "2011-2015",
            30,
            {"steep_land_share": ["steep"], "steep_land_area": ["steep"]},
            "Slope over 15 degrees, computed from Copernicus DEM GLO-30 on its own grid",
            _plain,
            _steep,
            note="computed from a radar surface model: treetops and buildings affect it",
            max_zoom=13,
            classes={1: ("steep", "Slope over 15°"), 2: ("gentle", "15° or less")},
            colors={"steep": "#c0362c", "gentle": "#8c8c8c"},
            halo=2,
        ),
        TilesetSpec(
            "ghsl-built-up",
            "ghsl",
            "ghsl-built-up",
            "GHS-BUILT-S R2023A built-up surface",
            "2020",
            100,
            {"built_up_surface_share": [], "built_up_surface_area": []},
            "GHS-BUILT-S R2023A 2020, 100 m cells (square metres built, shown as percent of cell)",
            _zips("_E2020_"),
            _values(lambda a: a <= 10_000, scale=0.01),
            note="a modelled estimate of building surface in each 100 m cell",
            max_zoom=11,
            lo=0,
            hi=60,
            unit="%",
            ramp=HEAT,
        ),
        TilesetSpec(
            "ghsl-building-height",
            "ghsl",
            "ghsl-building-height",
            "GHS-BUILT-H R2023A building height",
            "2018",
            100,
            {"building_height_mean": [], "building_height_area": []},
            "GHS-BUILT-H R2023A 2018, 100 m cells (average net building height, metres)",
            _zips("_ANBH_"),
            _values(lambda a: a > 0),
            note="a modelled estimate per 100 m cell, not a surveyed height",
            max_zoom=11,
            lo=0,
            hi=20,
            unit="m",
            ramp=HEAT,
        ),
        TilesetSpec(
            "ghsl-settlement-model",
            "ghsl",
            "ghsl-settlement-model",
            "GHS-SMOD R2023A degree of urbanisation",
            "2020",
            1000,
            {
                "settlement_urban_share": ["urban_centre", "urban_cluster"],
                "settlement_urban_area": ["urban_centre", "urban_cluster"],
                "settlement_urban_centre_share": ["urban_centre"],
                "settlement_urban_centre_area": ["urban_centre"],
            },
            "GHS-SMOD R2023A 2020, 1 km cells (Degree of Urbanisation level 2 class)",
            _zips("_E2020_"),
            _lut(
                {
                    v: {"urban_centre": 1, "urban_cluster": 2, "rural": 3, "water": 4}[g]
                    for v, g in SMOD_GROUPS.items()
                }
            ),
            note="a model's grouping of 1 km cells by population and building density",
            max_zoom=11,
            classes={
                1: ("urban_centre", "Urban centre"),
                2: ("urban_cluster", "Urban cluster"),
                3: ("rural", "Rural"),
                4: ("water", "Water"),
            },
            colors={
                "urban_centre": "#c0362c",
                "urban_cluster": "#e8a33a",
                "rural": "#78b455",
                "water": "#4aa3df",
            },
        ),
        TilesetSpec(
            "wsf-evolution",
            "dlr",
            "wsf-evolution",
            "DLR World Settlement Footprint Evolution v1",
            "1985-2015",
            30,
            {"wsf_settlement_share": ["settled"], "wsf_settlement_area": ["settled"]},
            "WSF Evolution v1, band 1 (year first detected as settlement); settled by 2015",
            _plain,
            lambda arrays, _t, _c: np.where(arrays[0] >= 1985, 1, 2).astype(np.uint8),
            max_zoom=13,
            classes={1: ("settled", "Settled by 2015"), 2: ("not_settled", "Not detected")},
            colors={"settled": "#c0362c", "not_settled": "#8c8c8c"},
        ),
        TilesetSpec(
            "global-mangrove-watch",
            "gmw",
            "global-mangrove-watch",
            "Global Mangrove Watch v3.0",
            "2020",
            25,
            {"mangrove_extent_area": ["mangrove"]},
            "Global Mangrove Watch v3.0 extent 2020, 1 degree tiles (1 = mangrove)",
            _gmw,
            _lut({1: 1}),
            max_zoom=13,
            classes={1: ("mangrove", "Mangrove")},
            colors={"mangrove": "#00cf75"},
        ),
        TilesetSpec(
            "meta-wri-canopy-height-v2",
            "meta-wri",
            "meta-wri-canopy-height-v2",
            "Meta/WRI canopy height v2",
            "unstated imagery years",
            10,
            {"canopy_height_mean": []},
            "Meta/WRI canopy height v2, about 1.2 m pixels averaged to about 10 m (metres)",
            lambda held: [[str(f.path)] for f in held if f.path.suffix == ".tif"],
            _values(lambda a: a < 255),
            note="mean vegetation height per 10 m pixel, a machine-learning estimate "
            "(source pixels about 1.2 m)",
            lo=0,
            hi=30,
            unit="m",
            ramp=GREENS,
            average_nodata=255,
        ),
        TilesetSpec(
            "ctrees-aboveground-biomass",
            "ctrees",
            "ctrees-aboveground-biomass",
            "CTrees above-ground biomass 2025",
            "2025",
            100,
            {"biomass_agb_mean": [], "biomass_agb_total": []},
            "CTrees above-ground live biomass 2025, 100 m (stored times 10), Mg per hectare",
            _plain,
            _values(lambda a: a >= 0, scale=0.1),
            note="modelled from lidar, radar and optical satellite data",
            max_zoom=11,
            lo=0,
            unit="Mg/ha",
            ramp=GREENS,
        ),
        TilesetSpec(
            "global-solar-atlas-pvout",
            "global-solar-atlas",
            "global-solar-atlas-world",
            "Global Solar Atlas 2.0 solar PV potential",
            "long-term average",
            1000,
            {"solar_pv_potential_mean": []},
            "Global Solar Atlas 2.0 PVOUT, 30 arc-second cells (kWh per kWp per day)",
            _solar("PVOUT"),
            _values(np.isfinite),
            note="a model of long-term average sunshine and temperature",
            max_zoom=11,
            unit="kWh/kWp a day",
            ramp=HEAT,
        ),
        TilesetSpec(
            "global-solar-atlas-temperature",
            "global-solar-atlas",
            "global-solar-atlas-world",
            "Global Solar Atlas 2.0 air temperature",
            "long-term average",
            1000,
            {"air_temperature_mean": []},
            "Global Solar Atlas 2.0 TEMP, 30 arc-second cells (degrees Celsius)",
            _solar("TEMP"),
            _values(np.isfinite),
            note="modelled long-term average air temperature",
            max_zoom=11,
            unit="°C",
            ramp=HEAT,
        ),
    ]


TILESETS: dict[str, TilesetSpec] = {spec.id: spec for spec in _specs()}
__all__ = ["TILESETS", "TilesetSpec"]
