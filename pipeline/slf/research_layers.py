# ruff: noqa: E501
"""Research map layers and tables from the December 2026 scan (private build).

Snapshots come from ``slf.research_layers_sources``. Rasters and polygons are summed over GN divisions
with the landscape engine (``slf.spatial``) and rolled up the spine. Model output is labelled
``modelled_estimate`` and is taken only at the level its inputs support: DS values that the authors
downscaled from provinces or districts are not ingested. Damaged buildings are counted by place and
never listed. Method and limits: ``docs/methods/research-layers.md``.
"""

from __future__ import annotations

import csv
import json
import zipfile
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_bounds
from rasterio.warp import transform_bounds

from slf.spatial import zonal
from slf.spatial.build import Emitter, Held, Hierarchy, Layer, check_frame, held_files, load_zones
from slf.spatial.layers import IndicatorSpec, indicator_yaml

METHOD = "docs/methods/research-layers.md"
METRIC = "EPSG:5235"
SRI_LANKA = (79.5, 5.8, 82.0, 9.95)
WETLAND_YEARS = (2000, 2005, 2010, 2015, 2020, 2022)
# Pixel codes in the order the deposit lists the classes; 0 is land, 255 is outside the map.
WETLAND_CLASSES = {
    180: "permanent_water",
    181: "swamp",
    182: "marsh",
    183: "flooded_flat",
    184: "saline",
    185: "mangrove",
    186: "salt_marsh",
    187: "tidal_flat",
}
RICE_MIN_CORRELATION = 0.3
LINK_SHAPE = (199, 113)
LINK_MIN_SHARE = 0.95
MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)  # fmt: skip


def _spec(
    id_: str,
    name: str,
    dataset: str,
    kind: str,
    unit: str,
    decimals: int,
    definition: str,
    **kw: Any,
) -> IndicatorSpec:
    kw = {"distribution": "downloads_only", **kw}
    if kind in ("mean", "ratio", "currency"):
        kw.setdefault("aggregation", "none")
    return IndicatorSpec(id_, name, dataset, kind, unit, decimals, definition, **kw)


_SPECS = [
    _spec("coconut_area", "Closed-canopy coconut palm", "coconut-palm-2020", "count", "hectares", 1,
          "Land classed as closed-canopy coconut palm in 2020 on a 20 m satellite map. Sparse palms and mixed home gardens are missed, so it is lower than the area under coconut."),
    _spec("wetland_area", "Wetland area by type", "wetlands-gwl-fcs30", "count", "hectares", 1,
          "Area of each wetland type on a 30 m satellite map (permanent water, swamp, marsh, flooded flat, saline, mangrove, salt marsh, tidal flat). Paddy fields may be read as wetland."),
    _spec("tidal_flat_area", "Tidal flat area", "tidal-flats-gtf30", "count", "hectares", 1,
          "Tidal flat on a 30 m satellite map, inside the place boundary only. Flats seaward of the boundary are not counted."),
    _spec("rainfall_erosivity", "Rainfall erosivity", "rainfall-erosivity-gloreda", "mean", "MJ mm per ha per h", 0,
          "Erosive force of rain (R-factor), mean over the place, by month and for the year. Interpolated worldwide from station records."),
    _spec("rainfall_phone_links", "Monthly rainfall from phone links", "rainfall-phone-links", "mean", "mm", 0,
          "Rain in the month, mean over the place, worked out from the weakening of signals between mobile-phone masts."),
    _spec("soil_depth", "Soil depth", "soil-depth", "mean", "source units (probably cm)", 1,
          "Modelled soil depth, mean over the place, from two methods (kriging, random forest). The deposit does not state the unit.", topic=("landscape", "soil")),
    _spec("soil_depth_kriging_sd", "Soil depth, kriging standard deviation", "soil-depth", "mean", "source units (probably cm)", 1,
          "Square root of the kriging variance of the soil depth map, mean over the place.", topic=("landscape", "soil")),
    _spec("rice_yield_modelled", "Rice yield (modelled from satellites)", "rice-yield-1km", "mean", "tonnes per hectare", 2,
          "Modelled rice yield, mean of the 1 km cells with a harvest in the calendar year, by satellite. Not the official yield.", topic=("agriculture",), universe="paddy_fields"),
    _spec("pm25_modelled", "Fine particles in air, PM2.5 (modelled)", "pm25-western-province", "mean", "micrograms per cubic metre", 1,
          "Modelled PM2.5 in 2025, mean over the place, Western Province only. Trained on five ground stations.", topic=("environment",), universe="ambient_air", higher_is="worse"),
    _spec("dams_listed", "Dams listed", "global-dam-tracker", "count", "dams", 0,
          "Dams listed in the Global Dam Tracker with a location inside the place. Mostly large dams; village tanks are not covered.", topic=("water",), universe="mapped_features"),
    _spec("human_water_bodies", "Human-regulated water bodies", "human-water-bodies", "count", "water bodies", 0,
          "Reservoirs and tanks found by satellite, counted where their centre lies.", topic=("water",), universe="mapped_features"),
    _spec("human_water_body_area", "Area of human-regulated water bodies", "human-water-bodies", "count", "hectares", 1,
          "Greatest extent of human-regulated water bodies inside the place.", topic=("water",)),
    _spec("mineral_sites_listed", "Mineral sites listed", "mineral-industries-indopacific", "count", "sites", 0,
          "Mines, plants, development projects and exploration sites in the USGS compilation, by kind.", topic=("economy",), universe="mapped_features"),
    _spec("ditwah_flood_mapped_area", "Area examined for flooding (Copernicus)", "emsr851-ditwah", "count", "hectares", 1,
          "Area inside the Copernicus map frames for Cyclone Ditwah that was analysed. Places outside the frames have no value.", topic=("hazard",)),
    _spec("ditwah_flood_area", "Flooded area seen (Copernicus)", "emsr851-ditwah", "count", "hectares", 1,
          "Area seen flooded, or with flood traces, in any Copernicus image after Cyclone Ditwah. Covers the examined area only, and the flood peak may have passed.", topic=("hazard",), higher_is="worse"),
    _spec("ditwah_buildings_affected", "Buildings marked as affected (Copernicus)", "emsr851-ditwah", "count", "buildings", 0,
          "Buildings Copernicus marked as destroyed, damaged or possibly damaged after Cyclone Ditwah, by grade. From images, not field survey; examined areas only.", topic=("hazard",), universe="mapped_features", higher_is="worse"),
    _spec("net_migration_modelled", "Net migration (modelled)", "net-migration-2000-2019", "ratio", "persons per 1,000 people", 1,
          "Modelled net migration in the year: population change not explained by births and deaths, which are themselves partly estimated.", topic=("population",), universe="population"),
    _spec("gdp_per_capita_ppp_modelled", "GDP per person, PPP (gap-filled)", "gdp-per-capita-downscaled", "currency", "2021 international dollars per person", 0,
          "Provincial GDP per person at purchasing power parity, partly interpolated between reported years.", topic=("economy",), universe="gross_regional_product"),
    _spec("gdp_per_capita_gsm", "GDP per person (machine-learning estimate)", "gsm-gdp", "currency", "2015 US dollars per person", 0,
          "Provincial GDP per person predicted by a model from night lights, building volume, land cover and other data.", topic=("economy",), universe="gross_regional_product"),
    _spec("ceylon_population_estimate", "Population of Ceylon (historical estimate)", "ceylon-population-1800-1938", "count", "thousand persons", 0,
          "Yearly population of the island, 1800 to 1938, as revised by Federico and Tena-Junguito. Higher than the colonial counts by design.", topic=("population",), universe="population"),
    _spec("ceylon_imports", "Imports of Ceylon", "ceylon-trade-1825-1938", "currency", "million US dollars", 2,
          "Yearly imports, 1825 to 1938, at current prices or 1913 prices.", topic=("economy",), universe="merchandise_trade"),
    _spec("ceylon_exports", "Exports of Ceylon", "ceylon-trade-1825-1938", "currency", "million US dollars", 2,
          "Yearly exports, 1825 to 1938, at current prices or 1913 prices.", topic=("economy",), universe="merchandise_trade"),
]  # fmt: skip
MODEL_ONLY = frozenset(
    {
        "rainfall-phone-links",
        "soil-depth",
        "rice-yield-1km",
        "pm25-western-province",
        "net-migration-2000-2019",
        "gdp-per-capita-downscaled",
        "gsm-gdp",
    }
)  # never the preferred figure for a place
SPECS = {s.id: s for s in _SPECS}


@dataclass
class Out:
    dataset: str
    frame: pd.DataFrame
    notes: list[str] = field(default_factory=list)
    checks: list[tuple[str, bool, str]] = field(default_factory=list)


@dataclass
class Context:
    roots: list[Path]
    catalog: Path
    zones: zonal.Zones
    hierarchy: Hierarchy
    held_dir: Path
    out_dir: Path

    def files(self, source: str, dataset: str) -> dict[str, Held]:
        found = {h.path.name: h for h in held_files(self.roots, source, dataset)}
        if not found:
            raise FileNotFoundError(f"no snapshots of {source}/{dataset}")
        return found

    def emitter(self, ids: list[str] | None = None) -> Emitter:
        h = self.hierarchy if ids is None else Hierarchy(ids, {}, {})
        return Emitter(h, specs=SPECS)

    def gn(self) -> gpd.GeoDataFrame:
        return gpd.GeoDataFrame(self.zones.frame[["geography_id", "geometry"]]).to_crs(METRIC)


class Band:
    """One band of a multi-band raster, for ``zonal.walk`` (which reads band 1)."""

    def __init__(self, dataset: Any, band: int, crs: Any = None) -> None:
        self._dataset, self._band = dataset, band
        self.crs = crs or dataset.crs

    def __getattr__(self, name: str) -> Any:
        return getattr(self._dataset, name)

    def read(self, _: int, window: Any = None) -> np.ndarray:
        return self._dataset.read(self._band, window=window)


def _year(period: int | str) -> dict[str, Any]:
    return {"period": str(period), "start": f"{period}-01-01", "end": f"{period}-12-31"}


def _covers_sri_lanka(dataset: Any) -> bool:
    w, s, e, n = transform_bounds(dataset.crs, "EPSG:4326", *dataset.bounds)
    return w < SRI_LANKA[2] and e > SRI_LANKA[0] and s < SRI_LANKA[3] and n > SRI_LANKA[1]


def _mean(ctx: Context, reducer: zonal.Moments) -> np.ndarray:
    total, area = ctx.hierarchy.total(reducer.weighted[1:]), ctx.hierarchy.total(reducer.area[1:])
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(area > 0, total / area, np.nan)


def _national(ctx: Context, values: np.ndarray) -> float:
    return float(values[ctx.hierarchy.ids.index("LK")])


# --- Rasters --------------------------------------------------------------------------------


def coconut(ctx: Context) -> Out:
    held = ctx.files("zenodo", "coconut-palm-2020")["GlobalCoconutLayer_2020_v1-2.zip"]
    reducer = zonal.ClassAreas(len(ctx.zones), np.arange(256).clip(0, 2), 3)
    tiles = []
    for name in sorted(zipfile.ZipFile(held.path).namelist()):
        if name.endswith(".tif"):
            with rasterio.open(f"zip://{held.path}!{name}") as d:
                if _covers_sri_lanka(d):
                    zonal.walk([d], ctx.zones, reducer)
                    tiles.append(name)
    table = reducer.table()
    total = ctx.hierarchy.total(table[:, 1] / 1e4)
    mapped = ctx.hierarchy.total(table.sum(axis=1) / 1e4)
    layer = Layer(
        "coconut-palm-2020",
        [held],
        "grid-20m",
        f"{held.path.name}, tiles {', '.join(tiles)}, class 1",
    )
    em = ctx.emitter()
    em.add(layer, "coconut_area", total, **_year(2020), time_support="snapshot")
    return Out(
        layer.dataset,
        em.frames[0],
        [f"Coconut in Sri Lanka: {_national(ctx, total):,.0f} ha of {_national(ctx, mapped):,.0f} ha mapped, from {len(tiles)} tiles.",
         "Not compared with official coconut areas: no such table is held. The authors map closed canopy only, so expect a lower figure than the area under coconut."],
        [("only classes 0 and 1 appear", float(table[:, 2].sum()) == 0, "other codes: none" if not table[:, 2].sum() else "other codes found")],
    )  # fmt: skip


def wetlands(ctx: Context) -> Out:
    files = ctx.files("zenodo", "wetlands-gwl-fcs30")
    lut = np.full(256, len(WETLAND_CLASSES) + 2, dtype=np.int64)  # last class: unexpected codes
    lut[0], lut[255] = 0, len(WETLAND_CLASSES) + 1
    for i, code in enumerate(WETLAND_CLASSES, start=1):
        lut[code] = i
    em, notes, odd = ctx.emitter(), [], 0.0
    for year in WETLAND_YEARS:
        chosen = [files[f"GWL_FCS30D_{year}Maps_{t}.tif"] for t in ("E75N10", "E80N10")]
        reducer = zonal.ClassAreas(len(ctx.zones), lut, len(WETLAND_CLASSES) + 3)
        for h in chosen:
            with rasterio.open(h.path) as d:
                zonal.walk([d], ctx.zones, reducer)
        table = reducer.table() / 1e4
        odd += float(table[:, -1].sum())
        layer = Layer(
            "wetlands-gwl-fcs30",
            chosen,
            "grid-30m",
            f"GWL_FCS30D_{year}Maps_E75N10.tif and _E80N10.tif, band 1",
        )
        totals = {}
        for i, name in enumerate(WETLAND_CLASSES.values(), start=1):
            values = ctx.hierarchy.total(table[:, i])
            totals[name] = _national(ctx, values)
            em.add(
                layer,
                "wetland_area",
                values,
                **_year(year),
                time_support="interval_mean",
                breakdown={"wetland_type": name},
            )
        notes.append(
            f"{year}, ha: "
            + ", ".join(f"{k} {v:,.0f}" for k, v in totals.items())
            + f"; code 255 {table[:, -2].sum():,.0f}"
        )
    notes.append(
        f"Years held but not built: every year 2000-2022 is snapshotted; {len(WETLAND_YEARS)} are built to keep the table small."
    )
    return Out(
        "wetlands-gwl-fcs30",
        pd.concat(em.frames),
        notes,
        [("no unexpected class codes", odd == 0, f"{odd:,.1f} ha")],
    )


def tidal_flats(ctx: Context) -> Out:
    held = list(ctx.files("zenodo", "tidal-flats-gtf30").values())
    layer = Layer(
        "tidal-flats-gtf30", held, "grid-30m", "two 5-degree tiles, one band per year from 2000"
    )
    em, notes = ctx.emitter(), []
    for year in WETLAND_YEARS:
        reducer = zonal.ClassAreas(len(ctx.zones), np.arange(256).clip(0, 2), 3)
        for h in held:
            with rasterio.open(h.path) as d:
                if d.count != 23:
                    raise ValueError(f"{h.path.name}: {d.count} bands, expected 23")
                zonal.walk([Band(d, year - 1999)], ctx.zones, reducer)  # type: ignore[list-item]
        values = ctx.hierarchy.total(reducer.table()[:, 1] / 1e4)
        notes.append(f"{year}: {_national(ctx, values):,.0f} ha inside GN boundaries")
        em.add(
            layer,
            "tidal_flat_area",
            values,
            **_year(year),
            time_support="interval_mean",
            locator=f"{layer.locator}: band {year - 1999}",
        )
    return Out(layer.dataset, pd.concat(em.frames), notes)


def erosivity(ctx: Context) -> Out:
    files = ctx.files("zenodo", "rainfall-erosivity-gloreda")
    em, monthly = ctx.emitter(), []
    chosen = [files[f"Rfactor_{m}.tif"] for m in MONTHS]
    layer = Layer(
        "rainfall-erosivity-gloreda", chosen, "grid-1km", "GloREDa.zip, Rfactor_<month>.tif"
    )
    when: dict[str, Any] = {"period": "2023", "start": "2023-01-01", "end": "2023-12-31"}
    for i, h in enumerate(chosen, start=1):
        reducer = zonal.Moments(
            len(ctx.zones), valid=lambda a: np.isfinite(a) & (a >= 0) & (a < 1e6)
        )
        with rasterio.open(h.path) as d:
            zonal.walk([d], ctx.zones, reducer, upsample=10, block=512)
        monthly.append(_mean(ctx, reducer))
        em.add(
            layer,
            "rainfall_erosivity",
            monthly[-1],
            **when,
            time_support="interval_mean",
            collection_method="model",
            breakdown={"month": f"{i:02d}"},
        )
    annual = np.sum(monthly, axis=0)
    em.add(
        layer,
        "rainfall_erosivity",
        annual,
        **when,
        time_support="interval_mean",
        collection_method="model",
        locator=layer.locator + ", twelve months added",
    )
    peak = MONTHS[int(np.argmax([_national(ctx, m) for m in monthly]))]
    return Out(layer.dataset, pd.concat(em.frames), [
        f"National mean {_national(ctx, annual):,.0f} a year, highest in {peak}.",
        "A long-term average. The period 2023 is the publication year, not a measurement year.",
    ])  # fmt: skip


def _month_rain(job: tuple[str, str]) -> tuple[str, int, np.ndarray]:
    """Rain (mm) added up over one month of 15-minute maps in mm per hour."""
    path, month = job
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.endswith(".tif") and Path(n).name.startswith(month)]
        total = np.zeros(LINK_SHAPE)
        for name in names:
            with rasterio.MemoryFile(z.read(name)) as memory, memory.open() as d:
                total += d.read(1).astype(float) / 4
    return (
        month,
        len(names),
        total[::-1],
    )  # the files store the rows south to north (see the method note)


def phone_links(ctx: Context) -> Out:
    files = ctx.files("4tu", "rainfall-phone-links")
    held = files["Tiff_files_from_linkmaps.zip"]
    with zipfile.ZipFile(held.path) as z:
        names = [n for n in z.namelist() if n.endswith(".tif")]
        with rasterio.MemoryFile(z.read(names[0])) as memory, memory.open() as d:
            crs, transform = d.crs, d.transform
    maps = pd.Series([Path(n).name[:6] for n in names]).value_counts().sort_index()
    share = {
        str(m): float(n) / (pd.Period(f"{str(m)[:4]}-{str(m)[4:]}").days_in_month * 96)
        for m, n in maps.items()
    }
    use = [m for m, s in share.items() if s >= LINK_MIN_SHARE]
    with ProcessPoolExecutor(4) as pool:
        months = list(pool.map(_month_rain, [(str(held.path), m) for m in use]))
    levels = [i for i, g in enumerate(ctx.hierarchy.ids) if ctx.hierarchy.level.get(g, 9) <= 2]
    ids = [ctx.hierarchy.ids[i] for i in levels]
    layer = Layer("rainfall-phone-links", [held], "grid-2km", held.path.name)
    em, notes, pairs = ctx.emitter(ids), [], []
    official = _held_rain(ctx)
    for month, count, total in months:
        reducer = zonal.Moments(len(ctx.zones), valid=np.isfinite)
        profile = {
            "driver": "GTiff",
            "width": LINK_SHAPE[1],
            "height": LINK_SHAPE[0],
            "count": 1,
            "dtype": "float32",
            "crs": crs,
            "transform": transform,
        }
        with rasterio.MemoryFile() as memory:
            with memory.open(**profile) as d:
                d.write(total.astype("float32"), 1)
            with memory.open() as d:
                zonal.walk([d], ctx.zones, reducer, upsample=10, block=256)
        values = _mean(ctx, reducer)[levels]
        period: Any = pd.Period(f"{month[:4]}-{month[4:]}")
        em.add(
            layer,
            "rainfall_phone_links",
            values,
            period=str(period),
            start=str(period.start_time.date()),
            end=str(period.end_time.date()),
            time_support="interval_total",
            collection_method="model",
            locator=f"{held.path.name}, {count} maps of {month}",
            first=len(ids),
        )
        pairs += [
            (v, official[(g, str(period))])
            for g, v in zip(ids, values, strict=True)
            if (g, str(period)) in official
        ]
    if pairs:
        a, b = np.array(pairs).T
        notes.append(
            f"Against the satellite and gauge rainfall we hold (WFP, CHIRPS): {len(pairs)} district-months, median ratio {np.median(a / b):.2f}, correlation {np.corrcoef(a, b)[0, 1]:.2f}."
        )
    notes += [
        "Months left out because more than 5% of the maps are missing: "
        + ", ".join(f"{m} ({s:.0%})" for m, s in share.items() if m not in use),
        "Missing maps in the months kept are not filled, so those totals can be up to 5% low.",
        "The files are stored upside down: turned over, they match held rainfall by district; as stored, they do not. Totals still run low, so use them for timing and pattern, not amounts.",
        "The authors mask cells far from any phone link; their mask was not applied, so remote areas are extrapolated. Only the country, provinces and districts are built.",
    ]
    return Out(
        layer.dataset,
        pd.concat(em.frames),
        notes,
        [("compared with held rainfall", bool(pairs), f"{len(pairs)} district-months")],
    )


def _held_rain(ctx: Context) -> dict[tuple[str, str], float]:
    """Monthly district rain (mm) from the ten-day CHIRPS table of WFP, where it is held."""
    rain: dict[tuple[str, str], float] = {}
    for h in held_files(ctx.roots, "wfp", "wfp-chirps-rainfall-subnational"):
        if h.path.suffix != ".csv":
            continue
        d = pd.read_csv(h.path, usecols=["date", "PCODE", "rfh"], dtype=str)
        d = d[(d.PCODE.str.len() == 4) & d.date.str[:4].isin(["2019", "2020"])]
        month = d.date.str[:7]
        for key, v in dict(d.rfh.astype(float).groupby([d.PCODE, month]).sum()).items():  # type: ignore[misc]
            rain[(str(key[0]), str(key[1]))] = float(v)
    return rain


def soil_depth(ctx: Context) -> Out:
    files = ctx.files("mendeley", "soil-depth")
    em, notes = ctx.emitter(), []
    when: dict[str, Any] = {"period": "2022", "start": "2022-01-01", "end": "2022-12-31"}

    def run(name: str, transform: Callable[[np.ndarray], np.ndarray] | None = None) -> np.ndarray:
        reducer = zonal.Moments(len(ctx.zones), valid=lambda a: np.isfinite(a) & (a > 0))
        # .grd (header) and .gri (values) are separate snapshots, so read the values directly.
        header = dict(
            line.split("=", 1)
            for line in files[f"{name}.grd"].path.read_text().splitlines()
            if "=" in line
        )
        rows, cols = int(header["nrows"]), int(header["ncols"])
        values = np.fromfile(files[f"{name}.gri"].path, "<f4").reshape(rows, cols)
        low, high = float(header["minvalue"]), float(header["maxvalue"])
        good = values[values > 0]
        if abs(good.min() - low) > 0.01 or abs(good.max() - high) > 0.01:
            raise ValueError(f"{name}: values do not match the header range")
        if transform is not None:
            values = np.where(values > 0, transform(np.abs(values)), -1).astype("<f4")
        box = [float(header[k]) for k in ("xmin", "ymin", "xmax", "ymax")]
        crs = "EPSG:4326" if box[0] < 180 else "EPSG:32644"
        profile = {
            "driver": "GTiff", "width": cols, "height": rows, "count": 1, "dtype": "float32", "crs": crs,
            "transform": from_bounds(box[0], box[1], box[2], box[3], cols, rows),
        }  # fmt: skip
        with rasterio.MemoryFile() as memory:
            with memory.open(**profile) as d:
                d.write(values, 1)
            with memory.open() as d:
                zonal.walk([d], ctx.zones, reducer, upsample=10, block=256)
        return _mean(ctx, reducer)

    def layer(name: str) -> Layer:
        return Layer(
            "soil-depth",
            [files[f"{name}.grd"], files[f"{name}.gri"]],
            "grid-1km",
            f"{name}.grd/.gri",
        )

    for name, method in (("OK", "kriging"), ("RFR", "random_forest")):
        values = run(name)
        em.add(
            layer(name),
            "soil_depth",
            values,
            **when,
            time_support="snapshot",
            collection_method="model",
            breakdown={"method": method},
        )
        notes.append(f"{method}: national mean {_national(ctx, values):.0f}")
    sd = run("OK_var", np.sqrt)
    em.add(
        layer("OK_var"),
        "soil_depth_kriging_sd",
        sd,
        **when,
        time_support="snapshot",
        collection_method="model",
    )
    notes += [
        f"Kriging standard deviation: national mean {_national(ctx, sd):.0f}. The whole map only spans 105 to 169, so differences between places are mostly within the error.",
        "The random forest file states no coordinate system; longitude and latitude are assumed from its bounds.",
        "The unit is not stated; centimetres is an assumption. The period 2022 is the publication year.",
    ]
    return Out("soil-depth", pd.concat(em.frames), notes)


def pm25(ctx: Context) -> Out:
    held = ctx.files("zenodo", "pm25-western-province")["Upload_Outputs.zip"]
    west = [i for i, g in enumerate(ctx.hierarchy.ids) if g.startswith("LK1")]
    layer = Layer("pm25-western-province", [held], "grid-1km", "Upload_Outputs.zip")
    em = ctx.emitter([ctx.hierarchy.ids[i] for i in west])
    jobs: list[tuple[str, str, dict[str, Any]]] = [
        ("Annual/PM25_Annual_Mean.tif", "2025", _year(2025))
    ]
    for m in range(1, 13):
        period: Any = pd.Period(f"2025-{m:02d}")
        end = period.end_time.date().isoformat()
        jobs.append(
            (
                f"Monthly/PM25_Month_{m:02d}.tif",
                f"2025-{m:02d}",
                {"period": f"2025-{m:02d}", "start": f"2025-{m:02d}-01", "end": end},
            )
        )
    months, annual = [], np.array([])
    for member, _, when in jobs:
        reducer = zonal.Moments(
            len(ctx.zones), valid=lambda a: np.isfinite(a) & (a > 0) & (a < 1000)
        )
        with rasterio.open(f"zip://{held.path}!Upload_Outputs/{member}") as d:
            zonal.walk([d], ctx.zones, reducer, upsample=20, block=128)
        values = _mean(ctx, reducer)[west]
        if when["period"] == "2025":
            annual = values
        else:
            months.append(values)
        em.add(
            layer,
            "pm25_modelled",
            values,
            **when,
            time_support="interval_mean",
            collection_method="model",
            locator=f"Upload_Outputs.zip!Upload_Outputs/{member}",
            first=len(west),
        )
    k = [ctx.hierarchy.ids[i] for i in west].index("LK1")
    gap = float(np.nanmax(np.abs(np.nanmean(months, axis=0) - annual)))
    return Out(layer.dataset, pd.concat(em.frames), [
        f"Western Province mean in 2025: {annual[k]:.1f}. Monthly range {min(m[k] for m in months):.1f} to {max(m[k] for m in months):.1f}.",
        "The model was trained on five stations, so differences between neighbouring places come from the predictors, not from measurements.",
    ], [("the twelve months average to the annual map (within 1)", gap < 1, f"largest gap {gap:.2f}")])  # fmt: skip


def rice(ctx: Context) -> Out:
    files = ctx.files("zenodo", "rice-yield-1km")
    levels = [i for i, g in enumerate(ctx.hierarchy.ids) if ctx.hierarchy.level.get(g, 9) <= 2]
    ids = [ctx.hierarchy.ids[i] for i in levels]
    em, notes = ctx.emitter(ids), []
    official = _panel_yields(ctx.held_dir / "paddy-district-panel-1979-2026" / "observations.csv")
    kept = []
    for sensor in ("modis", "viirs", "gcomc"):
        held = files[f"yield_rice_2012_2023_{sensor}.nc4"]
        with rasterio.open(f"netcdf:{held.path}:yld") as d:
            cube, bounds, shape = d.read().astype("float64"), d.bounds, d.shape
        with rasterio.open(f"netcdf:{held.path}:yr_hvt") as d:
            harvest = np.rint(d.read())
        cube[(cube == -999) | (cube <= 0)] = np.nan
        transform = from_bounds(bounds[0], bounds[1], bounds[2], bounds[3], shape[1], shape[0])
        layer = Layer(
            "rice-yield-1km",
            [held],
            "grid-1km",
            f"{held.path.name}, variable yld by year of harvest (yr_hvt)",
        )
        pairs, frames = [], []
        for year in range(2012, 2024):
            picked = np.where(harvest == year, cube, np.nan)
            counts = np.isfinite(picked).sum(axis=0)
            if not counts.any():
                continue
            mean = np.where(
                counts > 0, np.nansum(picked, axis=0) / np.maximum(counts, 1), -1
            ).astype("float32")
            reducer = zonal.Moments(len(ctx.zones), valid=lambda a: a > 0)
            profile = {
                "driver": "GTiff",
                "width": shape[1],
                "height": shape[0],
                "count": 1,
                "dtype": "float32",
                "crs": "EPSG:4326",
                "transform": transform,
            }
            with rasterio.MemoryFile() as memory:
                with memory.open(**profile) as d:
                    d.write(mean, 1)
                with memory.open() as d:
                    zonal.walk([d], ctx.zones, reducer, upsample=5, block=256)
            values = _mean(ctx, reducer)[levels]
            pairs += [
                (v, official[(g, year)])
                for g, v in zip(ids, values, strict=True)
                if (g, year) in official and np.isfinite(v)
            ]
            frames.append((values, year))
        if pairs:
            a, b = np.array(pairs).T
            ratio = float(np.median(a / b))
            notes.append(
                f"{sensor}: {len(pairs)} district-years against the DCS yields in the paddy panel; median ratio {ratio:.2f}, correlation {np.corrcoef(a, b)[0, 1]:.2f}"
            )
            if not (0.75 <= ratio <= 1.25 and np.corrcoef(a, b)[0, 1] >= RICE_MIN_CORRELATION):
                notes.append(
                    f"WITHHELD: {sensor}, {len(frames)} years. A satellite is kept only if its median is within 25% of the official yield and its correlation is at least {RICE_MIN_CORRELATION}."
                )
                continue
        for values, year in frames:
            em.add(
                layer,
                "rice_yield_modelled",
                values,
                **_year(year),
                time_support="interval_mean",
                collection_method="model",
                breakdown={"satellite": sensor},
                first=len(ids),
            )
        kept.append(sensor)
    notes.append(
        "Only the country, provinces and districts are built. The files give no coordinate system; longitude and latitude are assumed from the bounds."
    )
    return Out(
        "rice-yield-1km",
        pd.concat(em.frames) if em.frames else pd.DataFrame(),
        notes,
        [
            (
                "compared with official yields",
                bool(official),
                f"satellites kept: {', '.join(kept) or 'none'}",
            )
        ],
    )


def _panel_yields(path: Path) -> dict[tuple[str, int], float]:
    """Mean of the seasons harvested in a year, tonnes per hectare, from the paddy panel."""
    if not path.exists():
        return {}
    d = pd.read_csv(
        path, usecols=["claim_id", "indicator_id", "geography_id", "time_end", "breakdown", "value"]
    )
    d = d[
        (d.indicator_id == "paddy_yield_kg_per_ha")
        & d.breakdown.isna()
        & d.value.notna()
        & ~d.claim_id.str.endswith(":bulletin")
    ]
    year = d.time_end.str[:4].astype(int)
    return {
        (str(g), int(y)): float(v) / 1000
        for (g, y), v in d.groupby([d.geography_id, year]).value.mean().items()
    }  # type: ignore[misc]


# --- Points and polygons ----------------------------------------------------------------------


def _count(ctx: Context, points: gpd.GeoDataFrame) -> tuple[np.ndarray, gpd.GeoDataFrame, int]:
    """Points per GN, the points with their GN, and how many fall in no GN."""
    gn = ctx.gn()
    joined = gpd.sjoin(points.to_crs(METRIC), gn, how="left", predicate="within")
    joined = joined[~joined.index.duplicated()]
    index: Any = joined["index_right"]
    counts = np.bincount(index.dropna().astype(int), minlength=len(gn)).astype(float)
    return (
        counts,
        gpd.GeoDataFrame(joined.drop(columns="index_right").to_crs("EPSG:4326")),
        int(index.isna().sum()),
    )


def _overlap(ctx: Context, polygons: gpd.GeoSeries) -> np.ndarray:
    """Area (ha) of polygons that do not overlap each other, inside each GN."""
    gn = ctx.gn()
    parts = gpd.GeoDataFrame(
        geometry=gpd.GeoSeries(polygons.to_crs(METRIC).make_valid()).reset_index(drop=True)
    )
    pairs = gpd.sjoin(parts, gn, predicate="intersects")
    left, right = parts.geometry.loc[pairs.index], gn.geometry.loc[pairs["index_right"]]
    area = left.reset_index(drop=True).intersection(right.reset_index(drop=True)).area.to_numpy()
    return np.bincount(pairs["index_right"], weights=area, minlength=len(gn)) / 1e4


def dams(ctx: Context) -> Out:
    held = ctx.files("zenodo", "global-dam-tracker")["GDAT_data_v1.zip"]
    d = gpd.read_file(f"zip://{held.path}!GDAT_data_v1/data/GDAT_v1_dams.shp")
    d = gpd.GeoDataFrame(d[d.Admin0 == "Sri Lanka"].reset_index(drop=True))
    nowhere = list(d.Dam_Name[d.geometry.isna()].astype(str))
    d = gpd.GeoDataFrame(d[d.geometry.notna()].reset_index(drop=True))
    counts, placed, outside = _count(ctx, d)
    keep = [
        "Feature_ID",
        "Dam_Name",
        "River",
        "Year_Fin",
        "Height",
        "Volume_Max",
        "Main_P",
        "Source",
        "geography_id",
        "geometry",
    ]
    placed[keep].to_parquet(ctx.out_dir / "global-dam-tracker" / "points.parquet")
    layer = Layer("global-dam-tracker", [held], "point", "GDAT_v1_dams.shp, Admin0 = Sri Lanka")
    em = ctx.emitter()
    em.add(
        layer,
        "dams_listed",
        ctx.hierarchy.total(counts),
        **_year(2023),
        time_support="snapshot",
        collection_method="admin_register",
        data_nature="administrative_count",
        how="points in GN divisions",
    )
    return Out(layer.dataset, em.frames[0], [
        f"{len(d) + len(nowhere)} dams listed for Sri Lanka; {len(d) - outside} fall inside a GN division.",
        f"No location in the file ({len(nowhere)}): " + "; ".join(nowhere),
        f"Located outside every GN division ({outside}): " + ("; ".join(map(str, placed.Dam_Name[placed.geography_id.isna()])) or "none"),
        "The period 2023 is the publication year.",
    ])  # fmt: skip


def water_bodies(ctx: Context) -> Out:
    files = ctx.files("zenodo", "human-water-bodies")
    folder = ctx.out_dir / "human-water-bodies" / "shapefile"
    folder.mkdir(parents=True, exist_ok=True)
    for (
        name,
        h,
    ) in files.items():  # the parts are separate snapshots; a shapefile needs them side by side
        link = folder / name
        if not link.exists():
            link.symlink_to(h.path.resolve())
    d = gpd.read_file(folder / "GHW_2025_03_01.shp", bbox=SRI_LANKA)
    d = gpd.GeoDataFrame(d.reset_index(drop=True))
    centres = gpd.GeoDataFrame({"n": range(len(d))}, geometry=d.to_crs(METRIC).centroid, crs=METRIC)
    counts, placed, outside = _count(ctx, centres)
    d["geography_id"] = placed["geography_id"].to_numpy()
    d = gpd.GeoDataFrame(d[d.geography_id.notna()])
    d.to_parquet(ctx.out_dir / "human-water-bodies" / "polygons.parquet")
    area = _overlap(ctx, d.geometry)
    layer = Layer("human-water-bodies", list(files.values()), "polygon", "GHW_2025_03_01.shp")
    em = ctx.emitter()
    when = {**_year(2025), "time_support": "snapshot"}
    em.add(
        layer,
        "human_water_bodies",
        ctx.hierarchy.total(counts),
        **when,
        how="polygon centres in GN divisions",
    )
    areas = ctx.hierarchy.total(area)
    em.add(layer, "human_water_body_area", areas, **when, how="polygon area inside GN divisions")
    stated = float(d.area_km2.astype(float).sum() * 100)
    small = int((d.area_km2.astype(float) < 0.1).sum())
    ratio = _national(ctx, areas) / stated
    return Out(layer.dataset, pd.concat(em.frames), [
        f"{len(d):,} water bodies in Sri Lanka ({small:,} smaller than 10 ha, where the authors do not claim completeness); {outside:,} in the search box fall outside every GN division.",
        "By origin: " + ", ".join(f"{k} {v:,}" for k, v in d.source.value_counts().items()),
        "Small village tanks can be missing, so this is not a full tank list.",
        "Area is the greatest extent seen, not normal water level. The period 2025 is the publication year.",
    ], [("polygon areas agree with the file's own area (within 5%)", abs(ratio - 1) < 0.05, f"ratio {ratio:.3f}")])  # fmt: skip


def minerals(ctx: Context) -> Out:
    held = ctx.files("usgs", "mineral-industries-indopacific")["INDOPAC_GIS.gdb.zip"]
    layer = Layer("mineral-industries-indopacific", [held], "point", "INDOPAC_GIS.gdb")
    em, notes, points = ctx.emitter(), [], []
    for table, kind in (
        ("Facilities", "facility"),
        ("Development", "development"),
        ("Exploration", "exploration"),
    ):
        d = gpd.read_file(f"/vsizip/{held.path}", layer=f"INDOPAC_Mineral_{table}")
        d = gpd.GeoDataFrame(d[d.Country == "Sri Lanka"].reset_index(drop=True))
        counts, placed, outside = _count(ctx, d)
        placed["kind"] = kind
        # Names of operators and licence holders are left in the snapshot.
        placed = placed.rename(
            columns={"FeatureNam": "name", "DsgAttr01": "commodity_or_type", "LocOpStat": "status"}
        )
        points.append(
            placed[
                [
                    "FeatureUID",
                    "kind",
                    "name",
                    "commodity_or_type",
                    "status",
                    "geography_id",
                    "geometry",
                ]
            ]
        )
        em.add(
            layer,
            "mineral_sites_listed",
            ctx.hierarchy.total(counts),
            **_year(2024),
            time_support="snapshot",
            collection_method="admin_register",
            data_nature="administrative_count",
            locator=f"INDOPAC_GIS.gdb, INDOPAC_Mineral_{table}",
            how="points in GN divisions",
            breakdown={"kind": kind},
        )
        lost = placed[placed.geography_id.isna()]
        notes.append(
            f"{kind}: {len(d)} sites, {outside} outside every GN division"
            + (": " + "; ".join(map(str, lost["name"])) if outside else "")
        )
    pd.concat(points).to_parquet(ctx.out_dir / layer.dataset / "points.parquet")
    notes.append(
        "Locations can be approximate, and exploration sites are licence areas shown as points. The period 2024 is the publication year (assumption)."
    )
    return Out(layer.dataset, pd.concat(em.frames), notes)


def ditwah(ctx: Context) -> Out:
    files = {
        n: h for n, h in ctx.files("copernicus-ems", "emsr851-ditwah").items() if n.endswith(".zip")
    }
    seen, slides, frames, skipped = [], 0, [], []
    buildings: dict[str, tuple[str, gpd.GeoDataFrame]] = {}
    for name, h in sorted(files.items()):
        area, stage = name.split("_")[1], "_".join(name.split("_")[2:4])
        order = "0" if "PRODUCT" in stage else stage[-2:]
        parts = {
            n.split("_")[-2]: n for n in zipfile.ZipFile(h.path).namelist() if n.endswith(".shp")
        }

        def read(part: str, parts: dict[str, str] = parts, h: Held = h) -> gpd.GeoDataFrame | None:
            return (
                gpd.read_file(f"zip://{h.path}!{parts[part]}").to_crs(METRIC)
                if part in parts
                else None
            )

        frame, gap = read("areaOfInterestA"), read("notAnalysedA")
        if frame is not None:
            shape = frame.make_valid().union_all()
            frames.append(
                shape.difference(gap.make_valid().union_all()) if gap is not None else shape
            )
        event = read("observedEventA")
        if event is not None:
            flood = event.event_type.str.startswith("5-")
            slides += int((~flood).sum())
            seen.append(event[flood].make_valid().union_all())
        damage = read("builtUpP")
        if damage is not None and (area not in buildings or buildings[area][0] < order):
            buildings[area] = (order, damage)
    activation = json.loads(
        ctx.files("copernicus-ems", "emsr851-ditwah")["activation.json"].path.read_text()
    )
    for a in activation["results"][0]["aois"]:
        skipped += [
            f"AOI{a['number']:02d} {a['name']} {p['type']} {p['monitoringNumber']}"
            for p in a["products"]
            if not p.get("downloadPath")
        ]
    mapped = gpd.GeoSeries(frames, crs=METRIC).union_all()
    drawn = gpd.GeoSeries(seen, crs=METRIC).union_all()
    flooded = drawn.intersection(mapped)
    stray = 1 - flooded.area / drawn.area
    raw = gpd.GeoDataFrame(
        pd.concat([b for _, b in buildings.values()], ignore_index=True), crs=METRIC
    )
    unique = gpd.GeoDataFrame(raw[~raw.geometry.to_wkb().duplicated()].reset_index(drop=True))
    layer = Layer("emsr851-ditwah", list(files.values()), "grid-10m", "EMSR851 products")
    pieces = {
        k: gpd.GeoSeries([g], crs=METRIC).explode(ignore_index=True)
        for k, g in (("m", mapped), ("f", flooded))
    }
    examined = ctx.hierarchy.total(_overlap(ctx, pieces["m"]))
    water = ctx.hierarchy.total(_overlap(ctx, pieces["f"]))
    use = [i for i, v in enumerate(examined) if v > 0]
    em = ctx.emitter([ctx.hierarchy.ids[i] for i in use])
    when: dict[str, Any] = {
        "period": "2025-12",
        "start": "2025-11-30",
        "end": "2025-12-26",
        "time_support": "observed_around",
        "first": len(use),
    }
    em.add(
        layer,
        "ditwah_flood_mapped_area",
        examined[use],
        **when,
        locator="areaOfInterestA minus notAnalysedA, all products joined",
    )
    em.add(
        layer,
        "ditwah_flood_area",
        water[use],
        **when,
        locator="observedEventA, event_type 5-Flood, all products joined",
    )
    outside = 0
    for grade in ("Destroyed", "Damaged", "Possibly damaged"):
        counts, _, lost = _count(
            ctx, gpd.GeoDataFrame(unique[unique.damage_gra == grade].reset_index(drop=True))
        )
        outside += lost
        em.add(
            layer,
            "ditwah_buildings_affected",
            ctx.hierarchy.total(counts)[use],
            **when,
            locator="builtUpP, damage_gra, latest product of each area",
            how="points in GN divisions",
            breakdown={"grade": grade.lower().replace(" ", "_")},
        )
    grades = unique.damage_gra.value_counts()
    k = ctx.hierarchy.ids.index("LK")
    return Out(layer.dataset, pd.concat(em.frames), [
        f"{len(files)} products of {len({n.split('_')[1] for n in files})} areas. Examined {examined[k]:,.0f} ha on land; flooding seen on {water[k]:,.0f} ha.",
        "Places outside the examined areas have no row: absence of a value is not absence of flooding. A national sum covers the examined areas only.",
        "Buildings: " + ", ".join(f"{g} {n:,}" for g, n in grades.items()) + f". {len(raw) - len(unique)} repeated points removed; {outside} fall outside every GN division.",
        f"Landslides and mudflows drawn: {slides}, too few to build a layer. Modelled flood extents are held but not used.",
        "Announced but without a file: " + "; ".join(skipped),
    ], [("under 1% of the flooding drawn lies outside the examined area", stray < 0.01, f"{stray:.2%} outside, left out",),
        ("every building has a known grade", set(grades.index) <= {"Destroyed", "Damaged", "Possibly damaged"}, ", ".join(grades.index))])  # fmt: skip


def moh_puttalam(ctx: Context) -> Out:
    """Boundaries only: no observations, a checked GeoParquet of MOH, PHI and PHM areas."""
    held = next(iter(ctx.files("mendeley", "moh-areas-puttalam").values()))
    d = gpd.read_file(f"zip://{held.path}!shapefile/spatial_database.shp")
    gn = ctx.gn()
    shapes = d.to_crs(METRIC)
    inside = gpd.sjoin(
        gpd.GeoDataFrame(geometry=shapes.representative_point(), crs=METRIC),
        gn,
        how="left",
        predicate="within",
    )
    d["geography_id"] = inside[~inside.index.duplicated()]["geography_id"]
    d["snapshot_sha256"] = held.sha256
    d.to_parquet(ctx.out_dir / "moh-areas-puttalam" / "areas.parquet")
    placed = d.geography_id.dropna()
    ours = {g for g in ctx.zones.ids if g.startswith("LK62")}
    missing = sorted(ours - set(placed))
    text = f"{len(d)} rows in {d.MOH.nunique()} MOH, {d.groupby(['MOH', 'PHI']).ngroups} PHI and {d.groupby(['MOH', 'PHI', 'PHM']).ngroups} PHM areas."
    return Out("moh-areas-puttalam", pd.DataFrame(), [
        text,
        f"Joined by a point inside each shape: {placed.nunique()} of our {len(ours)} Puttalam GN divisions; {int(d.geography_id.isna().sum())} rows in no GN; {int(placed.duplicated().sum())} rows share a GN with another row.",
        f"GN divisions with no row ({len(missing)}): " + (", ".join(missing) or "none"),
        "The deposit does not say who approved the lines. Not joined to the spine and not a published scheme.",
    ], [("every placed row is in Puttalam district", bool(placed.str.startswith("LK62").all()), f"{int((~placed.str.startswith('LK62')).sum())} elsewhere")])  # fmt: skip


# --- Tables ---------------------------------------------------------------------------------


def _codes(ctx: Context, name: str) -> dict[str, tuple[str, str]]:
    with (ctx.catalog / "geographies" / "codes" / name).open(newline="", encoding="utf-8") as f:
        return {
            r["external_code"]: (r["geography_id"], r["external_name"]) for r in csv.DictReader(f)
        }


def _series(
    ctx: Context,
    layer: Layer,
    indicator: str,
    values: dict[int, dict[str, float]],
    locator: str,
    **kw: Any,
) -> list[pd.DataFrame]:
    frames = []
    for year, by_place in sorted(values.items()):
        ids = sorted(by_place)
        em = ctx.emitter(ids)
        em.add(
            layer,
            indicator,
            np.array([by_place[g] for g in ids], dtype=float),
            **{
                **_year(year),
                "time_support": "interval_total",
                "collection_method": "model",
                "how": "value as published",
                "locator": locator,
                "first": len(ids),
                **kw,
            },
        )
        frames += em.frames
    return frames


def migration(ctx: Context) -> Out:
    held = ctx.files("zenodo", "net-migration-2000-2019")["polyg_adm1_dataNetMgr.gpkg"]
    codes = _codes(ctx, "gadm41-gid1.csv")
    d = gpd.read_file(held.path, ignore_geometry=True)
    d = d[d.iso3 == "LKA"]
    bad = [
        f"{g} {n}" for g, n in zip(d.GID_1, d.NAME_1, strict=True) if codes.get(g, ("", ""))[1] != n
    ]
    values = {
        y: {
            codes[g][0]: float(v)
            for g, v in zip(d.GID_1, d[f"netMgr_{y}"], strict=True)
            if g in codes
        }
        for y in range(2000, 2020)
    }
    layer = Layer("net-migration-2000-2019", [held], "admin-district", held.path.name)
    frames = _series(
        ctx, layer, "net_migration_modelled", values, f"{held.path.name}, column netMgr_<year>"
    )
    total = dict(zip(d.NAME_1, d.netMgr_20yrsum, strict=True))
    worst = sorted(total, key=lambda k: total[k])[:3]
    return Out(layer.dataset, pd.concat(frames), [
        "Lowest 20-year sums per 1,000 people: " + ", ".join(f"{k} {total[k]:,.0f}" for k in worst) + ". A loss above 1,000 per 1,000 people is not believable as net migration; displacement and poor population figures in the war years distort the north. Do not use those districts.",
        "DS values in the deposit are downscaled from districts and are not ingested.",
    ], [("25 districts, codes and names match", len(d) == 25 and not bad, "; ".join(bad) or "all match")])  # fmt: skip


def gdp_ppp(ctx: Context) -> Out:
    held = ctx.files("zenodo", "gdp-per-capita-downscaled")["tabulated_adm1_gdp_perCapita.csv"]
    names = {name: g for g, name in _codes(ctx, "dose-gid1.csv").values()}
    d = pd.read_csv(held.path, encoding="latin1")
    d = d[d.iso3 == "LKA"]
    values = {
        y: {names[n]: float(v) for n, v in zip(d.Subnat, d[str(y)], strict=True)}
        for y in range(1990, 2025)
    }
    layer = Layer("gdp-per-capita-downscaled", [held], "admin-province", held.path.name)
    return Out(layer.dataset, pd.concat(_series(ctx, layer, "gdp_per_capita_ppp_modelled", values, f"{held.path.name}, rows iso3 = LKA")), [
        "Provincial figures were reported for 1990-1991, 1993, 1995, 1997, 1999, 2001, 2003, 2005, 2009-2010 and 2013-2020 (the deposit's metadata). Other years are filled in by the authors.",
        "DS values in the deposit are downscaled from provinces and are not ingested.",
    ], [("nine provinces", len(d) == 9, ", ".join(d.Subnat))])  # fmt: skip


def gdp_gsm(ctx: Context) -> Out:
    import openpyxl

    held = ctx.files("zenodo", "gsm-gdp")["GSM_GDP_2001_2025.xlsx"]
    codes = _codes(ctx, "dose-gid1.csv")
    sheet = openpyxl.load_workbook(held.path, read_only=True)["data_output"].iter_rows(
        values_only=True
    )
    header = [str(c) for c in next(sheet)]
    col = {c: i for i, c in enumerate(header)}
    rows = [r for r in sheet if r[col["GID_0"]] == "LKA"]
    values: dict[int, dict[str, float]] = {}
    extra, observed = set(), []
    for r in rows:
        code, year = str(r[col["GID_1"]]), int(r[col["year"]])  # type: ignore[arg-type]
        if code not in codes:
            extra.add(code)
            continue
        predicted = float(r[col["total_predicted_usd_2015"]])  # type: ignore[arg-type]
        values.setdefault(year, {})[codes[code][0]] = predicted
        if r[col["total_observed_usd_2015"]] is not None:
            observed.append(abs(predicted / float(r[col["total_observed_usd_2015"]]) - 1))  # type: ignore[arg-type]
    layer = Layer("gsm-gdp", [held], "admin-province", held.path.name)
    fit = (
        f"Against the {len(observed)} reported province-years the model was trained on, the median gap is {np.median(observed):.1%}."
        if observed
        else "No reported values for Sri Lanka in the file."
    )
    return Out(layer.dataset, pd.concat(_series(ctx, layer, "gdp_per_capita_gsm", values, f"{held.path.name}, data_output, total_predicted_usd_2015")), [
        fit,
        f"Not joined: {len(extra)} other region codes ({', '.join(sorted(extra))}) that overlap the provinces.",
        "Predicted values are stored for every year; for 2013-2020 use dose-provincial-gdp.",
    ], [("nine provinces in 25 years", len(values) == 25 and all(len(v) == 9 for v in values.values()), f"{sum(map(len, values.values()))} values")])  # fmt: skip


def _workbook(held: Held) -> Any:
    import openpyxl

    return openpyxl.load_workbook(held.path, data_only=True)


def _years(sheet: Any, column: int) -> dict[int, dict[str, float]]:
    return {
        r[0]: {"LK": float(r[column])}
        for r in sheet.iter_rows(values_only=True)
        if isinstance(r[0], int) and 1799 < r[0] < 1939 and isinstance(r[column], int | float)
    }


def ceylon_population(ctx: Context) -> Out:
    held = ctx.files("e-cienciadatos", "ceylon-population-1800-1938")[
        "ceylon_1800-1938_FTWPHD_2023_v01.xlsx"
    ]
    values = _years(_workbook(held)["Ceylon (Sri Lanka)"], 1)
    layer = Layer("ceylon-population-1800-1938", [held], "admin-country", held.path.name)
    frames = _series(
        ctx,
        layer,
        "ceylon_population_estimate",
        values,
        f"{held.path.name}, sheet Ceylon (Sri Lanka)",
        time_support="snapshot",
        data_nature="reconstruction",
    )
    known = (1871, 1901, 1931)
    seen = {y: values[y]["LK"] for y in known if y in values}
    return Out(layer.dataset, pd.concat(frames), [
        "Early years follow a constant growth rate, so they are not observations.",
        "Census years, thousand: " + ", ".join(f"{y} {v:,.0f}" for y, v in seen.items()) + ". The authors raise the census counts for under-counting. Compare with population-trajectory-1891-1946.",
    ], [("139 years, 1800-1938", len(values) == 139, f"{len(values)} years")])  # fmt: skip


def ceylon_trade(ctx: Context) -> Out:
    held = ctx.files("e-cienciadatos", "ceylon-trade-1825-1938")[
        "ceylon_1825_1938_FTWTHD_201710_v01.xlsx"
    ]
    book = _workbook(held)
    layer = Layer("ceylon-trade-1825-1938", [held], "admin-country", held.path.name)
    frames, notes, same = [], [], True
    for sheet, prices in (("Current prices", "current"), ("Constant prices", "constant_1913")):
        for column, indicator in ((1, "ceylon_imports"), (2, "ceylon_exports")):
            values = _years(book[sheet], column)
            same = same and values == _years(book[sheet], column + 3)
            frames += _series(
                ctx,
                layer,
                indicator,
                values,
                f"{held.path.name}, sheet {sheet}, column {'ABC'[column]}",
                data_nature="reconstruction",
                breakdown={"prices": prices},
            )
            notes.append(f"{indicator}, {prices}: {len(values)} years, {min(values)}-{max(values)}")
    return Out(
        layer.dataset,
        pd.concat(frames),
        notes,
        [("current and 1913 boundaries give the same series", same, "as expected for an island")],
    )


BUILDERS: dict[str, Callable[[Context], Out]] = {
    "coconut-palm-2020": coconut,
    "wetlands-gwl-fcs30": wetlands,
    "tidal-flats-gtf30": tidal_flats,
    "rainfall-erosivity-gloreda": erosivity,
    "rainfall-phone-links": phone_links,
    "soil-depth": soil_depth,
    "rice-yield-1km": rice,
    "pm25-western-province": pm25,
    "global-dam-tracker": dams,
    "human-water-bodies": water_bodies,
    "mineral-industries-indopacific": minerals,
    "emsr851-ditwah": ditwah,
    "moh-areas-puttalam": moh_puttalam,
    "net-migration-2000-2019": migration,
    "gdp-per-capita-downscaled": gdp_ppp,
    "gsm-gdp": gdp_gsm,
    "ceylon-population-1800-1938": ceylon_population,
    "ceylon-trade-1825-1938": ceylon_trade,
}


def qa(out: Out, errors: list[str]) -> str:
    f = out.frame
    lines = [f"# QA report: `{out.dataset}`", ""]
    if len(f):
        lines += [
            f"- Observations: {len(f):,} across {f.geography_id.nunique():,} places; {f.period.nunique()} periods from {f.period.min()} to {f.period.max()}",
            f"- Without a value (`not_available`): {int(f.value.isna().sum()):,}",
            f"- Generic observation checks: {len(errors)} errors",
            "- All rows `machine_extracted`",
        ]
    lines += ["", "## Checks", ""] + (
        [f"- {'✅' if ok else '❌'} {n}: {t}" for n, ok, t in out.checks]
        or ["- none beyond the generic checks"]
    )
    lines += ["", "## Notes", ""] + [f"- {n}" for n in out.notes] + [f"- ❌ {e}" for e in errors]
    return "\n".join(lines) + "\n"


def build(
    *,
    raw_root: Path,
    catalog_root: Path,
    spine_dir: Path,
    held_dir: Path,
    out_dir: Path,
    only: Iterable[str] = (),
) -> list[tuple[Out, list[str]]]:
    zones = load_zones(spine_dir)
    ctx = Context(
        [raw_root.parent],
        catalog_root,
        zones,
        Hierarchy.from_spine(zones, spine_dir),
        held_dir,
        out_dir,
    )
    done = []
    for name in list(only) or list(BUILDERS):
        folder = out_dir / name
        folder.mkdir(parents=True, exist_ok=True)
        table = folder / "observations.parquet"
        table.unlink(missing_ok=True)  # an earlier build may hold values that are now withheld
        out = BUILDERS[name](ctx)
        errors = check_frame(out.frame) if len(out.frame) else []
        if len(out.frame):
            if name in MODEL_ONLY:
                out.frame = out.frame.assign(
                    preferred=False, preferred_reason="Model output; not a fact about the place."
                )
            frame = out.frame.assign(
                breakdown=[
                    json.dumps(b) if isinstance(b, dict) else None for b in out.frame["breakdown"]
                ]
            )
            frame.to_parquet(table, index=False)
        (folder / "qa.md").write_text(qa(out, errors), encoding="utf-8")
        done.append((out, errors))
    return done


def write_indicators(catalog_root: Path) -> None:
    for spec in SPECS.values():
        text = indicator_yaml(spec).replace("docs/methods/landscape.md", METHOD)
        (catalog_root / "indicators" / f"{spec.id}.yaml").write_text(text, encoding="utf-8")
