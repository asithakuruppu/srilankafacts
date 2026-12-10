# Method: travel time (D-066)

**Everything here is modelled, not measured.** The times are estimates from open road, rail and flight networks. Car speeds are fitted to published trip times; bus, rail and airport allowances are stated assumptions. None of it is a timetable or a measured journey, and the page says so.

Code: `pipeline/slf/travel_time.py`, `travel_speeds.py` and `travel_relief.py` (`slf travel-time build`). Browser: `web/src/lib/travel/`, `web/src/components/travel/`. Page: `/travel`.

## Inputs

| Input | Catalogue | Licence | Used for |
|---|---|---|---|
| OpenStreetMap extract for Sri Lanka (Geofabrik `sri-lanka-latest.osm.pbf`) | `osm-sri-lanka` | ODbL 1.0 | Roads, railways, stations, ferries, built-up land use; place labels |
| Published trip times, `catalog/references/lk-trip-times.csv` (91 rows) | references | single facts, each cited | Fitting and checking car speeds |
| OpenSky Network flight list, November 2019 (record v21.09) | `opensky-flightlist` | CC BY 4.0 (this version; later versions are non-commercial) | Which routes were flown, and their airborne times |
| OpenFlights `routes.dat` (June 2014) | `openflights-routes` | ODbL 1.0 | Routes at airports OpenSky did not cover (CMB is one) |
| OurAirports `airports.csv` | `ourairports` | Public domain | Airport positions and codes |
| Natural Earth: 1:50m countries and land, 1:10m populated places, 1:50m shaded relief | `natural-earth` | Public domain | World land cells, borders, city labels, world terrain |
| Copernicus DEM GLO-30 (12 tiles, already held) | `copernicus-dem-glo30` | ESA licence, non-commercial; published only as a 330 m hillshade | Sri Lanka terrain shading |
| Geography spine (COD-AB) | existing | see catalogue | Sri Lanka land mask; district outlines |

Each input is a snapshot under `raw/` with its URL, retrieval time and sha256; the page lists them. The Malaria Atlas Project 2019 friction surface (`map-friction-2019`, CC BY 4.0) is being snapshotted for the ground leg abroad but is **not used yet**.

## Sri Lanka

1. **Network.** OSM roads by `highway` class, `railway=rail` (no yards or sidings), `route=ferry`; ways are split at every junction.
2. **Car speeds** (`travel_speeds.py`):
   - speed = min(limit, tagged `maxspeed`) × factor[road group] ÷ sinuosity^winding ÷ (1 + congestion × urban), and the congestion term does not apply on expressways.
   - Limits (km/h, outside / inside built-up areas): expressway 100/100, A and B roads 70/50 (the lead's figures, 🟡 not checked against the gazette), minor roads lower (assumptions).
   - "Inside a town" = within about 100 m of OSM `landuse=residential|commercial|retail|industrial`.
   - "Urban" = street length within about 1.5 km ÷ 20 km per km² (about central Colombo), capped at 1. It stands in for traffic.
   - Sinuosity = path length ÷ straight distance of each road piece, capped at 3; it slows winding hill roads.
3. **Calibration.**
   - Six parameters (four group factors, winding, congestion) are fitted by least squares on log time with a soft-L1 loss (errors beyond about 20% count less, because some guide figures pad for stops) and a weak pull towards the starting values. Routes are re-found four times as the speeds change.
   - Trips are split into **fit** and **holdout** halves; the holdout error is what the page publishes. Two interchange-to-interchange expressway times (newspaper figures) carry weight 4, because they pin the expressway speed alone.
   - Times from a routing-engine page (OSRM output) are kept as **compare** only: a check against another model, not against reality.
   - Results of the current build: see "Calibration" in the QA report (`data/build/travel-time/qa.md`) and `travel.json` → `calibration`.
4. **Public transport (no timetables, D-052).** Buses on tertiary roads and above at 0.65 × car speed with a 10 min wait per boarding; trains at 45 km/h between OSM stations with a 15 min wait; walking at 4.5 km/h. No frequencies, no hours.
5. **Browser graph.** Main roads, railways and ferries, degree-2 chains contracted; uint16 seconds per mode.
6. **Display grid and coverage.**
   - 0.01° cells; a cell is land if its centre or any of four inner points (±0.3 cell) is inside the country, so coastal and lagoon-edge cells are kept.
   - Each cell snaps to the nearest point **on a road line** (sample points every 100 m along every usable segment, not just junctions), in the largest connected piece of the network for that mode, up to 25 km away. The access walk may not cross the sea.
   - Cells more than 5 km from any mapped road are hatched on the map, and the "Farthest" label ignores them.
   - Counts of land cells, unreached cells and hatched cells are in the QA report.
7. **In the browser.** Clicking runs Dijkstra (car) or the layered walk/bus/train search; the clicked place is never sent anywhere.

## World

- **Flights.** Routes observed in November 2019 by the OpenSky Network (scheduled flights with a flight number, at least 4 in the month), plus OpenFlights 2014 routes where OpenSky did not cover one of the two airports. OpenSky has no data at CMB, so every first leg from Colombo comes from OpenFlights.
- **Flight time.** Observed median airborne time + 20 min taxi where the pair was seen; otherwise a rule fitted to observed flights (distance ÷ about 860 km/h + about 40 min; values in QA). Each connection adds 2 h.
- **Allowances.** 2 h at CMB before take-off; 1 h after landing. Road at 60 km/h over 1.3 × straight-line distance from the arrival airport (up to 1,500 km).
- **What the page shows.**
  - City labels (✈): **airport to airport**, take-off at CMB to landing at the airport that serves the city, connections included.
  - Colours: from take-off at CMB by default (flights, then road), or **door to door** from central Colombo (road to CMB, the 2 h, the flights, the 1 h, the road), by a switch.
  - Clicking a place shows the breakdown of both.
- **Cells.** 0.25° land cells (Natural Earth 1:50m land).

## Views

- **Map**, **Travel-time cartogram** and **Centred (km)** on both tabs.
- *Travel-time cartogram:* each point keeps its bearing from the origin; its distance from the centre is its travel time × the median ground speed, so every ring is an isochrone. Positions use lightly smoothed times; colours do not.
- *Centred (km):* the same drawing with the radius set to true great-circle distance (azimuthal equidistant), coloured by time.
- **Terrain** (switch): shaded relief, loaded only when switched on. Sri Lanka: Copernicus DEM averaged to 0.003°, hillshade (sun 315°, 45° high, vertical exaggeration ×4). World: Natural Earth shaded relief averaged to 0.125°. In the cartograms the relief is moved with the same mapping as the times. It is decoration only; no time depends on it.
- **Street basemap without labels (D-067):** with Labels on, the Sri Lanka map's "OpenStreetMap" option draws Protomaps vector tiles (OSM, ODbL; files `lk-z0-12.pmtiles` and `lk-z13.pmtiles` from the 2026-12-10 planet build) with every label layer removed, so only our place names and times show. With Labels off it shows the standard OSM raster tiles and their own names. The world map has no street basemap.
- **Labels** (switch): more places appear as you zoom in (Sri Lanka: OSM cities, towns, suburbs and villages, up to 1,500; world: Natural Earth 1:10m populated places, up to 4,000). Labels that would overlap are hidden, in priority order.

## Known gaps and biases

- Car times reflect typical traffic as the guide figures describe it, not the time of day. Trips from Colombo south along Galle Road (Kalutara) and to the north (Jaffna, Mannar, Vavuniya) come out slower than the guides say; the per-trip errors are in the QA report.
- The trip times are travel-guide and newspaper figures (🟡 claimed by their sources), not measurements; two of them are pre-opening projections.
- Public transport has no frequencies, timetables or hours.
- Ground legs abroad are straight-line × 1.3 at 60 km/h until the friction surface is used.
- First legs from CMB use the 2014 route list.

**Information floor.** Sri Lanka: 0.01° cells; network as mapped in OpenStreetMap on the snapshot date. World: 0.25° cells; routes as observed in November 2019 (OpenFlights 2014 at uncovered airports).
