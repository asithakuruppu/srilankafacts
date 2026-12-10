# Travel time build: QA

All times are **modelled** (D-066). Nothing below is a measured journey time.

## Inputs

| Input | Snapshot | sha256 (first 16) |
|---|---|---|
| osm | `raw/osm/osm-sri-lanka/20261117T034413Z/sri-lanka-latest.osm.pbf` (20261117T034413Z) | `2f3b68a8f8e6b6cf` |
| airports | `raw/ourairports/ourairports/20261210T173422Z/airports.csv` (20261210T173422Z) | `16fa58e84f97f57c` |
| routes | `raw/openflights/openflights-routes/20261210T173427Z/routes.dat` (20261210T173427Z) | `bd373706238134f6` |
| opensky | `raw/opensky/opensky-flightlist/20261210T192124Z/flightlist_20191101_20191130.csv.gz` (20261210T192124Z) | `d8ce38005ae3dcb4` |
| ne_countries | `raw/natural-earth/natural-earth/20261210T181321Z/ne_50m_admin_0_countries.zip` (20261210T181321Z) | `5fed433373581fa6` |
| ne_land | `raw/natural-earth/natural-earth/20261210T173433Z/ne_50m_land.zip` (20261210T173433Z) | `0b8e670cf80dce9c` |
| ne_places | `raw/natural-earth/natural-earth/20261210T194108Z/ne_10m_populated_places_simple.zip` (20261210T194108Z) | `2963ee08f7743f13` |
| dem | `raw/copernicus/copernicus-dem-glo30/ (12 tiles)` (20261117T033209Z) | `2c4a64ba7c12ecd9` |
| ne_relief | `raw/natural-earth/natural-earth/20261210T194141Z/SR_50M.zip` (20261210T194141Z) | `ff810f5f2747463f` |

## Sri Lanka network

- OSM ways kept: 340,267; full network 598,603 nodes, 710,061 segments.
- Browser graph (main roads, rail, ferries): 26,916 nodes, 65,861 directed edges.
- Stations tagged: 293; snapped to rail within 300 m: 251; not snapped: 41; walk links to roads: 133.
- Edges clipped at 18 h: 0.
- Land cells (0.01°): 54,874. Unreachable by car: 86 (86 more than 25 km from a road, or only across water); by public transport: 85. Cells more than 5 km from any usable road, or more than 1 h from the main network by their own access leg (hatched on the page): 5,285.
- Cells snap to the nearest point on a usable road (points every 100 m), and only to the largest connected piece of the main-road graph: car 95.3% of graph nodes, public transport 99.0%.
- Median access leg from a cell to the browser graph: car 11.9 min, walk to a bus road 27.1 min.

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
| Kandy | 3 h 16 min | 3 h 18 min |
| Galle | 2 h 25 min | 3 h 19 min |
| Jaffna | 9 h 10 min | 9 h 38 min |
| Trincomalee | 5 h 59 min | 7 h 22 min |
| Nuwara Eliya | 5 h 05 min | 5 h 52 min |

## World

- Airports with an IATA code (OurAirports): 8,800; non-stop route pairs used: 27,439 (observed by OpenSky in November 2019: 6,061; from OpenFlights 2014 where OpenSky did not cover one of the two airports: 21,378; OpenFlights pairs dropped because both airports were covered but the route was not seen: 11,560).
- OpenSky airports covered: 2,077. Colombo (CMB) covered: False.
- Flight time: observed median airborne time + 20 min where a pair was observed; otherwise km / 860.4 km/h + 40.4 min, fitted to observed pairs (median error 7.8 min).
- Route airports with no OurAirports match (dropped): 97 (AGM, AGN, AOQ, AOS, CGA, CXH, DHB, DIW, DOK, DSA, EDA, ELV, ETH, EXI, FBS, FRU, HOD, HYG, HYL, IKE, IOQ, IOT, ISN, IUI, JJA, JNN, JNS, JUK, JUU, KAE, KCC, KGQ, KHQ, KIV, KKB, KPB, KPR, KTB, KUZ, KVD …).
- Airports reachable from CMB: 3,061.
- Colombo (Fort) to CMB by car (model): 66.2 min.
- Land cells (0.25°, 60°S to 90°N): 252,203; reached: 252,167; not reached (more than 1500 km from a reachable airport): 36.

## Files

| File | Bytes |
|---|---:|
| lk_graph.bin | 793,204 |
| lk_grid.bin | 713,362 |
| lk_outline.json | 86,124 |
| lk_relief.png | 433,940 |
| world.bin | 3,456,000 |
| world.json | 406,400 |
| world_outline.json | 897,406 |
| world_relief.png | 777,410 |

## Car speed calibration

Fitted factors: expressway 0.741, A road 0.786, B road 0.521, minor road 0.585, winding 1.368, congestion 1.085. Speed limits: {'expressway, A and B roads': "lead's figures (expressway 100; A/B 70 outside towns, 50 inside); not yet checked against the gazette", 'other classes': 'assumption'}

| Set | Trips | Median abs error (min) | 90th pct (min) | Median relative |
|---|---:|---:|---:|---:|
| fit | 32 | 17.7 | 55.0 | -0.011 |
| holdout | 30 | 16.3 | 73.2 | 0.005 |
| compare | 29 | 49.2 | 112.6 | 0.332 |

Colombo check (A and B roads): model 25.4 km/h in the metropolitan region and 18.7 km/h in the city; published averages 17 and 12 km/h (https://uncrd.un.org/sites/default/files/8th-est_p5_colombo-metroplitan.pdf).

Per trip (minutes; compare = another routing model, not reality):

| Trip | From | To | Set | Published | Model | Error |
|---|---|---|---|---:|---:|---:|
| T039 | Tissamaharama | Mirissa | fit | 210 | 131.5 | -78.5 |
| T034 | Bandaranaike airport (Katunayake) | Sigiriya | holdout | 270 | 198.7 | -71.3 |
| T036 | Sigiriya | Kandy | holdout | 210 | 142.6 | -67.4 |
| T047 | Anuradhapura | Jaffna | fit | 330 | 275.4 | -54.6 |
| T025 | Colombo | Arugam Bay | fit | 480 | 430.1 | -49.9 |
| T044 | Sigiriya | Trincomalee | holdout | 195 | 146.4 | -48.6 |
| T035 | Negombo | Sigiriya | fit | 255 | 208 | -47 |
| T017 | Colombo | Sigiriya | fit | 270 | 231.4 | -38.6 |
| T050 | Colombo | Sigiriya | holdout | 270 | 231.4 | -38.6 |
| T051 | Colombo | Nuwara Eliya | fit | 330 | 294.3 | -35.7 |
| T009 | Colombo | Yala National Park (Palatupana) | fit | 330 | 294.6 | -35.4 |
| T016 | Colombo | Dambulla | holdout | 240 | 206.2 | -33.8 |
| T029 | Colombo | Haputale | fit | 330 | 300.2 | -29.8 |
| T055 | Galle | Yala National Park (Palatupana) | fit | 210 | 188.3 | -21.7 |
| T028 | Colombo | Ella | holdout | 360 | 340.6 | -19.4 |
| T057 | Bandaranaike airport (Katunayake) | Kandy | fit | 180 | 162.7 | -17.3 |
| T007 | Colombo | Tangalle | fit | 210 | 193.1 | -16.9 |
| T006 | Colombo | Mirissa | holdout | 180 | 164 | -16 |
| T030 | Colombo | Badulla | holdout | 390 | 374.7 | -15.3 |
| T004 | Colombo | Hikkaduwa | holdout | 150 | 136.7 | -13.3 |
| T003 | Colombo | Bentota | fit | 120 | 108.6 | -11.4 |
| T020 | Colombo | Mihintale | holdout | 300 | 290.5 | -9.5 |
| T013 | Colombo | Pinnawala | fit | 150 | 141.8 | -8.2 |
| T045 | Trincomalee | Bandaranaike airport (Katunayake) | fit | 330 | 322 | -8 |
| T005 | Colombo | Galle | fit | 150 | 143.9 | -6.1 |
| T026 | Colombo | Nuwara Eliya | holdout | 300 | 294.3 | -5.7 |
| T048 | Colombo | Kandy | holdout | 195 | 191.6 | -3.4 |
| T040 | Mirissa | Galle | holdout | 52.5 | 49.4 | -3.1 |
| T022 | Colombo | Trincomalee | holdout | 360 | 357.4 | -2.6 |
| T090 | Peliyagoda interchange (E03) | Katunayake end of E03 | fit | 20 | 19.5 | -0.5 |
| T037 | Kandy | Nuwara Eliya | fit | 180 | 180.3 | +0.3 |
| T041 | Sigiriya | Dambulla | fit | 25 | 25.5 | +0.5 |
| T042 | Sigiriya | Polonnaruwa | holdout | 90 | 90.7 | +0.7 |
| T008 | Colombo | Hambantota | holdout | 240 | 241 | +1 |
| T010 | Colombo | Udawalawe | holdout | 240 | 241.5 | +1.5 |
| T018 | Colombo | Polonnaruwa | holdout | 300 | 301.7 | +1.7 |
| T089 | Colombo | Gampaha | fit | 55 | 59.3 | +4.3 |
| T011 | Colombo | Ratnapura | fit | 150 | 154.4 | +4.4 |
| T001 | Colombo | Negombo | fit | 45 | 50.2 | +5.2 |
| T027 | Colombo | Nanu Oya | fit | 270 | 278.2 | +8.2 |
| T049 | Colombo | Galle | fit | 135 | 143.9 | +8.9 |
| T080 | Bandarawela | Ella | compare | 13 | 22.1 | +9.1 |
| T038 | Nuwara Eliya | Ella | holdout | 120 | 129.5 | +9.5 |
| T015 | Colombo | Matale | fit | 210 | 220.1 | +10.1 |
| T014 | Colombo | Kandy | holdout | 180 | 191.6 | +11.6 |
| T059 | Colombo | Negombo | compare | 37 | 50.2 | +13.2 |
| T091 | Kottawa interchange (E01) | Galle interchange (E01) | fit | 65 | 78.9 | +13.9 |
| T052 | Kandy | Nuwara Eliya | holdout | 165 | 180.3 | +15.3 |
| T012 | Colombo | Kurunegala | holdout | 120 | 136.7 | +16.7 |
| T023 | Colombo | Pasikudah | fit | 390 | 408 | +18 |
| T088 | Colombo | Gampaha | holdout | 41 | 59.3 | +18.3 |
| T058 | Bandaranaike airport (Katunayake) | Galle | holdout | 120 | 139.1 | +19.1 |
| T070 | Sigiriya | Anuradhapura | compare | 91 | 111.9 | +20.9 |
| T043 | Sigiriya | Anuradhapura | fit | 90 | 111.9 | +21.9 |
| T021 | Colombo | Wilpattu National Park (Hunuwilagama) | fit | 240 | 262.1 | +22.1 |
| T079 | Haputale | Ella | compare | 26 | 49.6 | +23.6 |
| T072 | Sigiriya | Trincomalee | compare | 120 | 146.4 | +26.4 |
| T071 | Sigiriya | Polonnaruwa | compare | 64 | 90.7 | +26.7 |
| T054 | Colombo | Trincomalee | holdout | 330 | 357.4 | +27.4 |
| T024 | Colombo | Batticaloa | holdout | 420 | 451.7 | +31.7 |
| T060 | Colombo | Galle | compare | 111 | 143.9 | +32.9 |
| T074 | Kandy | Sigiriya | compare | 108 | 141.7 | +33.7 |
| T002 | Colombo | Kalutara | holdout | 60 | 96.2 | +36.2 |
| T085 | Arugam Bay | Tissamaharama | compare | 168 | 205.8 | +37.8 |
| T019 | Colombo | Anuradhapura | fit | 270 | 308 | +38 |
| T078 | Nuwara Eliya | Haputale | compare | 57 | 97.2 | +40.2 |
| T081 | Tangalle | Ella | compare | 145 | 190.2 | +45.2 |
| T082 | Mirissa | Ella | compare | 174 | 219.9 | +45.9 |
| T083 | Galle | Ella | compare | 187 | 234.3 | +47.3 |
| T063 | Colombo | Dambulla | compare | 158 | 206.2 | +48.2 |
| T084 | Arugam Bay | Ella | compare | 149 | 198.2 | +49.2 |
| T062 | Colombo | Sigiriya | compare | 181 | 231.4 | +50.4 |
| T073 | Anuradhapura | Jaffna | compare | 223 | 275.4 | +52.4 |
| T031 | Colombo | Vavuniya | fit | 300 | 355 | +55 |
| T086 | Trincomalee | Batticaloa | compare | 173 | 231.2 | +58.2 |
| T061 | Colombo | Kandy | compare | 132 | 191.6 | +59.6 |
| T077 | Nuwara Eliya | Ella | compare | 69 | 129.5 | +60.5 |
| T087 | Batticaloa | Arugam Bay | compare | 126 | 188.3 | +62.3 |
| T067 | Colombo | Trincomalee | compare | 283 | 357.4 | +74.4 |
| T064 | Colombo | Anuradhapura | compare | 223 | 308 | +85 |
| T075 | Kandy | Nuwara Eliya | compare | 92 | 180.3 | +88.3 |
| T056 | Galle | Jaffna | holdout | 540 | 630.3 | +90.3 |
| T033 | Colombo | Jaffna | fit | 450 | 547.6 | +97.6 |
| T046 | Colombo | Jaffna | holdout | 450 | 547.6 | +97.6 |
| T065 | Colombo | Nuwara Eliya | compare | 183 | 294.3 | +111.3 |
| T069 | Colombo | Jaffna | compare | 435 | 547.6 | +112.6 |
| T068 | Colombo | Batticaloa | compare | 339 | 451.7 | +112.7 |
| T032 | Colombo | Mannar | holdout | 330 | 449 | +119 |
| T066 | Colombo | Ella | compare | 218 | 340.6 | +122.6 |
| T076 | Kandy | Ella | compare | 161 | 284.6 | +123.6 |
| T053 | Colombo | Jaffna | fit | 390 | 547.6 | +157.6 |
