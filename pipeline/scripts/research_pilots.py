"""Small feasibility pilots behind docs/research/research-projects-2026-12-24.md.

Exploratory only: nothing here is published, and no result is a finding.
Run in pipeline/:  uv run python scripts/research_pilots.py [flood scale shrink ...]
Reads data/build and data/raw; writes nothing.
"""

import sys
from collections.abc import Callable, Iterable
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import r2_score
from sklearn.model_selection import GroupKFold, KFold

BUILD = Path("data/build")
RAW = Path("data/raw")
GN, DS, DISTRICT = 9, 6, 4  # length of a p-code at each level


def wide(table: str, levels: Iterable[int], indicators: Iterable[str] | None = None):
    """One row per place, one column per indicator (@period when there are several)."""
    path = BUILD / table / "observations.parquet"
    cols = ["indicator_id", "geography_id", "period", "value"]
    keep = [("indicator_id", "in", list(indicators))] if indicators else None
    t = pq.read_table(path, columns=cols, filters=keep)
    lengths = pc.utf8_length(t["geography_id"])  # type: ignore[attr-defined]
    t = t.filter(pc.is_in(lengths, value_set=pa.array(list(levels), pa.int32())))
    d = t.to_pandas()
    d["value"] = pd.to_numeric(d["value"], errors="coerce")
    several = d.groupby("indicator_id")["period"].transform("nunique") > 1
    d["key"] = d["indicator_id"].where(~several, d["indicator_id"] + "@" + d["period"])
    d = d.drop_duplicates(["geography_id", "key"])
    return d.pivot(index="geography_id", columns="key", values="value")


def panel(name: str, indicators: list[str]) -> pd.DataFrame:
    d = pq.read_table(
        BUILD / "research-panels" / name / "observations.parquet",
        columns=["indicator_id", "geography_id", "period", "value"],
        filters=[("indicator_id", "in", indicators)],
    ).to_pandas()
    d["value"] = pd.to_numeric(d["value"], errors="coerce")
    return d


def population(levels: Iterable[int]) -> pd.Series:
    return wide("census-2024-gnd-tables", levels, ["population_total"])["population_total"]


def flood() -> None:
    """How far apart are counts of people exposed to the Ditwah flood?"""
    book = next((RAW / "unosat").glob("**/UNOSAT_PopulationExposure*.xlsx"))
    sheet = openpyxl.load_workbook(book, data_only=True).worksheets[0]
    total = next(r for r in sheet.iter_rows(values_only=True) if r and r[0] == "Total")
    nums = [v for v in total if isinstance(v, int | float)]
    print(f"UNOSAT, 26-30 Nov: {nums[-1]:,.0f} people, {nums[-2]:,.0f} km2")
    fao = pq.read_table(
        BUILD / "new-sources/fao-eve-flood-exposure/observations.parquet",
        columns=["period", "breakdown", "value"],
        filters=[("indicator_id", "=", "flood_exposed_people")],
    ).to_pandas()
    fao["value"] = pd.to_numeric(fao["value"])
    fao = fao[fao["period"].between("2025-11-01", "2025-12-21")]
    print(fao.pivot_table(index="period", columns="breakdown", values="value", aggfunc="sum"))
    share = wide("events", [GN], ["flood_share_2025_ditwah"])["flood_share_2025_ditwah"]
    weights = pd.read_parquet(
        BUILD / "grid-popweighted/gn_h3r9_popweights_2024.parquet",
        columns=["geography_id", "raw_mass"],
    )
    worldpop = weights.groupby("geography_id")["raw_mass"].sum()
    d = pd.DataFrame({"census": population([GN]), "worldpop": worldpop, "f": share}).dropna()
    gap = (d["worldpop"] - d["census"]).abs() / d["census"].clip(lower=1)
    print(f"WorldPop 2025 vs Census 2024, {len(d):,} GNs: median gap {gap.median():.1%},")
    print(f"  {(gap > 0.5).mean():.1%} of GNs differ by more than half")
    west = d.index.str[:DISTRICT].isin(["LK11", "LK12"])
    for base in ("census", "worldpop"):
        wet = d[base] * d["f"] / 100
        print(f"People x flooded share of GN, {base}: {wet.sum():,.0f}", end="")
        print(f" ({wet[west].sum() / wet.sum():.1%} in Colombo and Gampaha)")


def scale() -> None:
    """Do relationships between indicators strengthen as areas get bigger?"""
    topic = wide("census-2024-topic-tables", [GN])
    shares = [
        c
        for c in topic
        if c.endswith("_share")
        and not c.startswith("housing_")
        and not any(w in c for w in ("ethnicity", "religion", "population_local_authority"))
    ]
    pop = ["population_density", "persons_per_occupied_housing_unit", "sex_ratio"]
    land = [
        "elevation_mean", "slope_mean", "land_cover_tree_share", "land_cover_cropland_share",
        "land_cover_built_up_share", "surface_water_ever_share", "rainfall_normal_1991_2020",
        "canopy_height_mean",
    ]  # fmt: skip
    x = topic[shares].join(wide("census-2024-gnd-tables", [GN], pop))
    x = x.join(wide("landscape", [GN], land))
    x = x[[c for c in x if x[c].notna().mean() > 0.9 and (x[c].fillna(0) != 0).mean() > 0.2]]
    x = x.fillna(0)
    pairs = np.triu_indices(x.shape[1], 1)

    def strength(frame: pd.DataFrame) -> np.ndarray:
        return np.abs(frame.rank().corr().to_numpy()[pairs])

    base = strength(x)
    print(f"{x.shape[1]} indicators, {len(base):,} pairs, {len(x):,} GNs")
    print(f"GN: median |r| {np.nanmedian(base):.3f}")
    rng = np.random.default_rng(0)
    for label, size in (("DS", DS), ("District", DISTRICT)):
        key = x.index.str[:size].to_numpy()
        real = strength(x.groupby(key).mean())
        fake = [strength(x.groupby(rng.permutation(key)).mean()) for _ in range(12)]
        doubled = np.mean([np.mean(f > 2 * base) for f in fake])
        print(
            f"{label}: median |r| {np.nanmedian(real):.3f}"
            f" (random groups {np.mean([np.nanmedian(f) for f in fake]):.3f});"
            f" at least doubled {np.mean(real > 2 * base):.1%} (random groups {doubled:.1%})"
        )


def shrink() -> None:
    """Where did people leave between 2012 and 2024, and did building stop there?"""
    m = pd.read_csv(BUILD / "history/gn_matches_2012_2024.csv", dtype={"gn_2024": str})
    m = m[(m["match_layer"] == "number_and_name") & m["gn_2024"].notna()]
    m["id"] = "LK" + m["gn_2024"]
    m = m[~m["id"].duplicated(keep=False)].set_index("id")
    built = wide("landscape", [GN], ["built_up_surface_area"])
    older = wide("census-2024-gnd-tables", [GN], ["population_age_60_plus_share"])
    d = pd.DataFrame(
        {
            "p12": m["total"],
            "p24": population([GN]),
            "b10": built["built_up_surface_area@2010"],
            "b20": built["built_up_surface_area@2020"],
            "old": older["population_age_60_plus_share"],
        }
    ).dropna()
    d = d[(d["p12"] >= 200) & (d["p24"] >= 100)]
    d["people"] = np.log(d["p24"] / d["p12"])
    d["building"] = np.log((d["b20"] + 0.05) / (d["b10"] + 0.05))
    print(f"{len(d):,} GNs matched on number and name; together they grew")
    print(f"  {d['p24'].sum() / d['p12'].sum() - 1:.1%}, but {(d['people'] < 0).mean():.1%} lost")
    print(f"  people and {(d['p24'] < 0.9 * d['p12']).mean():.1%} lost more than a tenth")
    r = d[["people", "building", "old"]].corr(method="spearman")["people"]
    print(f"Modelled built-up area rose 2010-2020 in {(d['building'] > 0).mean():.1%} of them")
    print(f"Rank correlation of growth with built-up growth {r['building']:.2f},")
    print(f"  with the share aged 60 and over {r['old']:.2f}")
    c = pd.read_csv(BUILD / "history/ds_comparison_2012_2024.csv")["growth_pct"].dropna()
    print(f"DS divisions that lost people: {(c < 0).sum()} of {len(c)}")


TARGETS = [
    "population_density", "households_cooking_firewood_share", "households_cooking_gas_share",
    "households_water_pipe_nwsdb_share", "households_water_protected_well_share",
    "households_toilet_within_unit_exclusive_share", "population_sector_estate_rural_share",
    "population_age_60_plus_share", "population_age_0_14_share",
]  # fmt: skip


def satellite(targets: Iterable[str] = TARGETS) -> None:
    """Which census facts can land, climate and buildings predict in unseen districts?"""
    land = wide("landscape", [GN])
    skip = ("places_", "school", "health", "wikidata", "map_sheets", "_error", "_area")
    x = land[[c for c in land if not any(s in c for s in skip) and "rainfall_annual" not in c]]
    x = x.assign(buildings=land["buildings_mapped"] / land["terrain_measured_area"])
    topic = wide("census-2024-topic-tables", [GN], [*TARGETS, "households_total"])
    pop = wide("census-2024-gnd-tables", [GN], TARGETS)
    y = topic.join(pop[[c for c in pop if c not in topic]])
    y["population_density"] = np.log(y["population_density"].clip(lower=1))
    x = x.loc[x.index.intersection(y.index[y["households_total"] >= 100])]
    print(f"{len(x):,} GNs, {x.shape[1]} land and building features, no coordinates")
    for name in targets:
        v = y[name].reindex(x.index).dropna()
        a, b, district = x.loc[v.index].to_numpy(), v.to_numpy(), v.index.str[:DISTRICT]
        score = []
        for split in (GroupKFold(5), KFold(5, shuffle=True, random_state=0)):
            guess = np.zeros(len(b))
            groups = district if isinstance(split, GroupKFold) else None
            for train, test in split.split(a, b, groups):
                model = HistGradientBoostingRegressor(
                    max_iter=60, learning_rate=0.15, max_leaf_nodes=24, max_bins=64, random_state=0
                )
                guess[test] = model.fit(a[train], b[train]).predict(a[test])
            score.append(r2_score(b, guess))
        print(f"{name}: R2 {score[0]:.2f} unseen districts, {score[1]:.2f} random", flush=True)


def tanks() -> None:
    """Do districts with more tank water lose less paddy in dry seasons?"""
    rain = pd.read_csv(
        next((RAW / "wfp/wfp-chirps-rainfall-subnational").glob("*/lka-rainfall-subnat-full.csv")),
        usecols=["date", "adm_level", "PCODE", "rfh"],
    )
    rain = rain[rain["adm_level"] == 2]
    when = pd.to_datetime(rain["date"])
    rain["month"] = when.dt.year * 12 + when.dt.month - 1
    monthly = rain.groupby(["PCODE", "month"])["rfh"].sum().to_dict()
    names = ["paddy_sown_extent_ha", "paddy_harvested_extent_ha"]
    w = panel("paddy-district-panel-1979-2026", names).pivot_table(
        index=["geography_id", "period"], columns="indicator_id", values="value", aggfunc="sum"
    )
    w = w.reset_index()
    w = w[w["geography_id"].str.len() == DISTRICT].dropna()
    w = w[w[names[0]] > 500]
    maha = w["period"].str.endswith("maha")
    first = w["period"].str[:4].astype(int) * 12 + np.where(maha, 8, 2)  # Sep-Feb, Mar-Aug
    w["rain"] = [
        sum(monthly.get((g, m), np.nan) for m in range(f, f + 6))
        for g, f in zip(w["geography_id"], first, strict=True)
    ]
    w["season"] = np.where(maha, "maha", "yala")
    w = w.dropna(subset=["rain"])
    by = w.groupby(["geography_id", "season"])
    w["dry"] = -((w["rain"] - by["rain"].transform("mean")) / by["rain"].transform("std"))
    w["dry"] = w["dry"].clip(lower=0)
    w["lost"] = (1 - w[names[1]] / w[names[0]]).clip(0, 1)
    w["sown"] = np.log(w[names[0]])
    water = wide("research-layers/human-water-bodies", [DISTRICT], ["human_water_body_area"])
    paddy = w[w["season"] == "maha"].groupby("geography_id")[names[0]].mean()
    density = np.log(water["human_water_body_area"].reindex(paddy.index) / paddy + 1e-4).dropna()
    density = (density - density.mean()) / density.std()
    normal = wide("landscape", [DISTRICT], ["rainfall_normal_1991_2020"]).iloc[:, 0]
    normal = normal.reindex(density.index)
    normal = (normal - normal.mean()) / normal.std()
    w = w[w["geography_id"].isin(density.index)]
    rng = np.random.default_rng(0)
    print(f"{len(w):,} district-seasons, {len(density)} districts, {w['period'].min()} on")
    for season, q in w.groupby("season"):
        fixed = pd.get_dummies(q[["geography_id", "period"]]).to_numpy(float)
        basis = np.linalg.svd(fixed, full_matrices=False)
        u = basis[0][:, basis[1] > 1e-8]

        def rid(v: np.ndarray, u: np.ndarray = u) -> np.ndarray:
            return v - u @ (u.T @ v)

        def fit(outcome: str, t: pd.Series, climate: bool, q: pd.DataFrame = q) -> np.ndarray:
            dry, place = q["dry"].to_numpy(), q["geography_id"]
            terms = [dry, dry * place.map(t).to_numpy()]
            if climate:  # tank-rich districts are also the dry ones
                terms.append(dry * place.map(normal).to_numpy())
            z = np.column_stack([rid(v) for v in terms])
            return np.linalg.lstsq(z, rid(q[outcome].to_numpy()), rcond=None)[0]

        for outcome in ("lost", "sown"):
            for climate in (False, True):
                c = fit(outcome, density, climate)
                shuffled = [
                    fit(outcome, pd.Series(rng.permutation(density), density.index), climate)[1]
                    for _ in range(400)
                ]
                p = np.mean(np.abs(shuffled) >= abs(c[1]))
                note = "with climate control" if climate else "no control"
                print(f"{season} {outcome}, {note}: per SD drier {c[0]:+.3f};", end=" ")
                print(f"x tank water {c[1]:+.3f}, permutation p={p:.3f}")


def dengue() -> None:
    """Placebo test: is dengue after Ditwah linked to flooding more than in other years?"""
    name = "dengue_cases_weekly_harmonised"
    d = panel("dengue-weekly-panel-2010-2026", [name])
    week = d["period"].str[6:].astype(int).clip(upper=52)
    d["t"] = d["period"].str[:4].astype(int) * 52 + week
    cases = d.groupby(["geography_id", "t"])["value"].sum().unstack(fill_value=0)
    share = wide("events", [DISTRICT], ["flood_share_2025_ditwah"]).iloc[:, 0].reindex(cases.index)

    def total(a: int, b: int) -> pd.Series:
        return cases[[c for c in cases if a <= c < b]].sum(axis=1)

    rain = wide("landscape", [DISTRICT], ["rainfall_normal_1991_2020"]).iloc[:, 0]
    wetness = rain.reindex(cases.index).rank()

    def beyond_rain(v: pd.Series) -> np.ndarray:
        r = v.rank()
        return (r - np.polyval(np.polyfit(wetness, r, 1), wetness)).to_numpy()

    print("Rank correlation of 2025 flood share with dengue change (allowing for mean rainfall)")
    for year in range(2013, 2026):
        a, b = year * 52 + 52, year * 52 + 74  # weeks 4 to 26 after late November
        before = sum(total(a - 52 * k, b - 52 * k) for k in (1, 2, 3)) / 3
        change = np.log((total(a, b) + 5) / (before + 5))
        plain = change.corr(share, method="spearman")
        held = np.corrcoef(beyond_rain(change), beyond_rain(share))[0, 1]
        print(f"{year}: {plain:+.2f} ({held:+.2f})")


PILOTS: dict[str, Callable[[], None]] = {
    "flood": flood, "scale": scale, "shrink": shrink,
    "satellite": satellite, "tanks": tanks, "dengue": dengue,
}  # fmt: skip

if __name__ == "__main__":
    for pilot in sys.argv[1:] or list(PILOTS):
        print(f"\n== {pilot}")
        PILOTS[pilot]()
