"""Road speeds for the travel-time model (D-066): by road class, inside or outside built-up
areas, scaled by one factor per road group that is fitted to published trip times.

- Built-up areas: OpenStreetMap ``landuse=residential|commercial|retail|industrial`` polygons,
  buffered by about 100 m. A stretch of road is "in town" when its midpoint is inside one.
- Speed limits: the lead's figures (expressway 100; A and B roads 70 outside towns, 50 inside);
  minor-road limits are assumptions. Both are labelled on the page and in ``travel.json``.
- Calibration: ``speed = limit x factor[group]``. The factors are fitted (least squares on the
  log of travel time) to the ``fit`` trips in ``catalog/references/lk-trip-times.csv`` and checked
  on the ``holdout`` trips, which the fit never sees. Those trip times are travel-guide figures
  (🟡 claimed by a source), not measurements, and they include typical traffic and stops.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    from slf.travel_time import Network

# (outside built-up areas, inside) km/h
LIMIT_KMH: dict[str, tuple[float, float]] = {
    "motorway": (100, 100),
    "motorway_link": (60, 60),
    "trunk": (70, 50),
    "trunk_link": (40, 40),
    "primary": (70, 50),
    "primary_link": (40, 40),
    "secondary": (70, 50),
    "secondary_link": (40, 40),
    "tertiary": (50, 40),
    "tertiary_link": (40, 30),
    "unclassified": (50, 40),
    "road": (50, 40),
    "residential": (40, 30),
    "living_street": (20, 20),
    "service": (20, 15),
    "track": (20, 15),
}
LIMIT_SOURCE = {
    "expressway, A and B roads": "lead's figures (expressway 100; A/B 70 outside towns, 50 "
    "inside); not yet checked against the gazette",
    "other classes": "assumption",
}
GROUP = {
    "motorway": "expressway",
    "motorway_link": "expressway",
    "trunk": "A road",
    "trunk_link": "A road",
    "primary": "A road",
    "primary_link": "A road",
    "secondary": "B road",
    "secondary_link": "B road",
}
GROUPS = ["expressway", "A road", "B road", "minor road"]
DEFAULT_FACTOR = {"expressway": 0.9, "A road": 0.7, "B road": 0.6, "minor road": 0.6}
FACTOR_BOUNDS = (0.25, 1.0)
BUILT_UP = {"residential", "commercial", "retail", "industrial"}
BUILT_UP_BUFFER_DEG = 0.0009  # about 100 m


def group_of(cls: str) -> str:
    return GROUP.get(cls, "minor road")


def read_built_up(path: Path) -> Any:
    """Union-ready list of built-up polygons (shapely) from OSM landuse areas."""
    import importlib

    from shapely import wkb

    osmium: Any = importlib.import_module("osmium")
    factory = osmium.geom.WKBFactory()
    polys = []
    processor = (
        osmium.FileProcessor(str(path)).with_areas().with_filter(osmium.filter.KeyFilter("landuse"))
    )
    obj: Any
    for obj in processor:
        if not obj.is_area():
            continue
        if obj.tags.get("landuse") not in BUILT_UP:
            continue
        try:
            polys.append(wkb.loads(factory.create_multipolygon(obj), hex=True))
        except Exception:  # broken multipolygons in OSM are skipped (counted in QA)
            continue
    return polys


def in_town(net: Network, polys: list[Any]) -> np.ndarray:
    """True for segments whose midpoint lies within a (buffered) built-up polygon."""
    from shapely import STRtree, buffer, points

    s = net.seg
    flags = np.zeros(len(s.u), dtype=bool)
    if not polys:
        return flags
    tree = STRtree(buffer(np.array(polys, dtype=object), BUILT_UP_BUFFER_DEG))
    pts = points(np.array(s.mx), np.array(s.my))
    hit = tree.query(pts, predicate="intersects")
    flags[np.unique(hit[0])] = True
    return flags


URBAN_CELL_DEG = 0.0025  # about 275 m
URBAN_WINDOW_CELLS = 11  # about 3 km square window


URBAN_REF_KM_PER_KM2 = 20.0  # street density counted as fully urban (central Colombo ~17)
TOWN_KM_PER_KM2 = 8.0  # street density above which a road counts as "in town"


def road_density(net: Network) -> np.ndarray:
    """Road length (all mapped highway classes) per km2 within about 1.5 km of each segment's
    midpoint. OSM maps streets far more completely than built-up land in Sri Lanka, so street
    density is the better measure of how urban (and how congested) a place is."""
    from scipy.ndimage import uniform_filter

    s = net.seg
    mx = np.array(s.mx)
    my = np.array(s.my)
    length = np.array(s.length) * np.array([bool(c) for c in s.cls])
    if not len(mx):
        return np.zeros(0)
    x0, y0 = float(mx.min()) - 0.02, float(my.min()) - 0.02
    ncol = int((float(mx.max()) + 0.02 - x0) / URBAN_CELL_DEG) + 1
    nrow = int((float(my.max()) + 0.02 - y0) / URBAN_CELL_DEG) + 1
    c = np.clip(((mx - x0) / URBAN_CELL_DEG).astype(int), 0, ncol - 1)
    r = np.clip(((my - y0) / URBAN_CELL_DEG).astype(int), 0, nrow - 1)
    grid = np.zeros((nrow, ncol))
    np.add.at(grid, (r, c), length / 1000)
    cell_km2 = (URBAN_CELL_DEG * 111.0) ** 2
    dens = uniform_filter(grid, size=URBAN_WINDOW_CELLS, mode="constant") / cell_km2
    return dens[r, c]


def urban_intensity(net: Network, _polys: list[Any] | None = None) -> np.ndarray:
    """0 (countryside) to 1 (dense city), from street density relative to URBAN_REF."""
    return np.clip(road_density(net) / URBAN_REF_KM_PER_KM2, 0.0, 1.0)


def sinuosity(net: Network) -> np.ndarray:
    """Road length over straight-line length per segment, clipped to [1, 3]. Winding hill roads
    score high; this stands in for terrain, which the speed limits do not see."""
    from slf.travel_time import haversine_m

    s = net.seg
    u = np.array(s.u)
    v = np.array(s.v)
    straight = haversine_m(net.lon[u], net.lat[u], net.lon[v], net.lat[v])
    length = np.array(s.length)
    return np.clip(length / np.maximum(straight, 1.0), 1.0, 3.0)


def segment_speeds(
    net: Network,
    town: np.ndarray,
    factor: dict[str, float],
    curvy: np.ndarray | None = None,
    urban: np.ndarray | None = None,
) -> np.ndarray:
    """Car speed km/h per segment (nan for segments without a road class):
    min(limit, maxspeed) x factor[group] / sinuosity ** winding / (1 + congestion x urban),
    where the congestion term applies to every road except expressways."""
    s = net.seg
    out = np.full(len(s.u), np.nan)
    alpha = factor.get("winding", 0.0)
    for i, cls in enumerate(s.cls):
        lim = LIMIT_KMH.get(cls)
        if lim is None:
            continue
        v = lim[1] if town[i] else lim[0]
        cap = s.cap[i]
        if math.isfinite(cap) and cap < v:
            v = cap
        out[i] = v * factor[group_of(cls)]
    if curvy is not None and alpha:
        out = out / curvy**alpha
    cong = factor.get("congestion", 0.0)
    if urban is not None and cong:
        out = out / (1 + cong * urban * _congestible(net))
    return out


def _congestible(net: Network) -> np.ndarray:
    return np.array([group_of(c) != "expressway" for c in net.seg.cls], dtype=float)


def apply_speeds(net: Network, speeds: np.ndarray, bus_factor: float) -> None:
    """Rewrite car and bus seconds of road segments in place (directions kept as they were)."""
    s = net.seg
    for i, v in enumerate(speeds.tolist()):
        if not math.isfinite(v):
            continue
        t = s.length[i] / (v / 3.6)
        tb = s.length[i] / (v * bus_factor / 3.6)
        if math.isfinite(s.car_f[i]):
            s.car_f[i] = t
        if math.isfinite(s.car_b[i]):
            s.car_b[i] = t
        if math.isfinite(s.bus_f[i]):
            s.bus_f[i] = tb
        if math.isfinite(s.bus_b[i]):
            s.bus_b[i] = tb


def read_trips(path: Path) -> list[dict[str, Any]]:
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("origin_lon", "origin_lat", "dest_lon", "dest_lat", "minutes"):
            r[k] = float(r[k])
        # Weight in the fit (default 1). Interchange-to-interchange expressway times get more:
        # they pin one road group, where a guide's door-to-door figure mixes many effects.
        r["weight"] = float(r.get("weight") or 1.0)
    return rows


def _car_matrix(net: Network) -> Any:
    from scipy.sparse import coo_matrix

    s = net.seg
    u = np.array(s.u)
    v = np.array(s.v)
    cf = np.array(s.car_f)
    cb = np.array(s.car_b)
    n = len(net.lon)
    a = np.isfinite(cf)
    b = np.isfinite(cb)
    rows = np.concatenate([u[a], v[b]])
    cols = np.concatenate([v[a], u[b]])
    data = np.maximum(np.concatenate([cf[a], cb[b]]), 0.01)
    return coo_matrix((data, (rows, cols)), shape=(n, n)).tocsr()


def _snap_nodes(net: Network, lon: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Nearest car-usable node in the largest connected piece of the full network."""
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import KDTree

    from slf.travel_time import _to_xy

    mat = _car_matrix(net)
    _, label = connected_components(mat, directed=False)
    main = label == int(np.argmax(np.bincount(label)))
    deg = np.diff(mat.indptr) + np.diff(mat.T.tocsr().indptr)
    ok = np.flatnonzero(main & (deg > 0))
    tree = KDTree(_to_xy(net.lon[ok], net.lat[ok]))
    d, i = tree.query(_to_xy(lon, lat))
    return ok[i], d


PARAMS = [*GROUPS, "winding", "congestion"]
PARAM_BOUNDS = (
    [*[FACTOR_BOUNDS[0]] * len(GROUPS), 0.0, 0.0],
    [*[FACTOR_BOUNDS[1]] * len(GROUPS), 3.0, 10.0],
)


PRIOR = np.array([*[DEFAULT_FACTOR[g] for g in GROUPS], 1.0, 1.0])
PRIOR_WEIGHT = 0.3
# Robust loss: guide figures sometimes pad for stops; errors beyond about 20% count less
LOSS = "soft_l1"
LOSS_SCALE = 0.2


def calibrate(
    net: Network,
    town: np.ndarray,
    trips: list[dict[str, Any]],
    urban: np.ndarray | None = None,
    rounds: int = 4,
) -> dict[str, Any]:
    """Fit one speed factor per road group and a winding-road exponent on the ``fit`` trips;
    report errors on ``holdout`` and on the routing-engine ``compare`` trips. Leaves the
    network's car times at the fitted speeds (bus times are set by the caller)."""
    from scipy.optimize import least_squares

    use = np.array([t["use"] for t in trips])
    obs = np.array([t["minutes"] for t in trips])
    wt = np.array([t.get("weight", 1.0) for t in trips])
    curvy = sinuosity(net)
    urban = np.zeros(len(net.seg.u)) if urban is None else urban
    cong_w = urban * _congestible(net)
    factor: dict[str, float] = {**DEFAULT_FACTOR, "winding": 1.0, "congestion": 1.0}
    fit = use == "fit"
    history = []
    for _ in range(rounds):
        apply_speeds(net, segment_speeds(net, town, factor, curvy, urban), 1.0)
        legs = _route_legs(net, trips, curvy, cong_w)

        def resid(
            x: np.ndarray, legs: list[Leg] = legs, base: dict[str, float] = factor
        ) -> np.ndarray:
            m = _leg_minutes(legs, dict(zip(PARAMS, x.tolist(), strict=True)), base)
            data = (np.log(m[fit]) - np.log(obs[fit])) * np.sqrt(wt[fit])
            # weak pull towards the starting values, so parameters the trips barely touch
            # (minor and B roads) stay plausible instead of running to a bound
            prior = PRIOR_WEIGHT * (np.log(x + 0.05) - np.log(PRIOR + 0.05))
            return np.concatenate([data, prior])

        x0 = np.array([factor[p] for p in PARAMS])
        res = least_squares(resid, x0, bounds=PARAM_BOUNDS, loss=LOSS, f_scale=LOSS_SCALE)
        factor = dict(zip(PARAMS, [round(float(v), 3) for v in res.x], strict=True))
        history.append(dict(factor))
    apply_speeds(net, segment_speeds(net, town, factor, curvy, urban), 1.0)
    model = _leg_minutes(_route_legs(net, trips, curvy, cong_w), factor, factor)
    rows = []
    for t, m in zip(trips, model.tolist(), strict=True):
        rows.append(
            {
                "trip_id": t["trip_id"],
                "from": t["origin"],
                "to": t["destination"],
                "use": t["use"],
                "published_min": t["minutes"],
                "model_min": round(m, 1),
                "error_min": round(m - t["minutes"], 1),
                "source_url": t["source_url"],
            }
        )
    out: dict[str, Any] = {"factors": factor, "rounds": history, "trips": rows}
    for name in ("fit", "holdout", "compare"):
        sel = use == name
        err = np.abs(model[sel] - obs[sel])
        rel = model[sel] / obs[sel] - 1
        out[name] = {
            "n": int(sel.sum()),
            "median_abs_error_min": round(float(np.median(err)), 1) if sel.any() else None,
            "p90_abs_error_min": round(float(np.percentile(err, 90)), 1) if sel.any() else None,
            "median_relative_error": round(float(np.median(rel)), 3) if sel.any() else None,
        }
    return out


# One trip's route: per driven segment its group index, seconds under the base parameters and
# sinuosity; plus the access seconds at both ends.
Leg = tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float]

ACCESS_KMH = 20.0  # car between a town's centre point and the nearest road node


def _route_legs(
    net: Network, trips: list[dict[str, Any]], curvy: np.ndarray, cong_w: np.ndarray
) -> list[Leg]:
    from scipy.sparse.csgraph import dijkstra

    s = net.seg
    mat = _car_matrix(net)
    o_node, o_d = _snap_nodes(
        net, np.array([t["origin_lon"] for t in trips]), np.array([t["origin_lat"] for t in trips])
    )
    d_node, d_d = _snap_nodes(
        net, np.array([t["dest_lon"] for t in trips]), np.array([t["dest_lat"] for t in trips])
    )
    best: dict[tuple[int, int], tuple[float, int]] = {}
    for i in range(len(s.u)):
        for a, b, t in ((s.u[i], s.v[i], s.car_f[i]), (s.v[i], s.u[i], s.car_b[i])):
            if math.isfinite(t) and t < best.get((a, b), (math.inf, -1))[0]:
                best[(a, b)] = (t, i)
    gidx = {g: k for k, g in enumerate(GROUPS)}
    origins = sorted(set(o_node.tolist()))
    _, pred = dijkstra(mat, directed=True, indices=origins, return_predecessors=True)
    row = {o: k for k, o in enumerate(origins)}
    out: list[Leg] = []
    for t in range(len(trips)):
        g: list[int] = []
        secs: list[float] = []
        sin: list[float] = []
        urb: list[float] = []
        p = pred[row[int(o_node[t])]]
        cur = int(d_node[t])
        ok = True
        while cur != int(o_node[t]):
            prev = int(p[cur])
            if prev < 0:
                ok = False
                break
            tt, e = best[(prev, cur)]
            g.append(gidx[group_of(s.cls[e])])
            secs.append(tt)
            sin.append(float(curvy[e]))
            urb.append(float(cong_w[e]))
            cur = prev
        access = (o_d[t] + d_d[t]) / (ACCESS_KMH / 3.6)
        if not ok:
            out.append((np.zeros(0, int), np.zeros(0), np.zeros(0), np.zeros(0), math.nan))
        else:
            out.append(
                (np.array(g, int), np.array(secs), np.array(sin), np.array(urb), float(access))
            )
    return out


def _leg_minutes(legs: list[Leg], params: dict[str, float], base: dict[str, float]) -> np.ndarray:
    """Minutes per trip under new parameters, from routes timed under the base parameters
    (segment time scales as base_factor / factor x sinuosity ** (winding - base_winding))."""
    ratio = np.array([base[g] / params[g] for g in GROUPS])
    dw = params["winding"] - base["winding"]
    c, cb = params["congestion"], base["congestion"]
    out = []
    for g, secs, sin, urb, access in legs:
        if not math.isfinite(access):
            out.append(math.nan)
            continue
        jam = (1 + c * urb) / (1 + cb * urb)
        out.append((float(np.sum(secs * ratio[g] * sin**dw * jam)) + access) / 60)
    return np.array(out)


# Colombo Metropolitan Region and Colombo Municipal Council, rough boxes for a published-speed
# check (not used in fitting). Published averages: about 17 km/h in the CMR and 12 km/h in the
# CMC (JICA CoMTrans, cited by UNCRD), 🟡.
CMR_BOX = (79.82, 6.70, 80.15, 7.25)
CMC_BOX = (79.84, 6.86, 79.90, 6.98)


def cmr_speed_check(net: Network, speeds: np.ndarray, urban: np.ndarray) -> dict[str, Any]:
    """Length-weighted mean model speed on A and B roads in two Colombo boxes."""
    s = net.seg
    mx = np.array(s.mx)
    my = np.array(s.my)
    length = np.array(s.length)
    main = np.array([group_of(c) in ("A road", "B road") for c in s.cls])
    ok = np.isfinite(speeds) & main
    out: dict[str, Any] = {}
    for name, (x0, y0, x1, y1) in (("cmr", CMR_BOX), ("cmc", CMC_BOX)):
        sel = ok & (mx >= x0) & (mx <= x1) & (my >= y0) & (my <= y1)
        hours = float(np.sum(length[sel] / 1000 / speeds[sel]))
        out[f"{name}_model_kmh"] = (
            round(float(length[sel].sum() / 1000 / hours), 1) if hours else None
        )
        out[f"{name}_mean_urban_share"] = (
            round(float(np.mean(urban[sel])), 2) if sel.any() else None
        )
    out["published"] = {
        "cmr_kmh": 17,
        "cmc_kmh": 12,
        "source": "https://uncrd.un.org/sites/default/files/8th-est_p5_colombo-metroplitan.pdf",
        "note": "average travel speed (JICA CoMTrans via UNCRD); claimed by source",
    }
    return out
