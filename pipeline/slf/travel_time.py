"""Travel time (D-066): a routable Sri Lanka road and rail graph for the browser, and a static
world map of the fastest modelled trip from Colombo.

Nothing here is a measured journey time. Every value is **modelled** from open networks and
stated assumptions:

- Sri Lanka: OpenStreetMap roads, railways and ferries (Geofabrik extract, ODbL). Car speeds
  come from the road class (capped by a tagged ``maxspeed``). Public transport has no timetable
  data anywhere open (D-052), so it is modelled: buses on main roads at a fraction of car speed,
  trains between stations at an average speed, walking elsewhere, and a fixed wait each time a
  bus or train is boarded.
- World: OurAirports (public domain) for airport positions, OpenFlights routes (ODbL, last
  updated June 2014) for which airports are linked, Natural Earth (public domain) for land.

The browser graph keeps main roads (tertiary and above), railways and ferries. Every 0.01°
display cell carries the time from its centre to the nearest node of that graph, computed on
the full OSM road network, so minor roads still count for the first and last stretch.
"""

from __future__ import annotations

import csv
import hashlib
import heapq
import io
import json
import math
import re
import tempfile
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from slf.storage import LocalStorage, Storage
from slf.travel_relief import lk_relief, world_relief_from_zip
from slf.travel_speeds import (
    LIMIT_KMH,
    LIMIT_SOURCE,
    apply_speeds,
    calibrate,
    cmr_speed_check,
    in_town,
    read_built_up,
    read_trips,
    segment_speeds,
    sinuosity,
    urban_intensity,
)

TRIPS_CSV = Path(__file__).resolve().parents[2] / "catalog" / "references" / "lk-trip-times.csv"

NO = 65535  # "not allowed" in the uint16 second arrays

# --- Assumptions (published on the page and in travel.json) ------------------------------------

CAR_KMH: dict[str, float] = {
    "motorway": 90,
    "motorway_link": 60,
    "trunk": 60,
    "trunk_link": 40,
    "primary": 50,
    "primary_link": 35,
    "secondary": 40,
    "secondary_link": 30,
    "tertiary": 35,
    "tertiary_link": 25,
    "unclassified": 25,
    "residential": 25,
    "road": 25,
    "living_street": 15,
    "service": 15,
    "track": 15,
}
WALK_ONLY = {"footway", "path", "pedestrian", "steps", "cycleway", "bridleway"}
MAJOR = {
    "motorway",
    "motorway_link",
    "trunk",
    "trunk_link",
    "primary",
    "primary_link",
    "secondary",
    "secondary_link",
    "tertiary",
    "tertiary_link",
}
NO_WALK = {"motorway", "motorway_link"}
BUS_FACTOR = 0.65  # bus speed as a share of car speed on main roads
WALK_KMH = 4.5
RAIL_KMH = 45.0  # average including stops
FERRY_KMH = 12.0
FERRY_WAIT_S = 30 * 60
BUS_WAIT_S = 10 * 60
RAIL_WAIT_S = 15 * 60
STATION_SNAP_M = 300.0
STATION_LINK_M = 1000.0
GRID_STEP = 0.01
SNAP_MAX_M = 25000.0  # cells further than this from any usable road stay unreached
FAR_M = 5000.0  # cells further than this are flagged "far from any mapped road"
FAR_ACCESS_S = 3600.0  # ... and so are cells whose own access leg (walk + minor roads) exceeds 1 h
SAMPLE_M = 100.0  # spacing of the snapping points along roads
CHAIN_BREAK_M = 1000.0  # keep a graph node at least every ~1 km along main roads

TAXI_MIN = 20.0  # added to observed airborne time (first to last seen) for gate to gate; assumption
FLIGHT_KMH = 800.0
FLIGHT_FIXED_MIN = 30.0
CONNECTION_MIN = 120.0
DEPARTURE_MIN = 120.0
ARRIVAL_MIN = 60.0
GROUND_KMH = 60.0
GROUND_DETOUR = 1.3
GROUND_MAX_KM = 1500.0
WORLD_STEP = 0.25
ORIGIN = {"name": "Colombo (Fort)", "lon": 79.8478, "lat": 6.9344}
ORIGIN_AIRPORT = "CMB"

ASSUMPTIONS: dict[str, Any] = {
    "car_kmh_by_road_class": CAR_KMH,
    "car_maxspeed": "a tagged maxspeed lowers the class speed, never raises it",
    "bus_share_of_car_speed": BUS_FACTOR,
    "bus_roads": "tertiary and above (incl. expressways)",
    "bus_wait_min": BUS_WAIT_S / 60,
    "rail_kmh_average": RAIL_KMH,
    "rail_wait_min": RAIL_WAIT_S / 60,
    "walk_kmh": WALK_KMH,
    "ferry_kmh": FERRY_KMH,
    "ferry_wait_min": FERRY_WAIT_S / 60,
    "off_network_walk": f"straight line at {WALK_KMH} km/h to the nearest point on a road, up "
    f"to {SNAP_MAX_M / 1000:.0f} km; cells more than {FAR_M / 1000:.0f} km from any mapped road, "
    f"or more than {FAR_ACCESS_S / 3600:.0f} h from the main network by their own access leg, "
    "are hatched",
    "traffic": "typical traffic folded into the fitted factors and a congestion term that "
    "grows with street density (not on expressways); no time-of-day",
    "timetables": "none: no open bus or rail timetable exists for Sri Lanka (D-052)",
    "flight_time": "observed median airborne time (OpenSky, November 2019) + taxi allowance "
    "where the pair was observed; otherwise a distance rule fitted to observed flights",
    "taxi_min": TAXI_MIN,
    "connection_min": CONNECTION_MIN,
    "departure_min": DEPARTURE_MIN,
    "arrival_min": ARRIVAL_MIN,
    "ground_kmh": GROUND_KMH,
    "ground_detour_factor": GROUND_DETOUR,
    "ground_max_km": GROUND_MAX_KM,
    "world_origin": ORIGIN,
}

SOURCES = {
    "osm": ("osm", "osm-sri-lanka", "sri-lanka-latest.osm.pbf"),
    "airports": ("ourairports", "ourairports", "airports.csv"),
    "routes": ("openflights", "openflights-routes", "routes.dat"),
    "opensky": ("opensky", "opensky-flightlist", "flightlist_20191101_20191130.csv.gz"),
    "ne_countries": ("natural-earth", "natural-earth", "ne_50m_admin_0_countries.zip"),
    "ne_land": ("natural-earth", "natural-earth", "ne_50m_land.zip"),
    "ne_places": ("natural-earth", "natural-earth", "ne_110m_populated_places.zip"),
}
# Used when snapshotted; the build goes on without them
WORLD_CITY_LIMIT = 4000

SOURCES_OPTIONAL = {
    "ne_places_10m": ("natural-earth", "natural-earth", "ne_10m_populated_places_simple.zip"),
    "ne_relief": ("natural-earth", "natural-earth", "SR_50M.zip"),
}
SOURCE_INFO = {
    "ne_places_10m": {
        "title": "Natural Earth 1:10m populated places (simple)",
        "publisher": "Natural Earth",
        "licence": "Public domain",
        "attribution": "Made with Natural Earth",
        "landing": "https://www.naturalearthdata.com/",
        "used_for": "City labels on the world map and cartograms (more appear as you zoom in)",
    },
    "ne_relief": {
        "title": "Natural Earth 1:50m shaded relief",
        "publisher": "Natural Earth",
        "licence": "Public domain",
        "attribution": "Made with Natural Earth",
        "landing": "https://www.naturalearthdata.com/",
        "used_for": "Terrain shading on the world terrain views (decoration only)",
    },
    "dem": {
        "title": "Copernicus DEM GLO-30",
        "publisher": "European Space Agency / Copernicus (via AWS Open Data)",
        "licence": "ESA licence for Copernicus Contributing Mission data: non-commercial; "
        "published here only as a 330 m shaded relief (an Altered Product, §3.8.1.7)",
        "attribution": "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 "
        "provided under COPERNICUS by the European Union and ESA; all rights reserved.",
        "landing": "https://registry.opendata.aws/copernicus-dem/",
        "used_for": "Terrain shading on the Sri Lanka terrain views (decoration only)",
    },
    "ne_places": {
        "title": "Natural Earth 1:110m populated places",
        "publisher": "Natural Earth",
        "licence": "Public domain",
        "attribution": "Made with Natural Earth",
        "landing": "https://www.naturalearthdata.com/",
        "used_for": "Major city labels on the world map and cartogram",
    },
    "osm": {
        "title": "OpenStreetMap extract for Sri Lanka (roads, railways, stations, ferries)",
        "publisher": "OpenStreetMap contributors, via Geofabrik",
        "licence": "ODbL 1.0",
        "attribution": "© OpenStreetMap contributors",
        "landing": "https://www.openstreetmap.org/copyright",
        "used_for": "Sri Lanka car and public-transport times; Colombo to the airport; "
        "city and town labels (place=city|town)",
    },
    "airports": {
        "title": "OurAirports airports table",
        "publisher": "OurAirports",
        "licence": "Public domain",
        "attribution": "OurAirports (ourairports.com)",
        "landing": "https://ourairports.com/data/",
        "used_for": "Airport positions for the world map",
    },
    "routes": {
        "title": "OpenFlights route database (last updated June 2014)",
        "publisher": "OpenFlights",
        "licence": "ODbL 1.0",
        "attribution": "OpenFlights (openflights.org)",
        "landing": "https://openflights.org/data.php",
        "used_for": "Direct routes only where OpenSky did not cover one of the two airports "
        "(coverage gaps, including Colombo); 2014 network",
    },
    "opensky": {
        "title": "OpenSky Network flight list, November 2019 (version 21.09)",
        "publisher": "The OpenSky Network (Schäfer, Strohmeier, Lenders, Martinovic, Wilhelm, "
        "Olive)",
        "licence": "CC BY 4.0",
        "attribution": "The OpenSky Network, Crowdsourced air traffic data 2020, version 21.09 "
        "(doi:10.5281/zenodo.5557026)",
        "landing": "https://zenodo.org/records/5557026",
        "used_for": "Observed routes (flown at least weekly in November 2019) and observed flight "
        "times; the distance rule for other flights is fitted to them",
    },
    "ne_countries": {
        "title": "Natural Earth 1:50m admin-0 countries",
        "publisher": "Natural Earth",
        "licence": "Public domain",
        "attribution": "Made with Natural Earth",
        "landing": "https://www.naturalearthdata.com/",
        "used_for": "Country borders, names and label points on the world map and cartogram",
    },
    "ne_land": {
        "title": "Natural Earth 1:50m land",
        "publisher": "Natural Earth",
        "licence": "Public domain",
        "attribution": "Made with Natural Earth",
        "landing": "https://www.naturalearthdata.com/",
        "used_for": "Which world cells are land",
    },
}


# --- Snapshots ---------------------------------------------------------------------------------


@dataclass
class Snap:
    key: str
    url: str
    retrieved_at: str
    sha256: str
    licence_note: str


def latest_snapshot(storage: Storage, source: str, dataset: str, filename: str) -> Snap:
    metas = [
        k for k in storage.list(f"raw/{source}/{dataset}") if k.endswith(f"/{filename}.meta.json")
    ]
    if not metas:
        raise FileNotFoundError(
            f"no snapshot of {filename} under raw/{source}/{dataset}; run `slf spatial snapshot "
            f"--only {dataset}`"
        )
    meta = json.loads(storage.get(sorted(metas)[-1]))
    return Snap(
        meta["key"], meta["url"], meta["retrieved_at"], meta["sha256"], meta["licence_note"]
    )


def _tiles_snap(storage: Storage, keys: list[str]) -> Snap:
    """One source entry for a set of tile snapshots: the earliest retrieval, and a sha256 over
    the tiles' own sha256 values (each tile keeps its own .meta.json)."""
    metas = [json.loads(storage.get(f"{k}.meta.json")) for k in keys]
    joined = "".join(sorted(m["sha256"] for m in metas)).encode()
    first = min(metas, key=lambda m: m["retrieved_at"])
    return Snap(
        f"{keys[0].rsplit('/', 2)[0]}/ ({len(keys)} tiles)",
        "https://registry.opendata.aws/copernicus-dem/",
        first["retrieved_at"],
        hashlib.sha256(joined).hexdigest(),
        first.get("licence_note", ""),
    )


def local_path(storage: Storage, key: str, tmp: Path) -> Path:
    if isinstance(storage, LocalStorage):
        return storage.root / key
    path = tmp / Path(key).name
    path.write_bytes(storage.get(key))
    return path


# --- Geometry helpers --------------------------------------------------------------------------

EARTH_R_M = 6371008.8


def haversine_m(lon1: Any, lat1: Any, lon2: Any, lat2: Any) -> Any:
    lon1, lat1, lon2, lat2 = (
        np.radians(np.asarray(v, dtype=float)) for v in (lon1, lat1, lon2, lat2)
    )
    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * EARTH_R_M * np.arcsin(np.sqrt(np.minimum(a, 1.0)))


def _to_xy(lon: Any, lat: Any) -> np.ndarray:
    """Local metres (equirectangular around Sri Lanka); good to well under 1% for snapping."""
    lat0 = math.radians(7.8)
    x = np.radians(np.asarray(lon, dtype=float)) * EARTH_R_M * math.cos(lat0)
    y = np.radians(np.asarray(lat, dtype=float)) * EARTH_R_M
    return np.column_stack([x, y])


# --- Road graph --------------------------------------------------------------------------------


def parse_maxspeed(value: str | None) -> float | None:
    if not value:
        return None
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*(mph)?", value)
    if not m:
        return None
    speed = float(m.group(1))
    return speed * 1.609 if m.group(2) else speed


@dataclass
class WayRule:
    car_kmh: float | None  # None: no cars
    walk: bool
    major: bool
    oneway: int  # 0 both, 1 forward, -1 backward (for cars and buses)
    kind: str  # road | rail | ferry
    cls: str = ""  # OSM highway value
    cap: float | None = None  # tagged maxspeed, km/h


def way_rule(tags: dict[str, str]) -> WayRule | None:
    """How a way may be used, or None when it is not part of the network."""
    if tags.get("route") == "ferry":
        return WayRule(None, True, True, 0, "ferry")
    rail = tags.get("railway")
    if rail == "rail" and tags.get("service") not in {"yard", "siding", "spur", "crossover"}:
        return WayRule(None, False, True, 0, "rail")
    hw = tags.get("highway")
    if hw is None or (hw not in CAR_KMH and hw not in WALK_ONLY):
        return None
    car: float | None = CAR_KMH.get(hw)
    cap = parse_maxspeed(tags.get("maxspeed"))
    cap = cap if cap is not None and cap >= 5 else None
    if car is not None and cap is not None and cap < car:
        car = cap
    no_motor = {"no", "private"}
    if tags.get("access") in no_motor and tags.get("motor_vehicle") not in {"yes", "designated"}:
        car = None
    if tags.get("motor_vehicle") in no_motor or tags.get("motorcar") in no_motor:
        car = None
    walk = hw not in NO_WALK and tags.get("foot") not in {"no", "private"}
    if tags.get("access") in no_motor and tags.get("foot") not in {"yes", "designated"}:
        walk = walk and hw in WALK_ONLY
    ow = tags.get("oneway", "")
    oneway = 0
    if ow in {"yes", "1", "true"} or (
        ow == "" and (tags.get("junction") in {"roundabout", "circular"} or hw == "motorway")
    ):
        oneway = 1
    elif ow == "-1":
        oneway = -1
    if car is None and not walk:
        return None
    return WayRule(car, walk, hw in MAJOR, oneway, "road", hw, cap)


@dataclass
class Segments:
    """Edges between junctions of the full network (float seconds, inf = not allowed)."""

    u: list[int] = field(default_factory=list)
    v: list[int] = field(default_factory=list)
    car_f: list[float] = field(default_factory=list)
    car_b: list[float] = field(default_factory=list)
    bus_f: list[float] = field(default_factory=list)
    bus_b: list[float] = field(default_factory=list)
    walk: list[float] = field(default_factory=list)
    rail: list[float] = field(default_factory=list)
    major: list[bool] = field(default_factory=list)
    length: list[float] = field(default_factory=list)
    cls: list[str] = field(default_factory=list)  # highway value, or "" for rail and ferry
    cap: list[float] = field(default_factory=list)  # tagged maxspeed km/h, nan when none
    mx: list[float] = field(default_factory=list)  # midpoint of the stretch (lon, lat)
    my: list[float] = field(default_factory=list)


INF = math.inf


def segment_times(
    rule: WayRule, length_m: float
) -> tuple[float, float, float, float, float, float]:
    """(car_f, car_b, bus_f, bus_b, walk, rail) seconds for one stretch of a way."""
    if rule.kind == "ferry":
        t = length_m / (FERRY_KMH / 3.6) + FERRY_WAIT_S
        return t, t, t, t, t, INF
    if rule.kind == "rail":
        return INF, INF, INF, INF, INF, length_m / (RAIL_KMH / 3.6)
    car_f = car_b = bus_f = bus_b = INF
    if rule.car_kmh is not None:
        t = length_m / (rule.car_kmh / 3.6)
        car_f = t if rule.oneway >= 0 else INF
        car_b = t if rule.oneway <= 0 else INF
        if rule.major:
            tb = length_m / (rule.car_kmh * BUS_FACTOR / 3.6)
            bus_f = tb if rule.oneway >= 0 else INF
            bus_b = tb if rule.oneway <= 0 else INF
    walk = length_m / (WALK_KMH / 3.6) if rule.walk else INF
    return car_f, car_b, bus_f, bus_b, walk, INF


@dataclass
class Network:
    node_ids: np.ndarray  # OSM ids, index = node index
    lon: np.ndarray
    lat: np.ndarray
    seg: Segments
    stations: list[tuple[str, float, float]]  # name, lon, lat
    places: list[dict[str, Any]]  # OSM place nodes (PLACE_KINDS): name, lon, lat, kind, population
    stats: dict[str, Any]
    samples: np.ndarray = field(default_factory=lambda: np.zeros((0, 4)))  # see read_osm


def read_osm(path: Path) -> Network:
    import importlib

    # pyosmium's type stubs do not describe FileProcessor's mixed object stream; treat as Any.
    osmium: Any = importlib.import_module("osmium")
    ways: list[tuple[WayRule, np.ndarray, np.ndarray, np.ndarray]] = []
    stations: list[tuple[str, float, float]] = []
    places: list[dict[str, Any]] = []
    dropped: dict[str, int] = {}
    use: dict[int, int] = {}
    processor = (
        osmium.FileProcessor(str(path), osmium.osm.NODE | osmium.osm.WAY)
        .with_locations()
        .with_filter(
            osmium.filter.KeyFilter("highway", "railway", "route", "public_transport", "place")
        )
    )
    obj: Any
    for obj in processor:
        tags = {t.k: t.v for t in obj.tags}
        if isinstance(obj, osmium.osm.Node):
            if tags.get("place") in PLACE_KINDS and (tags.get("name:en") or tags.get("name")):
                pop = re.sub(r"[^0-9]", "", tags.get("population", ""))
                places.append(
                    {
                        "name": tags.get("name:en") or tags["name"],
                        "lon": round(obj.location.lon, 5),
                        "lat": round(obj.location.lat, 5),
                        "kind": tags["place"],
                        "population": int(pop) if pop else None,
                    }
                )
            if tags.get("railway") in {"station", "halt"} and tags.get("station") not in {
                "subway",
                "light_rail",
                "monorail",
            }:
                loc = obj.location
                stations.append((tags.get("name:en") or tags.get("name") or "", loc.lon, loc.lat))
            continue
        if not isinstance(obj, osmium.osm.Way):
            continue
        rule = way_rule(tags)
        if rule is None:
            key = tags.get("highway") or tags.get("railway") or tags.get("route") or "?"
            dropped[key] = dropped.get(key, 0) + 1
            continue
        refs = np.fromiter((n.ref for n in obj.nodes), dtype=np.int64)
        if len(refs) < 2:
            continue
        lons = np.fromiter((n.lon for n in obj.nodes), dtype=np.float64)
        lats = np.fromiter((n.lat for n in obj.nodes), dtype=np.float64)
        ways.append((rule, refs, lons, lats))
        for i, r in enumerate(refs.tolist()):
            # endpoints count twice so they always end a segment
            use[r] = use.get(r, 0) + (2 if i in (0, len(refs) - 1) else 1)
    index: dict[int, int] = {}
    ids: list[int] = []
    lon: list[float] = []
    lat: list[float] = []
    seg = Segments()
    # Points every SAMPLE_M along each segment (interior only), so cells snap to the road line
    # rather than only to its junctions: segment index, fraction along, lon, lat.
    samples: list[np.ndarray] = []

    def node(ref: int, x: float, y: float) -> int:
        i = index.get(ref)
        if i is None:
            i = len(ids)
            index[ref] = i
            ids.append(ref)
            lon.append(x)
            lat.append(y)
        return i

    for rule, refs, lons, lats in ways:
        steps = haversine_m(lons[:-1], lats[:-1], lons[1:], lats[1:])
        start = 0
        acc = 0.0
        for k in range(1, len(refs)):
            acc += float(steps[k - 1])
            if k == len(refs) - 1 or use[int(refs[k])] > 1:
                a = node(int(refs[start]), float(lons[start]), float(lats[start]))
                b = node(int(refs[k]), float(lons[k]), float(lats[k]))
                if a != b:
                    if acc > SAMPLE_M:
                        samples.append(
                            _samples(
                                len(seg.u), lons[start : k + 1], lats[start : k + 1], steps[start:k]
                            )
                        )
                    cf, cb, bf, bb, w, r = segment_times(rule, acc)
                    seg.u.append(a)
                    seg.v.append(b)
                    seg.car_f.append(cf)
                    seg.car_b.append(cb)
                    seg.bus_f.append(bf)
                    seg.bus_b.append(bb)
                    seg.walk.append(w)
                    seg.rail.append(r)
                    seg.major.append(rule.major)
                    seg.length.append(acc)
                    seg.cls.append(rule.cls)
                    seg.cap.append(rule.cap if rule.cap is not None else math.nan)
                    mid = (start + k) // 2
                    seg.mx.append(float(lons[mid]))
                    seg.my.append(float(lats[mid]))
                start = k
                acc = 0.0
    stats = {
        "ways_kept": len(ways),
        "ways_dropped_by_tag": dict(sorted(dropped.items(), key=lambda kv: -kv[1])),
        "full_nodes": len(ids),
        "full_segments": len(seg.u),
        "stations_tagged": len(stations),
        "places_tagged": len(places),
    }
    return Network(
        np.array(ids, dtype=np.int64),
        np.array(lon),
        np.array(lat),
        seg,
        stations,
        places,
        stats,
        np.vstack(samples) if samples else np.zeros((0, 4)),
    )


def _samples(seg_index: int, lons: np.ndarray, lats: np.ndarray, steps: np.ndarray) -> np.ndarray:
    """Interior points every SAMPLE_M along one segment: rows of (segment, fraction, lon, lat)."""
    cum = np.concatenate([[0.0], np.cumsum(steps)])
    total = float(cum[-1])
    at = np.arange(SAMPLE_M, total, SAMPLE_M)
    x = np.interp(at, cum, lons)
    y = np.interp(at, cum, lats)
    return np.column_stack([np.full(len(at), seg_index, dtype=float), at / total, x, y])


# --- Browser graph (main roads, rail, ferries; degree-2 chains contracted) ----------------------


@dataclass
class Graph:
    """Directed edges, CSR order. Seconds as uint16, NO = not allowed."""

    lon: np.ndarray
    lat: np.ndarray
    full_index: np.ndarray  # node index in the full network
    station: np.ndarray  # uint8
    offsets: np.ndarray
    targets: np.ndarray
    car: np.ndarray
    bus: np.ndarray
    walk: np.ndarray
    rail: np.ndarray
    clipped: int = 0


def _u16(values: Iterable[float]) -> tuple[np.ndarray, int]:
    arr = np.array(list(values), dtype=np.float64)
    finite = np.isfinite(arr)
    clipped = int(np.sum(finite & (arr >= NO)))
    out = np.full(arr.shape, NO, dtype=np.uint16)
    out[finite] = np.minimum(np.round(arr[finite]), NO - 1).astype(np.uint16)
    return out, clipped


def build_graph(net: Network) -> tuple[Graph, dict[str, Any]]:
    s = net.seg
    keep = [i for i in range(len(s.u)) if s.major[i] or math.isfinite(s.rail[i])]
    # Undirected adjacency of the major subgraph: edge id -> (u, v)
    adj: dict[int, list[int]] = {}
    for e in keep:
        adj.setdefault(s.u[e], []).append(e)
        adj.setdefault(s.v[e], []).append(e)

    # Stations: snap to the nearest rail node
    rail_nodes = sorted(
        {s.u[e] for e in keep if math.isfinite(s.rail[e])}
        | {s.v[e] for e in keep if math.isfinite(s.rail[e])}
    )
    road_nodes = sorted(
        {s.u[e] for e in keep if not math.isfinite(s.rail[e])}
        | {s.v[e] for e in keep if not math.isfinite(s.rail[e])}
    )
    from scipy.spatial import KDTree

    station_nodes: set[int] = set()
    unsnapped = 0
    if rail_nodes and net.stations:
        tree = KDTree(_to_xy(net.lon[rail_nodes], net.lat[rail_nodes]))
        pts = _to_xy([p[1] for p in net.stations], [p[2] for p in net.stations])
        dist, idx = tree.query(pts)
        for d, i in zip(np.atleast_1d(dist).tolist(), np.atleast_1d(idx).tolist(), strict=True):
            if d <= STATION_SNAP_M:
                station_nodes.add(rail_nodes[int(i)])
            else:
                unsnapped += 1

    # Contract degree-2 nodes into chains
    def kind(e: int) -> tuple[bool, ...]:
        return (
            math.isfinite(s.rail[e]),
            math.isfinite(s.walk[e]),
            math.isfinite(s.car_f[e]) or math.isfinite(s.car_b[e]),
            math.isfinite(s.bus_f[e]) or math.isfinite(s.bus_b[e]),
        )

    # Keep junctions, dead ends, stations, and any node where the usable modes change
    keep_node = {
        n for n, es in adj.items() if len(es) != 2 or kind(es[0]) != kind(es[1])
    } | station_nodes
    used: set[int] = set()
    chains: list[
        tuple[int, int, list[float]]
    ] = []  # a, b, [car_f, car_b, bus_f, bus_b, walk, rail]

    def other(e: int, n: int) -> int:
        return s.v[e] if s.u[e] == n else s.u[e]

    def times(e: int, frm: int) -> list[float]:
        fwd = s.u[e] == frm
        return [
            s.car_f[e] if fwd else s.car_b[e],
            s.car_b[e] if fwd else s.car_f[e],
            s.bus_f[e] if fwd else s.bus_b[e],
            s.bus_b[e] if fwd else s.bus_f[e],
            s.walk[e],
            s.rail[e],
        ]

    def walk_chain(start: int, e0: int) -> None:
        acc = times(e0, start)
        used.add(e0)
        cur = other(e0, start)
        prev_e = e0
        metres = s.length[e0]
        while cur not in keep_node and metres < CHAIN_BREAK_M:
            nxt = [e for e in adj[cur] if e != prev_e]
            if not nxt or nxt[0] in used:
                break
            e = nxt[0]
            t = times(e, cur)
            acc = [a + b for a, b in zip(acc, t, strict=True)]
            used.add(e)
            prev_e = e
            metres += s.length[e]
            cur = other(e, cur)
        if cur not in keep_node:
            keep_node.add(cur)
            pending.append(cur)
        if cur != start:
            chains.append((start, cur, acc))

    pending: list[int] = sorted(keep_node)

    def drain() -> None:
        while pending:
            n = pending.pop()
            for e in adj.get(n, []):
                if e not in used:
                    walk_chain(n, e)

    drain()
    for e in keep:  # pure loops with no kept node
        if e not in used:
            keep_node.add(s.u[e])
            pending.append(s.u[e])
            drain()

    # Station access: walk link from each station to the nearest main-road node
    links = 0
    if road_nodes and station_nodes:
        tree = KDTree(_to_xy(net.lon[road_nodes], net.lat[road_nodes]))
        for st in sorted(station_nodes):
            d, i = tree.query(_to_xy([net.lon[st]], [net.lat[st]])[0])
            if d <= STATION_LINK_M and road_nodes[int(i)] != st:
                w = float(d) / (WALK_KMH / 3.6)
                road = road_nodes[int(i)]
                keep_node.add(road)
                chains.append((st, road, [INF, INF, INF, INF, w, INF]))
                links += 1

    nodes = sorted({a for a, _, _ in chains} | {b for _, b, _ in chains})
    pos = {n: i for i, n in enumerate(nodes)}
    directed: list[tuple[int, int, float, float, float, float]] = []
    for a, b, t in chains:
        cf, cb, bf, bb, w, r = t
        directed.append((pos[a], pos[b], cf, bf, w, r))
        directed.append((pos[b], pos[a], cb, bb, w, r))
    directed = [d for d in directed if any(math.isfinite(x) for x in d[2:])]
    directed.sort(key=lambda d: (d[0], d[1]))
    n = len(nodes)
    offsets = np.zeros(n + 1, dtype=np.uint32)
    for d in directed:
        offsets[d[0] + 1] += 1
    offsets = np.cumsum(offsets).astype(np.uint32)
    car, c1 = _u16(d[2] for d in directed)
    bus, c2 = _u16(d[3] for d in directed)
    walk, c3 = _u16(d[4] for d in directed)
    rail, c4 = _u16(d[5] for d in directed)
    full_index = np.array(nodes, dtype=np.int64)
    station = np.array([1 if x in station_nodes else 0 for x in nodes], dtype=np.uint8)
    g = Graph(
        lon=net.lon[full_index],
        lat=net.lat[full_index],
        full_index=full_index,
        station=station,
        offsets=offsets,
        targets=np.array([d[1] for d in directed], dtype=np.uint32),
        car=car,
        bus=bus,
        walk=walk,
        rail=rail,
        clipped=c1 + c2 + c3 + c4,
    )
    stats = {
        "graph_nodes": n,
        "graph_edges": len(directed),
        "stations_snapped": len(station_nodes),
        "stations_unsnapped": unsnapped,
        "station_walk_links": links,
        "edges_clipped_at_18h": g.clipped,
    }
    return g, stats


# --- Shortest paths (Python reference; the browser runs the same algorithm) ---------------------


def dijkstra_car(g: Graph, source: int) -> np.ndarray:
    return _dijkstra(g, source, g.car)


def _dijkstra(g: Graph, source: int, weight: np.ndarray) -> np.ndarray:
    n = len(g.lon)
    dist = np.full(n, np.inf)
    dist[source] = 0.0
    heap = [(0.0, source)]
    off, tgt = g.offsets, g.targets
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for k in range(int(off[u]), int(off[u + 1])):
            w = int(weight[k])
            if w == NO:
                continue
            v = int(tgt[k])
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    return dist


def dijkstra_transit(g: Graph, source: int) -> np.ndarray:
    """Layered search: state 0 on foot, 1 on a bus, 2 on a train.

    Boarding a bus costs BUS_WAIT_S at any node with a bus edge; boarding a train costs
    RAIL_WAIT_S at a station; getting off is free (to foot). Returns the best time per node.
    """
    n = len(g.lon)
    dist = np.full(3 * n, np.inf)
    dist[source] = 0.0
    heap = [(0.0, source)]
    off, tgt = g.offsets, g.targets
    has_bus = np.zeros(n, dtype=bool)
    for u in range(n):
        lo, hi = int(off[u]), int(off[u + 1])
        if hi > lo and np.any(g.bus[lo:hi] != NO):
            has_bus[u] = True
    while heap:
        d, s = heapq.heappop(heap)
        if d > dist[s]:
            continue
        layer, u = divmod(s, n)
        moves: list[tuple[int, float]] = []
        if layer == 0:
            if has_bus[u]:
                moves.append((n + u, BUS_WAIT_S))
            if g.station[u]:
                moves.append((2 * n + u, RAIL_WAIT_S))
        else:
            moves.append((u, 0.0))
        weight = (g.walk, g.bus, g.rail)[layer]
        for k in range(int(off[u]), int(off[u + 1])):
            w = int(weight[k])
            if w != NO:
                moves.append((layer * n + int(tgt[k]), float(w)))
        for t, w in moves:
            nd = d + w
            if nd < dist[t]:
                dist[t] = nd
                heapq.heappush(heap, (nd, t))
    return dist.reshape(3, n).min(axis=0)


# --- Display grid ------------------------------------------------------------------------------


@dataclass
class Grid:
    lon0: float
    lat0: float
    step: float
    ncols: int
    nrows: int
    cell: np.ndarray  # uint32 row * ncols + col
    car_node: np.ndarray  # uint32, 0xFFFFFFFF = unreachable
    car_s: np.ndarray  # uint16
    walk_node: np.ndarray
    walk_s: np.ndarray
    far: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.uint8))  # > FAR_M


def _access(
    net: Network, g: Graph, weight: str, sources_mask: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """For every full-network node: seconds to the nearest source graph node, and which one."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra

    s = net.seg
    u = np.array(s.u)
    v = np.array(s.v)
    w = np.minimum(np.array(s.car_f), np.array(s.car_b)) if weight == "car" else np.array(s.walk)
    ok = np.isfinite(w)
    n = len(net.lon)
    mat = coo_matrix((np.maximum(w[ok], 0.01), (u[ok], v[ok])), shape=(n, n)).tocsr()
    sources = g.full_index[sources_mask]
    dist, _, src = dijkstra(
        mat, directed=False, indices=sources, min_only=True, return_predecessors=True
    )
    pos = {int(f): i for i, f in enumerate(g.full_index.tolist())}
    which = np.array([pos.get(int(x), -1) if x >= 0 else -1 for x in src], dtype=np.int64)
    return dist, which


def main_component(g: Graph, mode: str) -> np.ndarray:
    """Nodes in the largest connected piece of the browser graph for a mode (car, or transit:
    walk, bus and rail edges together). Cells snap only to these, so a click never starts on a
    fragment of main road that is joined to the rest only by minor roads."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    n = len(g.lon)
    src = np.repeat(np.arange(n), np.diff(g.offsets.astype(np.int64)))
    tgt = g.targets.astype(np.int64)
    ok = g.car != NO if mode == "car" else (g.walk != NO) | (g.bus != NO) | (g.rail != NO)
    mat = coo_matrix((np.ones(int(ok.sum())), (src[ok], tgt[ok])), shape=(n, n))
    _, label = connected_components(mat, directed=False)
    sizes = np.bincount(label)
    return label == int(np.argmax(sizes))


def land_cells(country: Any, cx: np.ndarray, cy: np.ndarray, step: float) -> np.ndarray:
    """A cell is land when its centre or any of four inner points is on land, so coastal and
    lagoon-edge cells are kept."""
    from shapely import contains_xy

    land = np.zeros(len(cx), dtype=bool)
    for dx, dy in [(0, 0), (-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3), (0.3, 0.3)]:
        land |= contains_xy(country, cx + dx * step, cy + dy * step)
    return land


def snap_points(
    net: Network, dist: np.ndarray, which: np.ndarray, w: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Points on usable roads (junctions plus SAMPLE_M points along segments) with the seconds
    from each to the browser graph and the graph node reached: lon, lat, seconds, node."""
    s = net.seg
    u = np.array(s.u, dtype=np.int64)
    v = np.array(s.v, dtype=np.int64)
    ok = np.isfinite(w)
    ends = np.unique(np.concatenate([u[ok], v[ok]]))
    lon = [net.lon[ends]]
    lat = [net.lat[ends]]
    secs = [dist[ends]]
    node = [which[ends]]
    if len(net.samples):
        sm = net.samples
        e = sm[:, 0].astype(np.int64)
        keep = ok[e]
        e, f = e[keep], sm[keep, 1]
        via_u = dist[u[e]] + f * w[e]
        via_v = dist[v[e]] + (1 - f) * w[e]
        lon.append(sm[keep, 2])
        lat.append(sm[keep, 3])
        secs.append(np.minimum(via_u, via_v))
        node.append(np.where(via_u <= via_v, which[u[e]], which[v[e]]))
    lo, la, se, no = (np.concatenate(x) for x in (lon, lat, secs, node))
    good = np.isfinite(se) & (no >= 0)
    return lo[good], la[good], se[good], no[good]


def _walk_on_land(
    country: Any, cx: np.ndarray, cy: np.ndarray, px: np.ndarray, py: np.ndarray, d_m: np.ndarray
) -> np.ndarray:
    """False where a straight access walk longer than 1 km leaves the land (plus ~300 m)."""
    from shapely import contains, linestrings

    ok = np.ones(len(cx), dtype=bool)
    long = np.flatnonzero(np.isfinite(d_m) & (d_m > 1000))
    if len(long):
        lines = linestrings(
            np.stack(
                [np.column_stack([cx[long], px[long]]), np.column_stack([cy[long], py[long]])], -1
            )
        )
        ok[long] = contains(country.buffer(0.003), lines)
    return ok


def build_grid(net: Network, g: Graph, country: Any) -> tuple[Grid, dict[str, Any]]:
    from scipy.spatial import KDTree

    minx, miny, maxx, maxy = country.bounds
    lon0 = math.floor(minx / GRID_STEP) * GRID_STEP
    lat0 = math.floor(miny / GRID_STEP) * GRID_STEP
    ncols = math.ceil((maxx - lon0) / GRID_STEP)
    nrows = math.ceil((maxy - lat0) / GRID_STEP)
    cols, rows = np.meshgrid(np.arange(ncols), np.arange(nrows))
    cx = lon0 + (cols.ravel() + 0.5) * GRID_STEP
    cy = lat0 + (rows.ravel() + 0.5) * GRID_STEP
    land = land_cells(country, cx, cy, GRID_STEP)
    cell = np.flatnonzero(land).astype(np.uint32)
    cx, cy = cx[land], cy[land]

    n_graph = len(g.lon)
    has = {"car": np.zeros(n_graph, bool), "walk": np.zeros(n_graph, bool)}
    for k in range(n_graph):
        lo, hi = int(g.offsets[k]), int(g.offsets[k + 1])
        if hi > lo:
            has["car"][k] = bool(np.any(g.car[lo:hi] != NO))
            has["walk"][k] = bool(np.any(g.bus[lo:hi] != NO))  # bus stops: any bus-road node
    out: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    far = np.zeros(len(cell), dtype=bool)
    stats: dict[str, Any] = {"grid_cells_land": len(cell)}
    s = net.seg
    for mode in ("car", "walk"):
        main = main_component(g, mode)
        stats[f"graph_main_share_{mode}"] = round(float(main.mean()), 4)
        dist, which = _access(net, g, mode, has[mode] & main)
        w = np.minimum(np.array(s.car_f), np.array(s.car_b)) if mode == "car" else np.array(s.walk)
        plon, plat, psec, pnode = snap_points(net, dist, which, w)
        tree = KDTree(_to_xy(plon, plat))
        d_m, idx = tree.query(_to_xy(cx, cy), distance_upper_bound=SNAP_MAX_M)
        hit = np.isfinite(d_m)
        idx = np.where(hit, idx, 0)
        secs = np.where(hit, d_m / (WALK_KMH / 3.6) + psec[idx], np.inf)
        node = np.where(hit, pnode[idx], -1)
        # A long straight walk must stay on land: no walking across the sea to an island
        hit &= _walk_on_land(country, cx, cy, plon[idx], plat[idx], d_m)
        bad = ~hit | (node < 0) | ~np.isfinite(secs) | (secs >= NO)
        node_u = np.where(bad, 0xFFFFFFFF, node).astype(np.uint32)
        secs_u = np.where(bad, NO, np.round(np.nan_to_num(secs, posinf=NO))).astype(np.uint16)
        out[mode] = (node_u, secs_u)
        if mode == "car":
            far = hit & ((d_m > FAR_M) | (secs > FAR_ACCESS_S))
        stats[f"unreachable_{mode}"] = int(bad.sum())
        stats[f"unreachable_{mode}_far_from_road"] = int((~hit).sum())
        stats[f"unreachable_{mode}_cells"] = [
            [round(float(x), 3), round(float(y), 3)] for x, y in zip(cx[bad], cy[bad], strict=True)
        ][:200]
        stats[f"far_{mode}"] = int((hit & ((d_m > FAR_M) | (secs > FAR_ACCESS_S))).sum())
        stats[f"access_{mode}_median_min"] = round(float(np.median(secs[~bad])) / 60, 1)
    grid = Grid(
        lon0,
        lat0,
        GRID_STEP,
        ncols,
        nrows,
        cell,
        out["car"][0],
        out["car"][1],
        *out["walk"],
        far=far.astype(np.uint8),
    )
    return grid, stats


def cell_times(grid: Grid, node_time: np.ndarray, mode: str) -> np.ndarray:
    node = grid.car_node if mode == "car" else grid.walk_node
    secs = grid.car_s if mode == "car" else grid.walk_s
    t = np.full(len(node), np.inf)
    ok = node != 0xFFFFFFFF
    t[ok] = node_time[node[ok].astype(np.int64)] + secs[ok]
    return t


def nearest_cell(grid: Grid, lon: float, lat: float) -> int:
    """Index of the land cell containing (lon, lat), or of the nearest land cell."""
    col = int((lon - grid.lon0) / grid.step)
    row = int((lat - grid.lat0) / grid.step)
    want = row * grid.ncols + col
    i = int(np.searchsorted(grid.cell, want))
    if i < len(grid.cell) and int(grid.cell[i]) == want:
        return i
    rows = (grid.cell // grid.ncols).astype(np.int64)
    cols = (grid.cell % grid.ncols).astype(np.int64)
    return int(np.argmin((rows - row) ** 2 + (cols - col) ** 2))


def times_from(grid: Grid, g: Graph, lon: float, lat: float, mode: str) -> np.ndarray:
    """Seconds from (lon, lat) to every land cell, assuming symmetric access legs."""
    i = nearest_cell(grid, lon, lat)
    node = int((grid.car_node if mode == "car" else grid.walk_node)[i])
    if node == 0xFFFFFFFF:
        return np.full(len(grid.cell), np.inf)
    start = float((grid.car_s if mode == "car" else grid.walk_s)[i])
    node_time = dijkstra_car(g, node) if mode == "car" else dijkstra_transit(g, node)
    return start + cell_times(grid, node_time, mode)


# --- World -------------------------------------------------------------------------------------


@dataclass
class Airport:
    iata: str
    name: str
    lon: float
    lat: float
    country: str
    municipality: str = ""
    icao: str = ""


def read_airports(data: bytes) -> dict[str, Airport]:
    out: dict[str, Airport] = {}
    rank = {"large_airport": 0, "medium_airport": 1, "small_airport": 2}
    best: dict[str, int] = {}
    for row in csv.DictReader(io.StringIO(data.decode("utf-8"))):
        code = (row.get("iata_code") or "").strip()
        kind = row.get("type", "")
        if len(code) != 3 or kind not in rank:
            continue
        if code in best and best[code] <= rank[kind]:
            continue
        best[code] = rank[kind]
        out[code] = Airport(
            code,
            row["name"],
            float(row["longitude_deg"]),
            float(row["latitude_deg"]),
            row["iso_country"],
            row.get("municipality") or "",
            (row.get("icao_code") or row.get("gps_code") or "").strip(),
        )
    return out


def read_routes(data: bytes) -> set[tuple[str, str]]:
    pairs: set[tuple[str, str]] = set()
    for row in csv.reader(io.StringIO(data.decode("utf-8", errors="replace"))):
        if len(row) < 8:
            continue
        src, dst, stops = row[2], row[4], row[7]
        if len(src) == 3 and len(dst) == 3 and stops.strip() == "0" and src != dst:
            pairs.add((src, dst))
    return pairs


def flight_minutes(a: Airport, b: Airport, rule: tuple[float, float] | None = None) -> float:
    """Gate-to-gate minutes from great-circle distance: km / speed + fixed minutes."""
    kmh, fixed = rule or (FLIGHT_KMH, FLIGHT_FIXED_MIN)
    km = float(haversine_m(a.lon, a.lat, b.lon, b.lat)) / 1000
    return km / kmh * 60 + fixed


OPENSKY_MIN_FLIGHTS = 4  # flights in the month for a pair to count as a route (about weekly)


@dataclass
class ObservedFlights:
    pairs: set[tuple[str, str]]  # IATA codes, flown at least OPENSKY_MIN_FLIGHTS times
    minutes: dict[tuple[str, str], float]  # median airborne minutes per pair
    covered: set[str]  # IATA codes of airports OpenSky saw at least one flight at
    rule: tuple[float, float]  # fitted (km/h, fixed minutes) for gate-to-gate time
    stats: dict[str, Any]


def read_opensky(path: Path, airports: dict[str, Airport]) -> ObservedFlights:
    """Observed scheduled flights (flight number present, origin and destination inferred by
    OpenSky) in one month: which pairs are flown, the median airborne time, and a fitted
    distance rule for pairs without an observation."""
    import pandas as pd

    # pandas' stubs do not follow these column operations; treat the frame as Any
    df: Any = pd.read_csv(
        path,
        usecols=["number", "origin", "destination", "firstseen", "lastseen"],
        dtype=str,
    )
    to_iata = {a.icao: c for c, a in airports.items() if a.icao}
    both: Any = pd.concat([df["origin"], df["destination"]])
    seen: Any = both.dropna().map(to_iata).dropna()
    covered = set(seen.unique().tolist())
    ok = df["number"].notna() & df["origin"].notna() & df["destination"].notna()
    df = df[ok & (df["origin"] != df["destination"])].copy()
    df["a"] = df["origin"].map(to_iata)
    df["b"] = df["destination"].map(to_iata)
    df = df.dropna(subset=["a", "b"])
    dur = (
        pd.to_datetime(df["lastseen"], utc=True) - pd.to_datetime(df["firstseen"], utc=True)
    ).dt.total_seconds() / 60
    df["min"] = dur
    df = df[(df["min"] > 10) & (df["min"] < 20 * 60)]
    g: Any = df.groupby(["a", "b"])["min"].agg(["size", "median"])
    g = g[g["size"] >= OPENSKY_MIN_FLIGHTS]
    pairs = {(str(a), str(b)) for a, b in g.index}
    minutes = {(str(a), str(b)): float(m) for (a, b), m in g["median"].items()}
    # Fit gate-to-gate = km / v + fixed on observed pairs (robust: least absolute deviation)
    km = np.array(
        [
            float(haversine_m(airports[a].lon, airports[a].lat, airports[b].lon, airports[b].lat))
            / 1000
            for a, b in minutes
        ]
    )
    obs = np.array(list(minutes.values())) + TAXI_MIN
    rule = _fit_flight_rule(km, obs)
    resid = obs - (km / rule[0] * 60 + rule[1])
    stats = {
        "opensky_flights_scheduled_with_both_ends": len(df),
        "opensky_route_pairs": len(pairs),
        "opensky_airports_covered": len(covered),
        "flight_rule_kmh": round(rule[0], 1),
        "flight_rule_fixed_min": round(rule[1], 1),
        "flight_rule_median_abs_error_min": round(float(np.median(np.abs(resid))), 1),
    }
    return ObservedFlights(pairs, minutes, covered, rule, stats)


def _fit_flight_rule(km: np.ndarray, minutes: np.ndarray) -> tuple[float, float]:
    from scipy.optimize import least_squares

    def resid(x: np.ndarray) -> np.ndarray:
        return minutes - (km / x[0] * 60 + x[1])

    res = least_squares(resid, np.array([800.0, 30.0]), loss="soft_l1", f_scale=10.0)
    return float(res.x[0]), float(res.x[1])


def merge_routes(
    observed: ObservedFlights, openflights: set[tuple[str, str]]
) -> tuple[set[tuple[str, str]], dict[str, int]]:
    """Observed 2019 pairs, plus 2014 OpenFlights pairs where OpenSky did not cover at least one
    of the two airports (a coverage gap, not a closed route; CMB is one such airport). Pairs
    between two covered airports that OpenSky did
    not see flown are dropped as probably discontinued."""
    gap = {(a, b) for a, b in openflights if a not in observed.covered or b not in observed.covered}
    merged = observed.pairs | gap
    return merged, {
        "routes_observed_2019": len(observed.pairs),
        "routes_from_openflights_2014_coverage_gap": len(gap - observed.pairs),
        "routes_openflights_dropped_not_seen": len(openflights - merged),
        "routes_total": len(merged),
    }


def airport_arrivals(
    airports: dict[str, Airport],
    pairs: set[tuple[str, str]],
    origin: str,
    start_min: float,
    observed: ObservedFlights | None = None,
) -> dict[str, tuple[float, int, str]]:
    """Fastest arrival (minutes from leaving the origin city), legs and previous airport."""
    out_edges: dict[str, list[str]] = {}
    for a, b in pairs:
        if a in airports and b in airports:
            out_edges.setdefault(a, []).append(b)
    best: dict[str, tuple[float, int, str]] = {origin: (start_min, 0, "")}
    heap = [(start_min, 0, origin)]
    while heap:
        t, legs, a = heapq.heappop(heap)
        if t > best[a][0]:
            continue
        wait = 0.0 if a == origin else CONNECTION_MIN
        for b in out_edges.get(a, []):
            seen = observed.minutes.get((a, b)) if observed else None
            if seen is not None:
                leg = seen + TAXI_MIN
            else:
                leg = flight_minutes(airports[a], airports[b], observed.rule if observed else None)
            nt = t + wait + leg
            if b not in best or nt < best[b][0]:
                best[b] = (nt, legs + 1, a)
                heapq.heappush(heap, (nt, legs + 1, b))
    return best


def read_zip_shapes(data: bytes, tmp: Path) -> Any:
    import geopandas as gpd

    folder = tmp / hashlib.sha256(data).hexdigest()[:12]
    folder.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        zf.extractall(folder)
    shp = sorted(folder.rglob("*.shp"))[0]
    return gpd.read_file(shp).to_crs(4326)


def world_cells(
    land: Any,
    airports: dict[str, Airport],
    arrivals: dict[str, tuple[float, int, str]],
    lk_country: Any,
    lk_minutes: tuple[np.ndarray, np.ndarray, np.ndarray],
) -> tuple[dict[str, Any], list[str], dict[str, Any]]:
    """Full world rasters: minutes and arrival airport per cell (NO where none or by road in LK)."""
    from shapely import contains_xy

    ncols, nrows = int(360 / WORLD_STEP), int(150 / WORLD_STEP)
    lat0 = -60.0
    cols, rows = np.meshgrid(np.arange(ncols), np.arange(nrows))
    cx = -180 + (cols.ravel() + 0.5) * WORLD_STEP
    cy = lat0 + (rows.ravel() + 0.5) * WORLD_STEP
    geom = land.union_all()
    # A coarse cell counts as land when its centre or any of four inner points is on land
    is_land = np.zeros(len(cx), dtype=bool)
    for dx, dy in [(0, 0), (-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)]:
        is_land |= contains_xy(geom, cx + dx * WORLD_STEP, cy + dy * WORLD_STEP)
    idx = np.flatnonzero(is_land)
    codes = sorted(arrivals)
    alon = np.array([airports[c].lon for c in codes])
    alat = np.array([airports[c].lat for c in codes])
    arr = np.array([arrivals[c][0] for c in codes]) + ARRIVAL_MIN
    best_t = np.full(len(idx), np.inf)
    best_a = np.full(len(idx), -1, dtype=np.int64)
    for lo in range(0, len(idx), 1500):
        part = idx[lo : lo + 1500]
        d = haversine_m(cx[part][:, None], cy[part][:, None], alon[None, :], alat[None, :]) / 1000
        t = arr[None, :] + np.where(d <= GROUND_MAX_KM, d * GROUND_DETOUR / GROUND_KMH * 60, np.inf)
        j = np.argmin(t, axis=1)
        best_t[lo : lo + len(part)] = t[np.arange(len(part)), j]
        best_a[lo : lo + len(part)] = j
    # Inside Sri Lanka: the road model from Colombo (median of the 0.01° cells in each world cell)
    in_lk = contains_xy(lk_country, cx[idx], cy[idx])
    lx, ly, lt = lk_minutes
    for k in np.flatnonzero(in_lk):
        c, r = idx[k] % ncols, idx[k] // ncols
        x0, y0 = -180 + c * WORLD_STEP, lat0 + r * WORLD_STEP
        sel = (lx >= x0) & (lx < x0 + WORLD_STEP) & (ly >= y0) & (ly < y0 + WORLD_STEP)
        vals = lt[sel & np.isfinite(lt)]
        if len(vals):
            best_t[k] = float(np.median(vals))
            best_a[k] = -1
    # Full rasters: minutes (uint16, NO = no value) and arrival airport (uint16; NO = by road
    # inside Sri Lanka or no value). Flights per cell follow from the airport chain.
    reached = np.isfinite(best_t)
    minutes = np.full(ncols * nrows, NO, dtype=np.uint16)
    minutes[idx[reached]] = np.minimum(np.round(best_t[reached]), NO - 1).astype(np.uint16)
    airport = np.full(ncols * nrows, NO, dtype=np.uint16)
    by_air = reached & (best_a >= 0)
    airport[idx[by_air]] = best_a[by_air].astype(np.uint16)
    cells = {"minutes": minutes, "airport": airport, "reached": int(reached.sum())}
    stats = {
        "world_cells_land": len(idx),
        "world_cells_reached": int(reached.sum()),
        "world_cells_unreached": int(len(idx) - reached.sum()),
        "world_cells_by_road_in_lk": int(in_lk.sum()),
        "world_grid": {
            "lon0": -180.0,
            "lat0": lat0,
            "step": WORLD_STEP,
            "ncols": ncols,
            "nrows": nrows,
        },
    }
    return cells, codes, stats


# --- Outlines ----------------------------------------------------------------------------------


def _round_coords(obj: Any, nd: int) -> Any:
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(float(x), nd) for x in obj]
        return [_round_coords(x, nd) for x in obj]
    return obj


def _plain(value: Any) -> Any:
    """numpy scalars to plain Python for JSON; floats rounded to 4 places."""
    if hasattr(value, "item"):
        value = value.item()
    return round(value, 4) if isinstance(value, float) else value


def outline_geojson(frame: Any, props: list[str], tolerance: float, nd: int) -> dict[str, Any]:
    from shapely.geometry import mapping

    feats = []
    for rec in frame.itertuples():
        geom = rec.geometry.simplify(tolerance, preserve_topology=True)
        if geom.is_empty:
            continue
        gj = mapping(geom)
        feats.append(
            {
                "type": "Feature",
                "properties": {p: _plain(getattr(rec, p)) for p in props},
                "geometry": {
                    "type": gj["type"],
                    "coordinates": _round_coords(gj["coordinates"], nd),
                },
            }
        )
    return {"type": "FeatureCollection", "features": feats}


# --- Writing -----------------------------------------------------------------------------------


def _pack(arrays: list[tuple[str, np.ndarray]]) -> tuple[bytes, list[dict[str, Any]]]:
    """Concatenate little-endian arrays; 4-byte types first so every view is aligned."""
    buf = bytearray()
    layout = []
    for name, arr in arrays:
        while len(buf) % 4:
            buf.append(0)
        a = arr.astype(arr.dtype.newbyteorder("<"), copy=False)
        layout.append(
            {"name": name, "type": str(arr.dtype), "offset": len(buf), "length": int(arr.size)}
        )
        buf += a.tobytes()
    return bytes(buf), layout


def unpack(data: bytes, layout: list[dict[str, Any]]) -> dict[str, np.ndarray]:
    return {
        x["name"]: np.frombuffer(
            data, dtype=np.dtype(x["type"]).newbyteorder("<"), count=x["length"], offset=x["offset"]
        )
        for x in layout
    }


def _node_dtype(n_nodes: int) -> type[np.unsignedinteger[Any]]:
    """uint16 node ids when they fit (65535 stays free as "unreachable"), else uint32."""
    return np.uint16 if n_nodes < 0xFFFF else np.uint32


def graph_arrays(g: Graph) -> list[tuple[str, np.ndarray]]:
    """What the browser needs: CSR adjacency, four second arrays, station flags (no coordinates)."""
    ids = _node_dtype(len(g.lon))
    return [
        ("offsets", g.offsets.astype(np.uint32)),
        ("targets", g.targets.astype(ids)),
        ("car", g.car),
        ("bus", g.bus),
        ("walk", g.walk),
        ("rail", g.rail),
        ("station", g.station),
    ]


def grid_arrays(grid: Grid, n_nodes: int) -> list[tuple[str, np.ndarray]]:
    ids = _node_dtype(n_nodes)
    unreachable = np.iinfo(ids).max

    def nodes(a: np.ndarray) -> np.ndarray:
        return np.where(a == 0xFFFFFFFF, unreachable, a).astype(ids)

    return [
        ("cell", grid.cell),
        ("car_node", nodes(grid.car_node)),
        ("walk_node", nodes(grid.walk_node)),
        ("car_s", grid.car_s),
        ("walk_s", grid.walk_s),
        ("far", grid.far.astype(np.uint8)),
    ]


# Town centres (approximate, for the plausibility table and the page's place picker only).
CHECK_PLACES = {
    "Colombo (Fort)": (79.8478, 6.9344),
    "Kandy": (80.6350, 7.2936),
    "Galle": (80.2170, 6.0329),
    "Jaffna": (80.0074, 9.6615),
    "Trincomalee": (81.2335, 8.5874),
    "Nuwara Eliya": (80.7891, 6.9497),
}


PLACE_LIMIT = 1500
PLACE_KINDS = ("city", "town", "suburb", "village")  # label priority, most important first


def select_places(places: list[dict[str, Any]], country: Any) -> list[dict[str, Any]]:
    """Labels for the map in priority order: OSM cities, towns, suburbs, then villages, each by
    tagged population (then name). The page shows the first ones at low zoom and more as the
    reader zooms in, so the order matters more than the count."""
    from shapely import contains_xy

    inside = [p for p in places if bool(contains_xy(country, p["lon"], p["lat"]))]
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    order = sorted(
        inside,
        key=lambda p: (PLACE_KINDS.index(p["kind"]), -(p["population"] or 0), p["name"]),
    )
    for p in order:
        if p["name"] in seen:
            continue
        seen.add(p["name"])
        out.append({k: p[k] for k in ("name", "lon", "lat", "kind")})
        if len(out) >= PLACE_LIMIT:
            break
    return out


def _fmt(sec: float) -> str:
    if not math.isfinite(sec):
        return "unreached"
    m = round(sec / 60)
    return f"{m // 60} h {m % 60:02d} min"


def build(storage: Storage, spine_dir: Path, out_dir: Path) -> dict[str, Any]:
    import geopandas as gpd

    snaps = {k: latest_snapshot(storage, *v) for k, v in SOURCES.items()}
    web = out_dir / "web"
    web.mkdir(parents=True, exist_ok=True)
    versions = gpd.read_parquet(spine_dir / "geography_versions.geoparquet")
    country = versions[versions["level"] == 0].geometry.iloc[0]
    districts = versions[versions["level"] == 2][["geography_id", "geometry"]]

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        pbf = local_path(storage, snaps["osm"].key, tmp)
        net = read_osm(pbf)
        # Speeds by road class, in or out of built-up areas, fitted to published trip times
        built = read_built_up(pbf)
        urban = urban_intensity(net)
        # In town: inside mapped built-up land, or where streets are dense
        town = in_town(net, built)  # OSM built-up land use; denser streets add congestion
        trips = read_trips(TRIPS_CSV)
        calib = calibrate(net, town, trips, urban)
        curvy = sinuosity(net)
        speeds = segment_speeds(net, town, calib["factors"], curvy, urban)
        apply_speeds(net, speeds, BUS_FACTOR)
        calib["check_cmr_speed"] = cmr_speed_check(net, speeds, urban)
        calib["built_up_polygons"] = len(built)
        calib["segments_in_town_share"] = round(float(town.mean()), 3)
        g, gstats = build_graph(net)
        grid, grid_stats = build_grid(net, g, country)

        # Sanity: times from Colombo to a few towns, both modes
        cx_ = grid.lon0 + ((grid.cell % grid.ncols) + 0.5) * grid.step
        cy_ = grid.lat0 + ((grid.cell // grid.ncols) + 0.5) * grid.step
        checks: list[dict[str, Any]] = []
        from_colombo: dict[str, np.ndarray] = {}
        for mode in ("car", "transit"):
            from_colombo[mode] = times_from(grid, g, *CHECK_PLACES["Colombo (Fort)"], mode)
        for name, (x, y) in CHECK_PLACES.items():
            i = nearest_cell(grid, x, y)
            checks.append(
                {
                    "to": name,
                    "lon": x,
                    "lat": y,
                    "car_s": float(from_colombo["car"][i]),
                    "transit_s": float(from_colombo["transit"][i]),
                }
            )

        # Colombo to CMB airport by car
        cmb_i = nearest_cell(grid, 79.8841, 7.1808)
        to_cmb_min = float(from_colombo["car"][cmb_i]) / 60

        airports = read_airports(storage.get(snaps["airports"].key))
        openflights = read_routes(storage.get(snaps["routes"].key))
        observed = read_opensky(local_path(storage, snaps["opensky"].key, tmp), airports)
        pairs, route_stats = merge_routes(observed, openflights)
        codes_in_routes = {c for p in pairs for c in p}
        unmatched = sorted(codes_in_routes - set(airports))
        arrivals = airport_arrivals(
            airports, pairs, ORIGIN_AIRPORT, to_cmb_min + DEPARTURE_MIN, observed
        )
        land = read_zip_shapes(storage.get(snaps["ne_land"].key), tmp)
        countries = read_zip_shapes(storage.get(snaps["ne_countries"].key), tmp)
        try:  # the detailed 1:10m set (more labels as the reader zooms in), else 1:110m
            snaps["ne_places"] = latest_snapshot(storage, *SOURCES_OPTIONAL["ne_places_10m"])
            SOURCE_INFO["ne_places"] = SOURCE_INFO["ne_places_10m"]
        except FileNotFoundError:
            pass
        cities = read_zip_shapes(storage.get(snaps["ne_places"].key), tmp)
        cities.columns = [c.upper() if c != "geometry" else c for c in cities.columns]
        lk_min = from_colombo["car"] / 60
        cells, codes, wstats = world_cells(land, airports, arrivals, country, (cx_, cy_, lk_min))

    places = select_places(net.places, country)
    world_bin, world_layout = _pack([("minutes", cells["minutes"]), ("airport", cells["airport"])])
    (web / "world.bin").write_bytes(world_bin)
    graph_bin, graph_layout = _pack(graph_arrays(g))
    grid_bin, grid_layout = _pack(grid_arrays(grid, len(g.lon)))
    (web / "lk_graph.bin").write_bytes(graph_bin)
    (web / "lk_grid.bin").write_bytes(grid_bin)
    relief: dict[str, Any] = {}
    with tempfile.TemporaryDirectory() as td:
        png, relief["lk"] = lk_relief(storage, Path(td), country.bounds, country)
        (web / "lk_relief.png").write_bytes(png)
        snaps["dem"] = _tiles_snap(storage, relief["lk"].pop("tile_keys"))
        try:
            sr = latest_snapshot(storage, *SOURCES_OPTIONAL["ne_relief"])
            png, relief["world"] = world_relief_from_zip(local_path(storage, sr.key, Path(td)))
            (web / "world_relief.png").write_bytes(png)
            snaps["ne_relief"] = sr
        except FileNotFoundError:
            relief["world"] = None  # not snapshotted yet: the world terrain view is hidden
    lk_outline = outline_geojson(districts, ["geography_id"], 0.004, 4)
    (web / "lk_outline.json").write_text(json.dumps(lk_outline, separators=(",", ":")))
    names = countries.rename(
        columns={
            "NAME": "name",
            "ISO_A3": "iso",
            "LABEL_X": "lx",
            "LABEL_Y": "ly",
            "LABELRANK": "rank",
        }
    )
    world_outline = outline_geojson(names, ["name", "iso", "lx", "ly", "rank"], 0.02, 3)
    (web / "world_outline.json").write_text(json.dumps(world_outline, separators=(",", ":")))
    world = {
        "grid": wstats["world_grid"],
        "airports": [
            [
                c,
                airports[c].name,
                round(airports[c].lon, 4),
                round(airports[c].lat, 4),
                airports[c].country,
                airports[c].municipality,
            ]
            for c in codes
        ],
        "via": [arrivals[c][2] for c in codes],
        "layout": world_layout,
        "colombo_to_cmb_min": round(to_cmb_min, 1),
        # Door-to-door minutes = departure_offset_min + (take-off at CMB to landing, incl.
        # connections) + arrival_min + road leg. The page subtracts the two allowances and the
        # road to CMB to show times from CMB take-off.
        "departure_offset_min": round(to_cmb_min + DEPARTURE_MIN, 1),
        "departure_min": DEPARTURE_MIN,
        "arrival_min": ARRIVAL_MIN,
        "ground_kmh": GROUND_KMH,
        "ground_detour": GROUND_DETOUR,
        # [name, country, lon, lat, scalerank], major cities first (Natural Earth)
        "cities": [
            [
                str(r.NAME),
                str(r.ADM0NAME),
                round(float(r.geometry.x), 4),
                round(float(r.geometry.y), 4),
                int(r.SCALERANK),
            ]
            for r in cities.sort_values(["SCALERANK", "POP_MAX"], ascending=[True, False])
            .head(WORLD_CITY_LIMIT)
            .itertuples()
        ],
    }
    (web / "world.json").write_text(json.dumps(world, separators=(",", ":")))

    sources = []
    for key, snap in snaps.items():
        info = SOURCE_INFO[key]
        sources.append(
            {
                "id": key,
                **info,
                "url": snap.url,
                "retrieved_at": snap.retrieved_at,
                "sha256": snap.sha256,
                "snapshot_key": snap.key,
            }
        )
    sizes = {p.name: p.stat().st_size for p in sorted(web.iterdir()) if p.name != "travel.json"}
    meta = {
        "kind": "modelled travel time (D-066)",
        "verification": "modelled",
        "origin": ORIGIN,
        "graph": {"nodes": len(g.lon), "edges": len(g.targets), "layout": graph_layout},
        "grid": {
            "lon0": grid.lon0,
            "lat0": grid.lat0,
            "step": grid.step,
            "ncols": grid.ncols,
            "nrows": grid.nrows,
            "cells": len(grid.cell),
            "layout": grid_layout,
        },
        "no_value": NO,
        "unreachable_node": int(np.iinfo(_node_dtype(len(g.lon))).max),
        "information_floor": {
            "lk": f"{GRID_STEP}° cells (about 1.1 km); network from OpenStreetMap roads and "
            "railways; car speeds fitted to published trip times, bus and rail speeds and waits "
            "are assumptions, not measurements",
            "world": f"{WORLD_STEP}° cells; routes observed in November 2019 (OpenSky) plus "
            "OpenFlights 2014 where OpenSky did not cover one of the two airports; ground "
            "times from straight-line distance",
        },
        "relief": relief,
        "assumptions": {
            **ASSUMPTIONS,
            "flight_rule_kmh": round(observed.rule[0], 1),
            "flight_rule_fixed_min": round(observed.rule[1], 1),
            "car_kmh_by_road_class": "speed limit x fitted factor (see calibration)",
            "speed_limit_kmh_outside_inside_towns": LIMIT_KMH,
            "speed_limit_source": LIMIT_SOURCE,
            "built_up_areas": "OpenStreetMap landuse residential, commercial, retail, industrial "
            "(buffered about 100 m)",
        },
        "calibration": {
            "factors": calib["factors"],
            "method": "speed = limit x factor per road group / sinuosity ** winding / "
            "(1 + congestion x "
            "street density within ~1.5 km relative to central Colombo, not on expressways); "
            "fitted "
            "(least squares on log time) to published trip times, checked on trips the fit did "
            "not use",
            "fit": calib["fit"],
            "holdout": calib["holdout"],
            "compare_routing_engine": calib["compare"],
            "trips_source": "catalog/references/lk-trip-times.csv (travel-guide figures, "
            "claimed by source, include typical traffic and stops)",
        },
        "sources": sources,
        "checks": checks,
        "places": places,
        "sizes": sizes,
    }
    (web / "travel.json").write_text(json.dumps(meta, indent=1))

    summary = {
        **net.stats,
        **gstats,
        **grid_stats,
        **{k: v for k, v in wstats.items() if k != "world_grid"},
        "airports_with_iata": len(airports),
        "route_pairs_nonstop": len(pairs),
        **route_stats,
        **observed.stats,
        "cmb_covered_by_opensky": ORIGIN_AIRPORT in observed.covered,
        "route_airports_unmatched": len(unmatched),
        "airports_reached": len(arrivals),
        "colombo_to_cmb_min": round(to_cmb_min, 1),
        "sizes_bytes": sizes,
        "checks": checks,
        "calibration": calib,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1))
    (out_dir / "qa.md").write_text(qa_markdown(summary, unmatched, snaps))
    return summary


def qa_markdown(summary: dict[str, Any], unmatched: list[str], snaps: dict[str, Snap]) -> str:
    lines = [
        "# Travel time build: QA",
        "",
        "All times are **modelled** (D-066). Nothing below is a measured journey time.",
        "",
        "## Inputs",
        "",
        "| Input | Snapshot | sha256 (first 16) |",
        "|---|---|---|",
    ]
    for k, s in snaps.items():
        lines.append(f"| {k} | `{s.key}` ({s.retrieved_at}) | `{s.sha256[:16]}` |")
    lines += [
        "",
        "## Sri Lanka network",
        "",
        f"- OSM ways kept: {summary['ways_kept']:,}; full network {summary['full_nodes']:,} nodes, "
        f"{summary['full_segments']:,} segments.",
        f"- Browser graph (main roads, rail, ferries): {summary['graph_nodes']:,} nodes, "
        f"{summary['graph_edges']:,} directed edges.",
        f"- Stations tagged: {summary['stations_tagged']}; snapped to rail within "
        f"{STATION_SNAP_M:.0f} m: {summary['stations_snapped']}; not snapped: "
        f"{summary['stations_unsnapped']}; walk links to roads: {summary['station_walk_links']}.",
        f"- Edges clipped at 18 h: {summary['edges_clipped_at_18h']}.",
        f"- Land cells ({GRID_STEP}°): {summary['grid_cells_land']:,}. Unreachable by car: "
        f"{summary['unreachable_car']:,} ({summary['unreachable_car_far_from_road']:,} more than "
        f"{SNAP_MAX_M / 1000:.0f} km from a road, or only across water); by public transport: "
        f"{summary['unreachable_walk']:,}. Cells more than {FAR_M / 1000:.0f} km from any "
        f"usable road, or more than {FAR_ACCESS_S / 3600:.0f} h from the main network by their "
        f"own access leg (hatched on the page): "
        f"{summary['far_car']:,}.",
        f"- Cells snap to the nearest point on a usable road (points every {SAMPLE_M:.0f} m), and "
        f"only to the largest connected piece of the main-road graph: car "
        f"{summary['graph_main_share_car']:.1%} of graph nodes, public transport "
        f"{summary['graph_main_share_walk']:.1%}.",
        f"- Median access leg from a cell to the browser graph: car "
        f"{summary['access_car_median_min']} min, walk to a bus road "
        f"{summary['access_walk_median_min']} min.",
        "",
        "Ways dropped by tag (not part of the routable network):",
        "",
        "| Tag value | Ways |",
        "|---|---:|",
    ]
    for k, v in list(summary["ways_dropped_by_tag"].items())[:20]:
        lines.append(f"| {k} | {v:,} |")
    lines += [
        "",
        "## Plausibility: modelled times from Colombo (Fort)",
        "",
        "Reference journey times were **not** checked against any source (❓). These rows are "
        "for the lead to judge against experience.",
        "",
        "| To | Car | Public transport (modelled) |",
        "|---|---|---|",
    ]
    for c in summary["checks"]:
        lines.append(f"| {c['to']} | {_fmt(c['car_s'])} | {_fmt(c['transit_s'])} |")
    lines += [
        "",
        "## World",
        "",
        f"- Airports with an IATA code (OurAirports): {summary['airports_with_iata']:,}; "
        f"non-stop route pairs used: {summary['route_pairs_nonstop']:,} (observed by OpenSky in "
        f"November 2019: {summary['routes_observed_2019']:,}; from OpenFlights 2014 where "
        "OpenSky did not cover one of the two airports: "
        f"{summary['routes_from_openflights_2014_coverage_gap']:,}; "
        f"OpenFlights pairs dropped because both airports were covered but the route was not seen: "
        f"{summary['routes_openflights_dropped_not_seen']:,}).",
        f"- OpenSky airports covered: {summary['opensky_airports_covered']:,}. Colombo (CMB) "
        f"covered: {summary['cmb_covered_by_opensky']}.",
        f"- Flight time: observed median airborne time + {TAXI_MIN:.0f} min where a pair was "
        f"observed; otherwise km / {summary['flight_rule_kmh']} km/h + "
        f"{summary['flight_rule_fixed_min']} min, fitted to observed pairs (median error "
        f"{summary['flight_rule_median_abs_error_min']} min).",
        "- Route airports with no OurAirports match (dropped): "
        f"{summary['route_airports_unmatched']}"
        + (
            f" ({', '.join(unmatched[:40])}{' …' if len(unmatched) > 40 else ''})"
            if unmatched
            else ""
        )
        + ".",
        f"- Airports reachable from CMB: {summary['airports_reached']:,}.",
        f"- Colombo (Fort) to CMB by car (model): {summary['colombo_to_cmb_min']} min.",
        f"- Land cells ({WORLD_STEP}°, 60°S to 90°N): {summary['world_cells_land']:,}; reached: "
        f"{summary['world_cells_reached']:,}; not reached (more than {GROUND_MAX_KM:.0f} km "
        f"from a reachable airport): {summary['world_cells_unreached']:,}.",
        "",
        "## Files",
        "",
        "| File | Bytes |",
        "|---|---:|",
    ]
    for k, v in summary["sizes_bytes"].items():
        lines.append(f"| {k} | {v:,} |")
    calib = summary.get("calibration")
    if calib:
        lines += ["", "## Car speed calibration", ""]
        lines.append(
            "Fitted factors: "
            + ", ".join(f"{k} {v}" for k, v in calib["factors"].items())
            + f". Speed limits: {LIMIT_SOURCE}"
        )
        lines += ["", "| Set | Trips | Median abs error (min) | 90th pct (min) | Median relative |"]
        lines.append("|---|---:|---:|---:|---:|")
        for name in ("fit", "holdout", "compare"):
            e = calib[name]
            lines.append(
                f"| {name} | {e['n']} | {e['median_abs_error_min']} | {e['p90_abs_error_min']} "
                f"| {e['median_relative_error']} |"
            )
        cmr = calib.get("check_cmr_speed")
        if cmr:
            lines += [
                "",
                f"Colombo check (A and B roads): model {cmr['cmr_model_kmh']} km/h in the "
                f"metropolitan region and {cmr['cmc_model_kmh']} km/h in the city; published "
                f"averages {cmr['published']['cmr_kmh']} and {cmr['published']['cmc_kmh']} km/h "
                f"({cmr['published']['source']}).",
            ]
        lines += [
            "",
            "Per trip (minutes; compare = another routing model, not reality):",
            "",
            "| Trip | From | To | Set | Published | Model | Error |",
            "|---|---|---|---|---:|---:|---:|",
        ]
        for r in sorted(calib["trips"], key=lambda r: r["error_min"]):
            lines.append(
                f"| {r['trip_id']} | {r['from']} | {r['to']} | {r['use']} | "
                f"{r['published_min']:g} | {r['model_min']:g} | {r['error_min']:+g} |"
            )
    return "\n".join(lines) + "\n"


def web_files(build_dir: Path, target: Path) -> dict[str, Any]:
    """Copy the browser files into an atlas bundle under ``travel/``."""
    import shutil

    src = build_dir / "web"
    if not (src / "travel.json").exists():
        return {"available": False, "reason": "no travel-time build (`slf travel-time build`)"}
    dst = target / "travel"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    meta = json.loads((src / "travel.json").read_text())
    return {
        "available": True,
        "files": sorted(p.name for p in dst.iterdir()),
        "sources": [
            {k: s[k] for k in ("id", "title", "licence", "url", "retrieved_at", "sha256")}
            for s in meta["sources"]
        ],
    }
