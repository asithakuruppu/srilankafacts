"""Feasibility pilots behind docs/research/research-projects-2-2026-12-24.md (second round).

Exploratory only: nothing here is published, and no result is a finding.
Run in pipeline/:  uv run python scripts/research_pilots_2.py [schools water urban ...]
Reads data/build and data/raw; writes nothing. `cutoff` takes a few minutes, the rest seconds.
"""

import sys

import h3
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pyogrio
import shapely
from rasterio import features, transform
from research_pilots import BUILD, DISTRICT, DS, GN, RAW, panel, population, wide
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import r2_score
from sklearn.model_selection import GroupKFold

from slf import travel_time

POPWEIGHTS = BUILD / "grid-popweighted/gn_h3r9_popweights_2024.parquet"
SPINE = BUILD / "geography-spine/geography_versions.geoparquet"
AGES = ["0_4", "5_9", "10_14"]


def topic(indicators: list[str]) -> pd.DataFrame:
    """GN shares from the census topic tables; a missing category means no households in it."""
    return wide("census-2024-topic-tables", [GN], indicators).fillna(0)


def households() -> pd.Series:
    return wide("census-2024-gnd-tables", [GN], ["occupied_housing_units"]).iloc[:, 0]


def flat_km(lon, lat) -> np.ndarray:
    lon, lat = np.asarray(lon, float), np.asarray(lat, float)
    return np.c_[np.radians(lon) * np.cos(np.radians(7.5)), np.radians(lat)] * 6371


def cells() -> pd.DataFrame:
    """People spread over 0.1 km2 cells inside each GN (weights from WorldPop, total from DCS)."""
    w = pq.read_table(POPWEIGHTS, columns=["geography_id", "h3", "weight"]).to_pandas()
    where = {c: h3.cell_to_latlng(c) for c in w["h3"].unique()}
    w["lat"] = w["h3"].map(lambda c: where[c][0])
    w["lon"] = w["h3"].map(lambda c: where[c][1])
    return w


def matched_2012() -> pd.Series:
    m = pd.read_csv(BUILD / "history/gn_matches_2012_2024.csv", dtype={"gn_2024": str})
    m = m[(m["match_layer"] == "number_and_name") & m["gn_2024"].notna()]
    m["id"] = "LK" + m["gn_2024"]
    return m[~m["id"].duplicated(keep=False)].set_index("id")["total"]


def schools() -> None:
    """How many primary schools will have few children living nearest to them?"""
    pop = population([GN])
    share = topic([f"population_age_{a}_share" for a in AGES])
    kids = pd.DataFrame({a: share[f"population_age_{a}_share"] / 100 * pop for a in AGES})
    print({a: f"{v:,.0f}" for a, v in kids.sum().items()})
    s = pq.read_table(
        BUILD / "landscape/features/giga-school-locations.parquet",
        columns=["category", "lon", "lat"],
    ).to_pandas()
    s = s[s["category"].fillna("").str.contains("Primary")].drop_duplicates(["lon", "lat"])
    tree = cKDTree(flat_km(s["lon"], s["lat"]))
    w = cells()
    near = tree.query(flat_km(w["lon"], w["lat"]))[1]
    c = pd.DataFrame(
        {a: np.bincount(near, w["weight"] * w["geography_id"].map(kids[a]), len(s)) for a in AGES}
    )
    known = c.notna().all(axis=1).to_numpy()  # some GNs have no published count
    print(f"{len(s):,} primary schools, {(~known).sum()} left out (a nearby GN has no count)")
    print("Schools with fewer than 50 children nearest, by age group:")
    print({a: int((c[a] < 50).sum()) for a in AGES})
    big = c[c["5_9"] >= 30]
    both = (big["0_4"] + big["5_9"]).round().astype(int)
    ratio = c["0_4"].sum() / c["5_9"].sum()
    drawn = np.random.default_rng(0).binomial(both, ratio / (1 + ratio))
    real = (big["0_4"] / big["5_9"] < 0.75).mean()
    chance = (drawn / (both - drawn) < 0.75).mean()
    print(f"Catchments falling by over a quarter: {real:.1%}; by chance alone {chance:.1%}")
    gap = tree.query(flat_km(s["lon"], s["lat"]), k=2)[0][:, 1]
    small = known & (c["0_4"].to_numpy() < 50)
    print(
        f"Of the {small.sum():,} small ones, {(small & (gap > 3)).sum()} have no other within 3 km"
    )


def water() -> None:
    """Where do households drink filtered (reverse osmosis) water, and what goes with it?"""
    hh = households()
    names = ["nwsdb", "local_authority", "community", "private"]
    pipes = topic([f"households_water_pipe_{n}_share" for n in names]).sum(axis=1)
    ro = topic(["households_water_filter_ro_plant_share"]).iloc[:, 0]
    count = ro * hh / 100
    print(f"{count.sum():,.0f} households ({count.sum() / hh.sum():.1%})")
    most = ro > 50
    print(f"Main source for most homes in {most.sum():,} GNs, {population([GN])[most].sum():,.0f}")
    by = (count.groupby(ro.index.str[:DISTRICT]).sum() / hh.groupby(hh.index.str[:4]).sum()) * 100
    print(by.sort_values(ascending=False).head(5).round(0).to_dict())
    land = wide(
        "landscape",
        [GN],
        ["rainfall_normal_1991_2020", "soil_ph", "soil_clay", "soil_cec", "elevation_mean",
         "surface_water_ever_share", "land_cover_cropland_share"],
    )  # fmt: skip
    dry = (land["rainfall_normal_1991_2020"] < 1750) & (hh.reindex(land.index) >= 50)
    x = land[dry].assign(pipes=pipes, density=wide_density())
    y = ro.reindex(x.index).fillna(0)
    bands = pd.cut(x["pipes"], [-1, 5, 25, 50, 75, 101])
    print("Drier areas: filtered water share by piped water share")
    print(y.groupby(bands, observed=True).agg(["mean", "size"]).round(1).to_string())
    guess = np.zeros(len(y))
    for a, b in GroupKFold(6).split(x, y, x.index.str[:DISTRICT]):
        model = HistGradientBoostingRegressor(max_iter=150, random_state=0)
        guess[b] = model.fit(x.iloc[a], y.iloc[a]).predict(x.iloc[b])
    print(f"Predicted in unseen districts: R2 {r2_score(y, guess):.2f}, {len(y):,} GNs")


def wide_density() -> pd.Series:
    return wide("census-2024-gnd-tables", [GN], ["population_density"]).iloc[:, 0]


def urban() -> None:
    """How urban is Sri Lanka, under different rules, on the same census?"""
    pop, density = population([GN]), wide_density()
    t = topic(["population_sector_urban_share", "households_cooking_firewood_share"])
    wells = ["protected", "semi_protected", "unprotected", "tube"]
    well = topic([f"households_water_{w}_well_share" for w in wells]).sum(axis=1)
    official = t["population_sector_urban_share"] / 100
    print(f"Official: {(pop * official).sum() / pop.sum():.1%}")
    ips = (pop >= 750) & (density > 500)
    ips &= (t["households_cooking_firewood_share"] < 95) & (well < 95)
    print(f"2016 research rule (750 people, 500/km2, wood and wells): {share_of(pop, ips):.1%}")
    shapes = pq.read_table(SPINE, columns=["geography_id", "geometry"]).to_pandas()
    shapes = shapes.drop_duplicates("geography_id").set_index("geography_id").loc[pop.index]
    geom = shapely.buffer(shapely.simplify(shapely.from_wkb(shapes["geometry"]), 0.0002), 0.0003)
    i, j = shapely.STRtree(geom).query(geom, predicate="intersects")
    touch = coo_matrix((np.ones(len(i)), (i, j)), shape=(len(pop), len(pop))).tocsr()
    for name, least, size in (("dense centres", 1500, 50_000), ("all urban clusters", 300, 5_000)):
        at = np.flatnonzero(density.to_numpy() >= least)
        label = connected_components(touch[at][:, at])[1]
        people = pop.iloc[at]
        inside = people.groupby(label).transform("sum") >= size
        print(f"Joined GNs over {least}/km2 ({name}): {people[inside].sum() / pop.sum():.1%}")
    hidden = (pop * (1 - official))[density >= 1500].sum()
    print(f"People at 1,500/km2 or more but not officially urban: {hidden:,.0f}")


def share_of(pop: pd.Series, where: pd.Series) -> float:
    return pop[where].sum() / pop.sum()


def cutoff() -> None:
    """Who had no unflooded road to a hospital, if every mapped flooded road was impassable?"""
    pbf = next((RAW / "osm/osm-sri-lanka").glob("*/sri-lanka-latest.osm.pbf"))
    net = travel_time.read_osm(pbf)
    s = net.seg
    u, v = np.array(s.u), np.array(s.v)
    out, back, km = np.array(s.car_f), np.array(s.car_b), np.array(s.length) / 1000
    folder = next((RAW / "unosat/unosat-ditwah-flood-2025").glob("*/FL20251128LKA_gdb.zip"))
    flood = pyogrio.read_dataframe(
        f"/vsizip/{folder}",
        layer="Multisensors_20251126_20251202_FloodExtent_SriLanka",
        columns=[],
        force_2d=True,
    ).geometry
    west, north, step, shape = 79.5, 10.0, 0.00025, (16800, 9600)
    grid = features.rasterize(
        ((p, 1) for p in shapely.get_parts(np.asarray(flood))),
        out_shape=shape,
        transform=transform.from_origin(west, north, step, step),
        dtype="uint8",
    )

    def flooded(part: float) -> np.ndarray:
        """Is the point this far along the straight line between the two ends under water?"""
        lon = net.lon[u] + part * (net.lon[v] - net.lon[u])
        lat = net.lat[u] + part * (net.lat[v] - net.lat[u])
        row = ((north - lat) / step).astype(int).clip(0, shape[0] - 1)
        col = ((lon - west) / step).astype(int).clip(0, shape[1] - 1)
        return grid[row, col] > 0

    ends = flooded(0.0) | flooded(1.0)
    car = np.isfinite(out) | np.isfinite(back)
    print(f"{km[car].sum():,.0f} km of road")
    nodes = np.unique(np.r_[u[car], v[car]])
    tree = cKDTree(flat_km(net.lon[nodes], net.lat[nodes]))
    sites = pq.read_table(BUILD / "landscape/features/healthsites-lk.parquet").to_pandas()
    sites = sites[sites["category"] == "hospital"]
    middle = shapely.centroid(shapely.from_wkb(sites["geometry"]))
    goal = np.unique(nodes[tree.query(flat_km(shapely.get_x(middle), shapely.get_y(middle)))[1]])

    def minutes(blocked: np.ndarray) -> np.ndarray:
        f, b = np.isfinite(out) & ~blocked, np.isfinite(back) & ~blocked
        cost = np.r_[out[f], back[b]] + 0.01
        pairs = (np.r_[v[f], u[b]], np.r_[u[f], v[b]])  # reversed: from hospitals outwards
        graph = coo_matrix((cost, pairs), shape=(len(net.lon),) * 2).tocsr()
        return dijkstra(graph, indices=goal, min_only=True) / 60

    w = cells()
    people = (w["weight"] * w["geography_id"].map(population([GN])).fillna(0)).to_numpy()
    at = nodes[tree.query(flat_km(w["lon"], w["lat"]))[1]]
    share = wide("events", [GN], ["flood_share_2025_ditwah"]).iloc[:, 0]
    dry = w["geography_id"].map(share).fillna(0).to_numpy() < 5
    before = minutes(np.zeros(len(u), bool))[at]
    ok = np.isfinite(before)
    print(f"{len(goal)} hospitals")
    cases = {"stretches with a flooded end": ends, "flooded end or middle": ends | flooded(0.5)}
    for name, wet in cases.items():
        after = minutes(wet)[at]
        cut = ok & ~np.isfinite(after)
        slow = ok & np.isfinite(after) & (after - np.where(ok, before, 0) > 10)
        print(f"{name}, {km[car & wet].sum():,.0f} km blocked:")
        print(f"  no dry route {people[cut].sum():,.0f} people,", end=" ")
        print(f"of them {people[cut & dry].sum():,.0f} in a GN less than 5% flooded")
        print(f"  over 10 minutes longer {people[slow].sum():,.0f}")


def rain_by_month() -> pd.DataFrame:
    path = next(
        (RAW / "wfp/wfp-chirps-rainfall-subnational").glob("*/lka-rainfall-subnat-full.csv")
    )
    rain = pd.read_csv(path, usecols=["date", "adm_level", "PCODE", "rfh"])
    rain = rain[rain["adm_level"] == 2]
    return rain.groupby([rain["date"].str[:7], "PCODE"])["rfh"].sum().unstack()


def paddy(indicator: str) -> pd.DataFrame:
    """District by season, all irrigation types together."""
    d = pq.read_table(
        BUILD / "research-panels/paddy-district-panel-1979-2026/observations.parquet",
        columns=["indicator_id", "geography_id", "period", "breakdown", "value"],
        filters=[("indicator_id", "=", indicator)],
    ).to_pandas()
    d = d[d["breakdown"].isna() & (d["geography_id"].str.len() == DISTRICT)]
    d["value"] = pd.to_numeric(d["value"], errors="coerce")
    d = d.drop_duplicates(["geography_id", "period"])
    return d.pivot(index="period", columns="geography_id", values="value")


def fever() -> None:
    """Does leptospirosis follow the paddy area? Dengue is the disease that should not."""
    area, rain = paddy("paddy_harvested_extent_ha"), rain_by_month()
    windows = {
        ("maha", "sowing"): (0, [10, 11, 12]), ("maha", "harvest"): (1, [2, 3, 4]),
        ("yala", "sowing"): (0, [4, 5, 6]), ("yala", "harvest"): (0, [8, 9, 10]),
    }  # fmt: skip
    for disease in ("leptospirosis", "dengue"):
        name = f"{disease}_cases_monthly"
        cases = panel("dengue-leptospirosis-monthly", [name])
        cases = cases[cases["geography_id"].str.len() == DISTRICT]
        cases = cases.pivot_table(index="period", columns="geography_id", values="value")
        for (season, stage), (ahead, months) in windows.items():
            rows = []
            for period in area.index[area.index.str.endswith(season)]:
                year = int(period[:4]) + ahead
                when = [f"{year}-{m:02d}" for m in months]
                if not set(when) <= set(cases.index):
                    continue
                wet = rain.loc[[str(pd.Period(when[0], "M") - 1), *when]].sum()
                total = cases.loc[when].sum(min_count=3)
                for g in area.columns:
                    rows.append((g, year, total.get(g), area.loc[period, g], wet.get(g)))
            z = pd.DataFrame(rows, columns=["g", "year", "cases", "ha", "rain"]).dropna()
            z = z[z["ha"] > 0]
            who = pd.get_dummies(z["g"]).to_numpy(float)
            when_ = pd.get_dummies(z["year"]).to_numpy(float)[:, 1:]
            trend = who * (z["year"].to_numpy()[:, None] - 2015)
            hold = np.hstack([who, when_, trend, np.log(z[["rain"]].to_numpy(float) + 1)])

            def left(v: np.ndarray, hold: np.ndarray = hold) -> np.ndarray:
                return v - hold @ np.linalg.lstsq(hold, v, rcond=None)[0]

            a = left(np.log(z["ha"].to_numpy(float)))
            c = left(np.log(z["cases"].to_numpy(float) + 1))
            rng, ids = np.random.default_rng(0), z["g"].to_numpy()
            groups = {g: np.flatnonzero(ids == g) for g in np.unique(ids)}
            boot = []
            for _ in range(500):
                k = np.concatenate([groups[g] for g in rng.choice(list(groups), len(groups))])
                boot.append(a[k] @ c[k] / (a[k] @ a[k]))
            low, high = np.quantile(boot, [0.025, 0.975])
            print(f"{disease}, {season} {stage}: {a @ c / (a @ a):+.2f}", end=" ")
            print(f"(95% {low:+.2f} to {high:+.2f}), {len(z)} district-seasons")


def fresh() -> None:
    """Between censuses, which estimate of GN population is closest to the 2024 count?"""
    worldpop = pd.read_parquet(POPWEIGHTS, columns=["geography_id", "raw_mass"])
    worldpop = worldpop.groupby("geography_id")["raw_mass"].sum()
    d = pd.DataFrame({"now": population([GN]), "old": matched_2012(), "map": worldpop}).dropna()
    d = d[(d["old"] >= 200) & (d["now"] >= 100)]
    for name, column in (("2012 census, scaled up evenly", "old"), ("WorldPop 2025", "map")):
        guess = d[column] * d["now"].sum() / d[column].sum()
        miss = (guess - d["now"]).abs() / d["now"]
        print(f"{name}: median miss {miss.median():.1%},", end=" ")
        print(f"off by over a fifth {(miss > 0.2).mean():.1%}")
    print(f"{len(d):,} GNs, both scaled to the same total")


def fertiliser() -> None:
    """Which districts lost least paddy yield in the 2021/22 Maha season?"""
    y = paddy("paddy_yield_kg_per_ha")
    y = y[y.index.str.endswith("maha")]
    land = wide(
        "landscape",
        [GN],
        ["soil_organic_carbon", "rainfall_normal_1991_2020", "land_cover_cropland_area"],
    )
    crop = land["land_cover_cropland_area"].fillna(0)
    place = land.index.str[:DISTRICT]

    def mean(c: str) -> pd.Series:
        return (land[c] * crop).groupby(place).sum() / crop.groupby(place).sum()

    soil, rain = mean("soil_organic_carbon"), mean("rainfall_normal_1991_2020")

    def link(i: int, control: bool) -> float:
        change = np.log(y.iloc[i] / y.iloc[i - 4 : i].mean())
        q = pd.concat([change, soil, rain], axis=1).dropna().rank().to_numpy()
        z = np.c_[np.ones(len(q)), q[:, 2:]] if control else np.ones((len(q), 1))
        a, b = (q[:, k] - z @ np.linalg.lstsq(z, q[:, k], rcond=None)[0] for k in (0, 1))
        return float(np.corrcoef(a, b)[0, 1])

    at = list(y.index).index("2021/22-maha")
    drop = np.expm1(np.log(y.iloc[at] / y.iloc[at - 4 : at].mean()))
    print(f"2021/22 Maha yield against the four seasons before: median {drop.median():.0%}")
    for control in (False, True):
        usual = [link(i, control) for i in range(4, len(y)) if i != at]
        low, high = np.nanquantile(usual, [0.05, 0.95])
        note = "allowing for rainfall" if control else "no control"
        print(f"Soil carbon and yield change, {note}: {link(at, control):+.2f}", end=" ")
        print(f"(other seasons {low:+.2f} to {high:+.2f})")


def houses() -> None:
    """Do places that lost people have more buildings than households?"""
    b = wide("landscape", [GN], ["buildings_mapped"]).iloc[:, 0]
    d = pd.DataFrame({"per": b / households(), "now": population([GN]), "old": matched_2012()})
    d = d.dropna()
    d = d[(d["old"] >= 200) & (d["now"] >= 100)]
    grew = d["now"] / d["old"]
    per_ds = pd.DataFrame({"per": d["per"], "grew": grew})
    per_ds -= per_ds.groupby(d.index.str[:DS]).transform("median")
    print(f"Rank correlation {d['per'].corr(grew, method='spearman'):+.2f};", end=" ")
    print(f"within DS divisions {per_ds['per'].corr(per_ds['grew'], method='spearman'):+.2f}")


PILOTS = {
    "schools": schools, "water": water, "cutoff": cutoff, "urban": urban, "fever": fever,
    "fresh": fresh, "fertiliser": fertiliser, "houses": houses,
}  # fmt: skip

if __name__ == "__main__":
    for pilot in sys.argv[1:] or list(PILOTS):
        print(f"\n== {pilot}")
        PILOTS[pilot]()
