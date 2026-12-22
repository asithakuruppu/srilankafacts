# Method: travel time (D-066)

**Everything here is modelled, not measured.** The times are estimates from open road, rail and flight networks with stated speeds and waits. They are not timetables or measured journeys. The page labels them that way.

Code: `pipeline/slf/travel_time.py` (`slf travel-time build`). Browser: `web/src/lib/travel/`, `web/src/components/travel/`. Page: `/travel`.

## Inputs

| Input | Catalogue | Licence | Used for |
|---|---|---|---|
| OpenStreetMap extract for Sri Lanka (Geofabrik `sri-lanka-latest.osm.pbf`) | `osm-sri-lanka` | ODbL 1.0 | Roads, railways, stations, ferries; city and town labels |
| OurAirports `airports.csv` | `ourairports` | Public domain | Airport positions, towns |
| OpenFlights `routes.dat` (last updated June 2014) | `openflights-routes` | ODbL 1.0 | Which airports have non-stop flights between them |
| Natural Earth 1:50m countries and land, 1:110m populated places | `natural-earth` | Public domain | World land cells; country borders and names (click lookup); major city labels |
| Geography spine (COD-AB) | existing | see catalogue | Sri Lanka land mask; district outlines |

Each input is a snapshot under `raw/` with its URL, retrieval time and sha256. The page lists all five with licence, download date and a short hash.

## Sri Lanka

1. **Network.** The OSM ways are kept as follows:
   - Roads by `highway` class. Classes that are not part of the routable network are dropped and counted in the QA report.
   - `railway=rail`, except yards, sidings, spurs and crossovers.
   - `route=ferry`.
   - Ways are split at every junction and their lengths summed (haversine).
2. **Speeds.**
   - Cars: motorway 90, trunk 60, primary 50, secondary 40, tertiary 35, unclassified and residential 25, service, track and living street 15 km/h; links slower. A tagged `maxspeed` can lower these, never raise them. One-way tags are honoured. There is no traffic.
   - Walking: 4.5 km/h on anything walkable (not expressways).
   - Ferries: 12 km/h plus a 30 min wait.
3. **Public transport (no timetables exist, D-052).**
   - Buses run on tertiary and bigger roads, expressways included, at 0.65 × car speed. Boarding costs a 10 min wait.
   - Trains run at 45 km/h on average, stops included. Boarding is allowed only at OSM `railway=station|halt` nodes (snapped to the line within 300 m) and costs 15 min. Each station has a walking link to the nearest main road, up to 1 km.
   - Getting off is free. The search is layered: on foot, on a bus, on a train.
   - There are no frequencies and no operating hours. These times are a rough lower bound for a well-connected trip, not a journey planner.
4. **Browser graph.**
   - Main roads, railways and ferries, with chains of degree-2 nodes contracted. A node is kept at least every 1 km, and wherever the usable modes change.
   - 26,916 nodes, 65,861 directed edges, uint16 seconds per mode.
5. **Display grid.**
   - 0.01° cells (about 1.1 km) whose centres fall on land in the spine's country polygon.
   - Each cell stores its nearest graph node and the time to reach it. That time is a straight-line walk to the nearest road at 4.5 km/h, plus the fastest way along the *full* OSM network to the main graph: by car for car mode, on foot for public transport.
   - Cells more than 5 km from any road are "not reached" (1,119 of 54,116).
6. **In the browser.**
   - Clicking a cell runs Dijkstra from its node (car), or the layered search (public transport).
   - Time to a cell = the access leg from the clicked cell + the network time + that cell's access leg. Access legs are treated as the same in both directions (an assumption).
   - The clicked position is never sent anywhere.

**Display.**
- Steps of 15 min, 30 min or 1 h, or a gradient, each in one of two palettes. "Blue" is single-hue. "Multi-hue" uses viridis stops, with lightness falling steadily from near to far.
- In the step views, isolines are drawn on whole hours from a lightly smoothed copy, 2 cells across. The gradient view has no lines. The cells themselves are never smoothed.
- City and town labels come from OSM `place=city|town` nodes: cities first, then by tagged population, 45 at most. Labels are hidden where they would overlap. Each label shows the time to its cell.
- The farthest reached cell is always labelled, in the accent colour, with its time and the nearest labelled town. It is often a cell deep in a national park, far from any road, so the access leg dominates.

## World

- **Start.** Colombo (Fort) to CMB by the Sri Lanka car graph (about 44 min), plus 2 h before departure.
- **Flights.** Each flight takes great-circle distance / 800 km/h + 30 min. Each connection adds 2 h. The fastest chain is found by Dijkstra over OpenFlights 2014 non-stop routes whose IATA codes match OurAirports (97 route airports did not match and are listed in QA).
- **Arrival.** 1 h after landing, then road from the arrival airport at 60 km/h over 1.3 × the straight-line distance, up to 1,500 km. The fastest airport wins.
- **Cells.** 0.25° land cells (Natural Earth 1:50m land, 60° S to 85° N), shipped as a binary raster (`world.bin`). Inside Sri Lanka, the road model is used instead: the median of the 0.01° cells.
- **On the page.** Hovering or clicking shows the country (point in polygon on Natural Earth 1:50m), the time, the airport chain and the road distance. Labels are Natural Earth 1:110m populated places (243 major cities, the biggest first), each with its time. The map zooms to level 7.

## Distance cartogram

- Each point keeps its compass bearing from the origin. Its distance from the centre becomes its travel time × the median ground speed, so a typical place stays roughly where the map puts it. This is an azimuthal equidistant layout with radius = time.
- Cells are drawn as quads from their displaced corners. Corner times are the mean of the four cells around each corner, and positions use times smoothed over 4 cells for Sri Lanka and 2 for the world, so access-leg noise does not turn into spikes. Colours use the unsmoothed times.
- Borders are displaced vertex by vertex. Segments that jump (around the antipode) are not drawn.
- Rings mark every hour (Sri Lanka) or every 6 h (world).
- **Centred on Sri Lanka** (world only): the same drawing with the radius set to the true great-circle distance from Colombo instead of the time. This is an azimuthal equidistant projection, coloured by modelled time, with rings every 2,000 km or more.
- Both canvas views zoom (wheel, pinch, buttons) and pan (drag). The cells are redrawn sharply at each zoom, and more labels appear as space allows.

## Known gaps and biases

- There is no traffic, no congestion and no road condition. Real car times are longer, especially near Colombo.
- Public transport has no frequencies, no timetables and no operating hours. The real waits and the real network differ, because buses also run on many minor roads that are not modelled.
- The flight network is from 2014. Routes have changed since, and the times ignore schedules and layover lengths.
- Ground legs abroad are straight-line × 1.3 at 60 km/h, ignoring borders, seas and terrain.
- The town coordinates in the QA table are approximate (they are only used for the plausibility table and the place picker).

**Information floor.**
- Sri Lanka: 0.01° cells, with the network as mapped in OpenStreetMap on 2026-11-17.
- World: 0.25° cells, with the 2014 route network.
