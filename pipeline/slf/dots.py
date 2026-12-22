"""Population dots for the web maps (D-070): the population-weighted grid as compact files.

One dot is one H3 cell that holds modelled population (D-056): WorldPop's pattern inside a GN
division, the 2024 census total for the division. A dot is not a house. The files inherit the
census restriction (D-030, non-commercial).

`overview.bin` (resolution 9) draws the whole island; `d/<district>.bin` (resolution 10) is
fetched when a map zooms in. Each file is four little-endian arrays back to back, `n` values
each: longitude (uint16), latitude (uint16), GN index (uint16), people class (uint8, log
scale). Longitude and latitude are positions inside `box`. Dots are ordered by class, so the
most crowded are drawn last.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import geopandas as gpd
import h3
import numpy as np
import pandas as pd

BOX = (79.4, 5.8, 82.1, 9.95)
OVERVIEW_RESOLUTION = 9
DETAIL_RESOLUTION = 10
# Upper ends of the people-per-cell log scale, one per resolution.
VALUE_MAX = {OVERVIEW_RESOLUTION: 10000.0, DETAIL_RESOLUTION: 1500.0}
AREA_CRS = "EPSG:5235"

ATTRIBUTION = (
    "Population pattern: WorldPop 2025 constrained 100 m (CC BY 4.0). Totals: Department of "
    "Census and Statistics, Census of Population and Housing 2024, non-commercial use."
)


def classes(people: np.ndarray, value_max: float) -> np.ndarray:
    """People per cell as 1..255 on a log scale; any cell with people stays visible."""
    scaled = np.log1p(people) / math.log1p(value_max) * 255
    return np.clip(np.rint(scaled), 1, 255).astype("u1")


def quantise(values: np.ndarray, low: float, high: float) -> np.ndarray:
    return np.clip(np.rint((values - low) / (high - low) * 65535), 0, 65535).astype("<u2")


def pack(frame: pd.DataFrame, gn_index: dict[str, int], value_max: float) -> bytes:
    lat_lon = np.array([h3.cell_to_latlng(cell) for cell in frame["h3"]])
    value = classes(frame["value"].to_numpy(dtype="float64"), value_max)
    order = np.argsort(value, kind="stable")
    x = quantise(lat_lon[:, 1], BOX[0], BOX[2])
    y = quantise(lat_lon[:, 0], BOX[1], BOX[3])
    gn = np.array([gn_index[g] for g in frame["geography_id"]], dtype="<u2")
    return b"".join(part[order].tobytes() for part in (x, y, gn, value))


def half_land_share(people: np.ndarray, cell_km2: float, land_km2: float) -> float:
    """Share of the land, in percent, covered by the most crowded cells that hold half."""
    ordered = np.sort(people)[::-1]
    cells = int(np.searchsorted(np.cumsum(ordered), ordered.sum() / 2)) + 1
    return cells * cell_km2 / land_km2 * 100


def _positive(path: Path) -> pd.DataFrame:
    frame: Any = pd.read_parquet(path, columns=["geography_id", "h3", "value"])
    # Cells with no modelled people are not dots; they hold no one, so no count is lost.
    return frame[frame["value"] > 0].reset_index(drop=True)


def build(popweighted_dir: Path, release_dir: Path, out_dir: Path) -> dict[str, Any]:
    """Write the dot bundle for one release. Returns the index."""
    release = json.loads((release_dir / "api/v1/releases/latest.json").read_text())["release"]
    geographies: Any = pd.read_parquet(
        release_dir / "geographies.parquet", columns=["geography_id", "name_en", "parent_id"]
    )
    names = dict(zip(geographies["geography_id"], geographies["name_en"], strict=True))
    parents = dict(zip(geographies["geography_id"], geographies["parent_id"], strict=True))

    frames = {
        resolution: _positive(
            popweighted_dir / f"gn_h3r{resolution}_population_2024_NONCOMMERCIAL.parquet"
        )
        for resolution in (OVERVIEW_RESOLUTION, DETAIL_RESOLUTION)
    }
    gn_ids = sorted(
        set(frames[OVERVIEW_RESOLUTION]["geography_id"])
        | set(frames[DETAIL_RESOLUTION]["geography_id"])
    )
    unknown = [g for g in gn_ids if g not in parents]
    if unknown:
        raise ValueError(f"{len(unknown)} GN divisions are not in the release, e.g. {unknown[:5]}")
    if len(gn_ids) > 65535:
        raise ValueError("too many GN divisions for a uint16 index")
    gn_index = {g: i for i, g in enumerate(gn_ids)}
    ds = [parents[g] for g in gn_ids]
    district = [parents[d] for d in ds]

    (out_dir / "d").mkdir(parents=True, exist_ok=True)
    overview = frames[OVERVIEW_RESOLUTION]
    (out_dir / "overview.bin").write_bytes(pack(overview, gn_index, VALUE_MAX[OVERVIEW_RESOLUTION]))

    detail: Any = frames[DETAIL_RESOLUTION]
    district_of = dict(zip(gn_ids, district, strict=True))
    detail_district: Any = detail["geography_id"].map(lambda g: district_of[g])
    districts: dict[str, int] = {}
    for district_id, rows in detail.groupby(detail_district):
        data = pack(rows, gn_index, VALUE_MAX[DETAIL_RESOLUTION])
        (out_dir / "d" / f"{district_id}.bin").write_bytes(data)
        districts[str(district_id)] = len(rows)

    people: Any = detail.groupby("geography_id")["value"].sum().to_dict()
    country: Any = json.loads((release_dir / "api/v1/places/LK.json").read_text())
    total = next(
        row["value"] for row in country["values"] if row["indicator_id"] == "population_total"
    )
    outline: Any = gpd.read_file(release_dir / "boundaries/admin0.geojson")
    land_km2 = float(outline.to_crs(AREA_CRS).area.sum() / 1e6)

    index = {
        "release": release,
        "box": BOX,
        "value_max": {str(k): v for k, v in VALUE_MAX.items()},
        "attribution": ATTRIBUTION,
        "data_nature": "modelled_estimate",
        "use": "non_commercial",
        "gn": {
            "id": gn_ids,
            "name": [names[g] for g in gn_ids],
            "ds": ds,
            "people": [round(people[g]) if g in people else None for g in gn_ids],
        },
        "overview": {"cells": len(overview), "people": round(overview["value"].sum())},
        "districts": districts,
        "stats": {
            "census_total": int(total),
            "people_on_dots": round(detail["value"].sum()),
            "detail_cells": len(detail),
            "half_land_share": round(
                half_land_share(
                    detail["value"].to_numpy(),
                    h3.average_hexagon_area(DETAIL_RESOLUTION, unit="km^2"),
                    land_km2,
                ),
                2,
            ),
        },
    }
    (out_dir / "index.json").write_text(
        json.dumps(index, ensure_ascii=False, separators=(",", ":"))
    )
    return index
