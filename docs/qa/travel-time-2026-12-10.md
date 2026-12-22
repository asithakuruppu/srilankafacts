# Travel time build: QA

All times are **modelled** (D-066). Nothing below is a measured journey time.

## Inputs

| Input | Snapshot | sha256 (first 16) |
|---|---|---|
| osm | `raw/osm/osm-sri-lanka/20261117T034413Z/sri-lanka-latest.osm.pbf` (20261117T034413Z) | `2f3b68a8f8e6b6cf` |
| airports | `raw/ourairports/ourairports/20261210T173422Z/airports.csv` (20261210T173422Z) | `16fa58e84f97f57c` |
| routes | `raw/openflights/openflights-routes/20261210T173427Z/routes.dat` (20261210T173427Z) | `bd373706238134f6` |
| ne_countries | `raw/natural-earth/natural-earth/20261210T181321Z/ne_50m_admin_0_countries.zip` (20261210T181321Z) | `5fed433373581fa6` |
| ne_land | `raw/natural-earth/natural-earth/20261210T173433Z/ne_50m_land.zip` (20261210T173433Z) | `0b8e670cf80dce9c` |
| ne_places | `raw/natural-earth/natural-earth/20261210T181029Z/ne_110m_populated_places.zip` (20261210T181029Z) | `29b901a2ae0a7457` |

## Sri Lanka network

- OSM ways kept: 340,267; full network 598,603 nodes, 710,061 segments.
- Browser graph (main roads, rail, ferries): 26,916 nodes, 65,861 directed edges.
- Stations tagged: 293; snapped to rail within 300 m: 251; not snapped: 41; walk links to roads: 133.
- Edges clipped at 18 h: 0.
- Land cells (0.01°): 54,116. Unreachable by car: 1,119 (1,119 more than 5 km from a road); by public transport: 1,067.
- Median access leg from a cell to the browser graph: car 10.4 min, walk to a bus road 27.0 min.

Ways dropped by tag (not part of the routable network):

| Tag value | Ways |
|---|---:|
| ? | 568 |
| service | 476 |
| rail | 446 |
| platform | 128 |
| construction | 123 |
| residential | 101 |
| station | 97 |
| track | 54 |
| corridor | 34 |
| raceway | 25 |
| unclassified | 22 |
| living_street | 20 |
| proposed | 11 |
| path | 10 |
| busway | 10 |
| tertiary | 9 |
| turntable | 9 |
| halt | 9 |
| services | 9 |
| primary | 8 |

## Plausibility: modelled times from Colombo (Fort)

Reference journey times were **not** checked against any source (❓). These rows are for the lead to judge against experience.

| To | Car | Public transport (modelled) |
|---|---|---|
| Colombo (Fort) | 0 h 01 min | 0 h 02 min |
| Kandy | 1 h 57 min | 3 h 12 min |
| Galle | 1 h 40 min | 2 h 47 min |
| Jaffna | 6 h 34 min | 9 h 34 min |
| Trincomalee | 4 h 12 min | 6 h 42 min |
| Nuwara Eliya | 2 h 46 min | 4 h 29 min |

## World

- Airports with an IATA code (OurAirports): 8,800; non-stop route pairs (OpenFlights 2014): 37,594.
- Route airports with no OurAirports match (dropped): 97 (AGM, AGN, AOQ, AOS, CGA, CXH, DHB, DIW, DOK, DSA, EDA, ELV, ETH, EXI, FBS, FRU, HOD, HYG, HYL, IKE, IOQ, IOT, ISN, IUI, JJA, JNN, JNS, JUK, JUU, KAE, KCC, KGQ, KHQ, KIV, KKB, KPB, KPR, KTB, KUZ, KVD …).
- Airports reachable from CMB: 3,282.
- Colombo (Fort) to CMB by car (model): 44.4 min.
- Land cells (0.25°, 60°S to 90°N): 252,203; reached: 252,167; not reached (more than 1500 km from a reachable airport): 36.

## Files

| File | Bytes |
|---|---:|
| lk_graph.bin | 793,204 |
| lk_grid.bin | 649,392 |
| lk_outline.json | 86,124 |
| world.bin | 3,456,000 |
| world.json | 265,725 |
| world_outline.json | 897,406 |
