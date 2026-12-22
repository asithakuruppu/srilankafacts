# Method: map layers and tables from research papers

Status: **private build, 2026-12-23, not published** · Code: `pipeline/slf/research_layers.py`, `research_layers_sources.py` · QA: [docs/qa/research-layers-2026-12-23/](../qa/research-layers-2026-12-23/) · Rights: [memo](../research/rights/research-layers.md) · Source list: [scan](../research/sources/research-paper-datasets-2026-12-23.md)

Legend: ✅ verified by me · 🟡 claimed by a source · ❌ not found / failed · ❓ assumption.

Twenty-one deposits are held as raw snapshots. Sixteen give values by place, one (rice) is withheld, one
gives boundaries only, and three are held without values. All rows are `machine_extracted`, and every
indicator is `downloads_only`.

| Dataset | What we store | Places | Trust |
|---|---|---|---|
| `coconut-palm-2020` | Closed-canopy coconut, 2020 | GN and up | Low side: misses home gardens |
| `wetlands-gwl-fcs30` | Eight wetland types, six years | GN and up | Map classes, not a survey |
| `tidal-flats-gtf30` | Tidal flat, six years | GN and up | Inside GN boundaries only |
| `rainfall-erosivity-gloreda` | Erosive force of rain, months and year | GN and up | 1 km, interpolated |
| `human-water-bodies` | Count and greatest area | GN and up | Complete above 10 ha only 🟡 |
| `global-dam-tracker` | Dams listed | GN and up | 64 of 75 have a location |
| `mineral-industries-indopacific` | Mines, plants, projects | GN and up | Locations approximate |
| `emsr851-ditwah` | Area examined, flooded, buildings marked | GN and up | Examined areas only |
| `pm25-western-province` | PM2.5 by month, 2025 | GN and up, Western | Model from five stations |
| `soil-depth` | Two estimates and an error | GN and up | Error as large as the pattern |
| `rainfall-phone-links` | Rain in nine months, 2019-2020 | District and up | About 28% low |
| `net-migration-2000-2019` | Net migration rate | District | Not usable for the war-year north |
| `gdp-per-capita-downscaled` | GDP per person, PPP, 1990-2024 | Province | Gaps filled by the authors |
| `gsm-gdp` | GDP per person, 2001-2025 | Province | Machine-learning estimate |
| `ceylon-population-1800-1938` | Population each year | Country | Reconstruction |
| `ceylon-trade-1825-1938` | Imports and exports | Country | Reconstruction |
| `rice-yield-1km` | Nothing: **withheld** | none | No agreement with official yields |
| `moh-areas-puttalam` | MOH, PHI and PHM shapes | 548 GN rows | Approval not stated |

## How places get values

Maps are summed over GN divisions with the same engine as the [landscape layers](landscape.md) and added up
the spine. Coarse cells (1 km and larger) are split into smaller squares and shared by position, which does
not add detail: a GN value from a 1 km map is still 1 km information. `information_footprint_ref` records it.

Model output for people and the economy, air, soil depth and phone-link rain is `preferred = false`.
DS values that the migration and GDP authors downscaled from districts or provinces are **not** ingested.

## Findings to know before using these

- **Rice yield is withheld.** District medians are close to official yields for two satellites (1.10 and
  1.07 times), but the correlation over about 300 district-years is 0.05 and -0.07. The third is 2.1 times
  too high. I checked that the grid is not upside down: 98% of cells fall on land as read, 75% if flipped ✅.
- **Phone-link rain is stored upside down.** Turned over, it follows held CHIRPS rainfall (correlation 0.86
  over 225 district-months); as stored it does not (0.39) ✅. Totals are still about 28% below CHIRPS. Seven of
  16 months are left out because more than 5% of the maps are missing.
- **Wetland trends are not safe to quote.** Permanent water goes from 78,063 ha (2010) to 128,546 ha (2022)
  while marsh falls by over a third. That may be classification, not change ❓. Its mangrove area in 2020 (23,624 ha) is
  36% above Global Mangrove Watch inside the same boundaries (17,333 ha).
- **Net migration in the north is not believable.** Twenty-year losses of 1,466 per 1,000 people in
  Mullaitivu and 1,210 in Kilinochchi exceed the population.
- **Ditwah floods.** Copernicus examined 43,767 ha of land in 18 areas and drew flooding on 4,386 ha.
  Places it did not examine have no row. Six announced products have no file, including Gampaha and Chilaw.
  Of 10,325 buildings marked, 9,799 are only "possibly damaged".
- **Water bodies: 1,456 found**, far fewer than the number of village tanks. It is not a tank list.
- **Soil depth** has a kriging error near 42 on a map that spans only 105 to 169. The unit is not stated;
  centimetres is assumed ❓.
- **Periods.** Erosivity, soil depth, dams, water bodies and minerals carry their publication year, because
  the deposits give no single measurement year ❓.

## Held without values

- `groundwater-ckdu`: ranges and averages for four areas, no coordinates, plus-minus signs lost in the file.
- `groundwater-jaffna`: the supplement holds figure captions, no data.
- `reservoir-sediment-metals`: old `.xls`, which needs a new dependency to read. Not opened ❌.

## Could not be fetched

| Source | Why |
|---|---|
| Births by district, 1900-1954 (UK Data Service) | Needs the lead's registration and terms |
| Presidential results 1982-2015, irrigation vulnerability, BRIGHT survey (Harvard Dataverse) | Refuses automated reading; not bypassed |
| FIRED burned-area events (Colorado) | Server error 503 |
| Suicide counts 1880-2015 (Bristol) | Connection reset; also needs a sensitivity decision |
| Drought index, MODIS paddy, Colombo heat | Locked or embargoed by the authors |

## Run

```bash
uv run slf research-layers snapshot
uv run slf research-layers build
```

The snapshot is about 4 GB. For the global archives only the Sri Lankan files are fetched. Build
`research-panels` first for the rice check. Output goes to `data/build/research-layers/`.
