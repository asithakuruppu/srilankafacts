"""Travel-time model (D-066): rules, graph building, shortest paths, packing, world chain."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from slf import travel_time as tt


def test_way_rule_speeds_oneway_and_access() -> None:
    primary = tt.way_rule({"highway": "primary"})
    assert primary is not None and primary.car_kmh == 50 and primary.major and primary.walk
    capped = tt.way_rule({"highway": "primary", "maxspeed": "40"})
    assert capped is not None and capped.car_kmh == 40
    raised = tt.way_rule({"highway": "tertiary", "maxspeed": "100"})
    assert raised is not None and raised.car_kmh == 35  # maxspeed never raises the class speed
    one = tt.way_rule({"highway": "secondary", "oneway": "yes"})
    assert one is not None and one.oneway == 1
    motorway = tt.way_rule({"highway": "motorway"})
    assert motorway is not None and motorway.oneway == 1 and not motorway.walk
    private = tt.way_rule({"highway": "service", "access": "private"})
    assert private is None
    footway = tt.way_rule({"highway": "footway"})
    assert footway is not None and footway.car_kmh is None and footway.walk
    assert tt.way_rule({"highway": "construction"}) is None
    rail = tt.way_rule({"railway": "rail"})
    assert rail is not None and rail.kind == "rail"
    assert tt.way_rule({"railway": "rail", "service": "yard"}) is None


def test_segment_times_modes() -> None:
    rule = tt.WayRule(car_kmh=36.0, walk=True, major=True, oneway=1, kind="road")
    car_f, car_b, bus_f, bus_b, walk, rail = tt.segment_times(rule, 1000.0)
    assert car_f == pytest.approx(100.0)
    assert math.isinf(car_b) and math.isinf(bus_b) and math.isinf(rail)
    assert bus_f == pytest.approx(100.0 / tt.BUS_FACTOR)
    assert walk == pytest.approx(1000.0 / (tt.WALK_KMH / 3.6))


OSM_XML = """<?xml version='1.0' encoding='UTF-8'?>
<osm version="0.6">
  <node id="1" lat="7.000" lon="80.000" version="1"/>
  <node id="2" lat="7.000" lon="80.005" version="1"/>
  <node id="3" lat="7.000" lon="80.010" version="1"/>
  <node id="4" lat="7.000" lon="80.015" version="1"/>
  <node id="5" lat="7.005" lon="80.010" version="1"/>
  <node id="6" lat="7.000" lon="80.020" version="1">
    <tag k="railway" v="station"/><tag k="name" v="Test"/>
  </node>
  <way id="10" version="1">
    <nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="4"/>
    <tag k="highway" v="primary"/>
  </way>
  <way id="11" version="1">
    <nd ref="3"/><nd ref="5"/>
    <tag k="highway" v="residential"/>
  </way>
  <way id="12" version="1">
    <nd ref="4"/><nd ref="6"/>
    <tag k="railway" v="rail"/>
  </way>
</osm>
"""


def test_read_osm_and_build_graph(tmp_path: Path) -> None:
    path = tmp_path / "tiny.osm"
    path.write_text(OSM_XML)
    net = tt.read_osm(path)
    # Primary split at node 3 (shared with the residential way): 1-3, 3-4; plus 3-5 and rail 4-6
    assert net.stats["full_segments"] == 4
    assert len(net.stations) == 1
    g, stats = tt.build_graph(net)
    # Residential way is not in the browser graph; node 3 becomes degree 2 there, but the chain
    # is shorter than CHAIN_BREAK_M so 1..4 collapses into one road edge; the rail edge stays.
    assert stats["stations_snapped"] == 1
    total = sum(int(g.offsets[i + 1] - g.offsets[i]) for i in range(len(g.lon)))
    assert total == len(g.targets)
    # Car time over the whole primary road equals length / speed (both directions allowed)
    start = int(np.argmin(np.abs(g.lon - 80.0)))
    dist = tt.dijkstra_car(g, start)
    expected = float(tt.haversine_m(80.0, 7.0, 80.015, 7.0)) / (50 / 3.6)
    end = int(np.argmin(np.abs(g.lon - 80.015)))
    assert dist[end] == pytest.approx(expected, abs=1.0)


def _toy_graph() -> tt.Graph:
    """0 -bus/walk- 1 -rail- 2 ; 1 is a station, 2 is a station."""
    edges = [  # (u, v, car, bus, walk, rail)
        (0, 1, 100, 200, 1000, tt.NO),
        (1, 0, 100, 200, 1000, tt.NO),
        (1, 2, tt.NO, tt.NO, tt.NO, 300),
        (2, 1, tt.NO, tt.NO, tt.NO, 300),
    ]
    offsets = np.array([0, 1, 3, 4], dtype=np.uint32)
    col = lambda k: np.array([e[k] for e in edges], dtype=np.uint16)  # noqa: E731
    return tt.Graph(
        lon=np.zeros(3),
        lat=np.zeros(3),
        full_index=np.arange(3),
        station=np.array([0, 1, 1], dtype=np.uint8),
        offsets=offsets,
        targets=np.array([e[1] for e in edges], dtype=np.uint32),
        car=col(2),
        bus=col(3),
        walk=col(4),
        rail=col(5),
    )


def test_transit_waits_and_rail() -> None:
    g = _toy_graph()
    d = tt.dijkstra_transit(g, 0)
    # Walk (1000 s) beats bus wait + ride (600 + 200 = 800)? No: the bus is faster.
    assert d[1] == pytest.approx(tt.BUS_WAIT_S + 200)
    # Then get off, board the train at the station, ride 300 s
    assert d[2] == pytest.approx(tt.BUS_WAIT_S + 200 + tt.RAIL_WAIT_S + 300)
    car = tt.dijkstra_car(g, 0)
    assert car[1] == 100 and math.isinf(car[2])


def test_pack_round_trip() -> None:
    arrays = [
        ("a", np.array([1, 2, 3], dtype=np.uint32)),
        ("b", np.array([7, 8], dtype=np.uint16)),
        ("c", np.array([1], dtype=np.uint8)),
        ("d", np.array([-5, 5], dtype=np.int32)),
    ]
    data, layout = tt._pack(arrays)
    assert all(x["offset"] % 4 == 0 for x in layout)
    back = tt.unpack(data, layout)
    for name, arr in arrays:
        assert back[name].tolist() == arr.tolist()


def test_airport_chain_with_connection() -> None:
    ap = {
        "CMB": tt.Airport("CMB", "Colombo", 79.88, 7.18, "LK"),
        "DXB": tt.Airport("DXB", "Dubai", 55.36, 25.25, "AE"),
        "LHR": tt.Airport("LHR", "London", -0.46, 51.47, "GB"),
        "XXX": tt.Airport("XXX", "Nowhere", 0.0, 0.0, "ZZ"),
    }
    pairs = {("CMB", "DXB"), ("DXB", "LHR")}
    best = tt.airport_arrivals(ap, pairs, "CMB", 100.0)
    f1 = tt.flight_minutes(ap["CMB"], ap["DXB"])
    f2 = tt.flight_minutes(ap["DXB"], ap["LHR"])
    assert best["DXB"] == (pytest.approx(100.0 + f1), 1, "CMB")
    assert best["LHR"][0] == pytest.approx(100.0 + f1 + tt.CONNECTION_MIN + f2)
    assert best["LHR"][1:] == (2, "DXB")
    assert "XXX" not in best


def test_read_routes_skips_stops_and_bad_codes() -> None:
    data = (
        b"2B,410,AER,2965,KZN,2990,,0,CR2\n"
        b"2B,410,ASF,2966,KZN,2990,,1,CR2\n"
        b"2B,410,\\N,2966,KZN,2990,,0,CR2\n"
    )
    assert tt.read_routes(data) == {("AER", "KZN")}


def test_select_places_cities_first_and_inside() -> None:
    from shapely.geometry import box

    country = box(79, 5, 82, 10)
    places = [
        {"name": "Town A", "lon": 80, "lat": 7, "kind": "town", "population": 50000},
        {"name": "City B", "lon": 80, "lat": 8, "kind": "city", "population": 1000},
        {"name": "Town C", "lon": 80, "lat": 6, "kind": "town", "population": None},
        {"name": "Outside", "lon": 90, "lat": 7, "kind": "city", "population": 10**6},
        {"name": "City B", "lon": 80.1, "lat": 8, "kind": "city", "population": 5},
    ]
    out = tt.select_places(places, country)
    assert [p["name"] for p in out] == ["City B", "Town A", "Town C"]
    assert set(out[0]) == {"name", "lon", "lat", "kind"}


def test_merge_routes_keeps_gaps_and_drops_unseen() -> None:
    obs = tt.ObservedFlights(
        pairs={("SIN", "DXB")},
        minutes={("SIN", "DXB"): 420.0},
        covered={"SIN", "DXB", "LHR"},
        rule=(860.0, 40.0),
        stats={},
    )
    merged, stats = tt.merge_routes(obs, {("CMB", "SIN"), ("SIN", "LHR"), ("SIN", "DXB")})
    # CMB is not covered by OpenSky, so its 2014 route stays; SIN-LHR was coverable and unseen
    assert merged == {("SIN", "DXB"), ("CMB", "SIN")}
    assert stats["routes_openflights_dropped_not_seen"] == 1


def test_land_cells_keeps_coastal_cells() -> None:
    from shapely.geometry import box

    country = box(0.0, 0.0, 1.0, 1.0)
    # centre just outside the coast, but an inner point is on land
    cx = np.array([0.5, 1.002, 1.2])
    cy = np.array([0.5, 0.5, 0.5])
    assert tt.land_cells(country, cx, cy, 0.01).tolist() == [True, True, False]


def test_hillshade_flat_and_slope() -> None:
    from slf.travel_relief import FLAT, hillshade

    flat = hillshade(np.zeros((5, 5)), (30.0, 30.0))
    assert np.allclose(flat, np.sin(np.radians(45)))
    assert round(1 + flat[2, 2] * 254) == FLAT
    # ground rising to the east faces away from a north-west sun: darker than flat
    east = hillshade(np.tile(np.arange(5.0) * 30, (5, 1)), (30.0, 30.0))
    assert east[2, 2] < flat[2, 2]


def test_speed_limits_inside_and_outside_towns() -> None:
    from slf import travel_speeds as ts

    assert ts.group_of("motorway") == "expressway"
    assert ts.group_of("trunk") == "A road"
    assert ts.LIMIT_KMH["primary"] == (70, 50)
    assert ts.LIMIT_KMH["motorway"] == (100, 100)


def test_trip_weights_default_to_one(tmp_path: Path) -> None:
    from slf import travel_speeds as ts

    p = tmp_path / "t.csv"
    p.write_text(
        "trip_id,origin_lon,origin_lat,dest_lon,dest_lat,minutes,use,weight\n"
        "a,79.8,6.9,80.0,7.0,30,fit,\nb,79.8,6.9,80.0,7.0,20,fit,4\n"
    )
    rows = ts.read_trips(p)
    assert [r["weight"] for r in rows] == [1.0, 4.0]


def test_published_trip_table_is_well_formed() -> None:
    from slf import travel_speeds as ts

    rows = ts.read_trips(tt.TRIPS_CSV)
    assert len({r["trip_id"] for r in rows}) == len(rows)
    for r in rows:
        assert r["use"] in {"fit", "holdout", "compare"}
        assert r["source_url"].startswith("http")
        assert 79.4 < r["origin_lon"] < 82.1 and 5.8 < r["dest_lat"] < 9.95
    assert sum(r["use"] == "holdout" for r in rows) >= 20
