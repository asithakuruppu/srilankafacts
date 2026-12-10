"use client";

import "maplibre-gl/dist/maplibre-gl.css";

import type { GeoJSONSource, ImageSource, Map as MapLibreMap } from "maplibre-gl";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { MAP_TOKENS } from "@/components/atlas/atlas-map";
import BasemapSwitch from "@/components/atlas/basemap-switch";
import { basemapStyle, readBasemap, saveBasemap, setBasemap, type Basemap } from "@/lib/atlas/basemap";
import { useTheme } from "@/lib/atlas/use-theme";
import { formatMinutes, makeScale, rampCss, rampRgb, scaleT, type Palette } from "@/lib/travel/colors";
import { isolines } from "@/lib/travel/contours";
import { unpack } from "@/lib/travel/decode";
import { cellRaster, paint, paintRelief, paintStripes, smooth } from "@/lib/travel/raster";
import { loadRelief } from "@/lib/travel/relief";
import { addStreets, registerPmtiles, showStreets } from "@/lib/travel/streets";
import { busNodes, findCell, timesFromCell, type CellLinks, type Graph } from "@/lib/travel/route";
import type { Mode, Relief, TravelMeta } from "@/lib/travel/types";

import CartogramCanvas, { type Outline } from "./cartogram-canvas";
import TravelLegend from "./legend";
import { LabelLayer, type MapLabel } from "./map-labels";
import Segmented from "./segmented";

const BASE = "/release/travel";
const EMPTY = { type: "FeatureCollection" as const, features: [] };
type Style = "15" | "30" | "60" | "gradient";
type View = "map" | "cartogram" | "centred";

/** `farGrid`: 1 for grid cells more than 5 km from any mapped road (hatched), by grid index. */
type Loaded = { graph: Graph; links: CellLinks; hasBus: Uint8Array; outline: Outline; farGrid: Uint8Array | null };

async function load(meta: TravelMeta): Promise<Loaded> {
  const [graphBuf, gridBuf, outline] = await Promise.all([
    fetch(`${BASE}/lk_graph.bin`).then((r) => {
      if (!r.ok) throw new Error(`lk_graph.bin: ${r.status}`);
      return r.arrayBuffer();
    }),
    fetch(`${BASE}/lk_grid.bin`).then((r) => {
      if (!r.ok) throw new Error(`lk_grid.bin: ${r.status}`);
      return r.arrayBuffer();
    }),
    fetch(`${BASE}/lk_outline.json`).then((r) => r.json() as Promise<Outline>),
  ]);
  const g = unpack(graphBuf, meta.graph.layout);
  const c = unpack(gridBuf, meta.grid.layout);
  const graph: Graph = {
    n: meta.graph.nodes,
    offsets: g.offsets as Uint32Array,
    targets: g.targets as Uint32Array | Uint16Array,
    car: g.car as Uint16Array,
    bus: g.bus as Uint16Array,
    walk: g.walk as Uint16Array,
    rail: g.rail as Uint16Array,
    station: g.station as Uint8Array,
  };
  const links: CellLinks = {
    cell: c.cell as Uint32Array,
    carNode: c.car_node as Uint32Array | Uint16Array,
    carS: c.car_s as Uint16Array,
    walkNode: c.walk_node as Uint32Array | Uint16Array,
    walkS: c.walk_s as Uint16Array,
    unreachable: meta.unreachable_node,
  };
  let farGrid: Uint8Array | null = null;
  if (c.far) {
    farGrid = new Uint8Array(meta.grid.ncols * meta.grid.nrows);
    for (let i = 0; i < links.cell.length; i++) if (c.far[i]) farGrid[links.cell[i]] = 1;
  }
  return { graph, links, hasBus: busNodes(graph), outline, farGrid };
}

/** The land cell at (lon, lat), else the nearest land cell within `reach` cells, else -1. */
function cellAt(meta: TravelMeta, links: CellLinks, lon: number, lat: number, reach = 3): number {
  const { lon0, lat0, step, ncols, nrows } = meta.grid;
  const c = Math.floor((lon - lon0) / step);
  const r = Math.floor((lat - lat0) / step);
  let best = -1;
  let bestD = Infinity;
  for (let dr = -reach; dr <= reach; dr++) {
    for (let dc = -reach; dc <= reach; dc++) {
      const rr = r + dr;
      const cc = c + dc;
      if (cc < 0 || rr < 0 || cc >= ncols || rr >= nrows) continue;
      const d = dr * dr + dc * dc;
      if (d >= bestD) continue;
      const i = findCell(links.cell, rr * ncols + cc);
      if (i >= 0) {
        best = i;
        bestD = d;
      }
    }
  }
  return best;
}

function cellCentre(meta: TravelMeta, links: CellLinks, i: number): { lon: number; lat: number } {
  const { lon0, lat0, step, ncols } = meta.grid;
  const n = links.cell[i];
  return { lon: lon0 + ((n % ncols) + 0.5) * step, lat: lat0 + (Math.floor(n / ncols) + 0.5) * step };
}

const fmtCoord = (p: { lon: number; lat: number }) => `${p.lat.toFixed(3)}° N, ${p.lon.toFixed(3)}° E`;

/**
 * Sri Lanka: pick a place (click the map or choose a town) and every 1 km cell is coloured by the
 * modelled travel time from it, by car or by public transport. Routing runs in this browser on a
 * graph built from OpenStreetMap; the chosen place is never sent anywhere.
 */
export default function LkTravel({
  meta,
  palette,
  paletteControl,
}: {
  meta: TravelMeta;
  palette: Palette;
  paletteControl: React.ReactNode;
}) {
  const theme = useTheme();
  const tokens = MAP_TOKENS[theme];
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const labelRef = useRef<LabelLayer | null>(null);
  const [mapReady, setMapReady] = useState(false);
  const [data, setData] = useState<Loaded | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [origin, setOrigin] = useState<number | null>(null);
  const [mode, setMode] = useState<Mode>("car");
  const [style, setStyle] = useState<Style>("30");
  const [view, setView] = useState<View>("map");
  const [basemap, setBasemapState] = useState<Basemap>("plain");
  const [hover, setHover] = useState<{ lon: number; lat: number; minutes: number } | null>(null);
  const [terrain, setTerrain] = useState(false);
  const [showLabels, setShowLabels] = useState(true);
  const [showBorders, setShowBorders] = useState(true);
  const streetIds = useRef<string[]>([]);
  // "OpenStreetMap" basemap: with our labels on, the street map without labels (D-067); with them
  // off, the OSM raster tiles and their own names. The raster's labels cannot be hidden.
  useEffect(() => {
    const map = mapRef.current;
    if (!mapReady || !map) return;
    const streets = basemap === "osm" && showLabels && streetIds.current.length > 0;
    showStreets(map, streetIds.current, streets);
    if (map.getLayer("osm")) map.setLayoutProperty("osm", "visibility", basemap === "osm" && !streets ? "visible" : "none");
  }, [mapReady, basemap, showLabels]);
  useEffect(() => {
    const map = mapRef.current;
    if (mapReady && map?.getLayer("outline")) map.setLayoutProperty("outline", "visibility", showBorders ? "visible" : "none");
  }, [mapReady, showBorders]);
  const [relief, setRelief] = useState<Relief | null>(null);

  // Relief is loaded only when the terrain view is first switched on
  useEffect(() => {
    const grid = meta.relief?.lk;
    if (!terrain || relief || !grid) return;
    loadRelief(`${BASE}/lk_relief.png`, grid)
      .then(setRelief)
      .catch(() => setTerrain(false));
  }, [terrain, relief, meta]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- storage is only readable after hydration
    setBasemapState(readBasemap("plain"));
    load(meta)
      .then((loaded) => {
        setData(loaded);
        const colombo = meta.checks[0];
        const i = colombo ? cellAt(meta, loaded.links, colombo.lon, colombo.lat) : -1;
        setOrigin(i >= 0 ? i : 0);
      })
      .catch((e: unknown) => setError(`The travel-time files could not be loaded (${String(e)}).`));
  }, [meta]);

  const waits = useMemo(
    () => ({
      bus: Number(meta.assumptions.bus_wait_min ?? 10) * 60,
      rail: Number(meta.assumptions.rail_wait_min ?? 15) * 60,
    }),
    [meta],
  );

  const seconds = useMemo(
    () => (data && origin !== null ? timesFromCell(data.graph, data.links, origin, mode, waits, data.hasBus) : null),
    [data, origin, mode, waits],
  );

  const raster = useMemo(() => (seconds && data ? cellRaster(meta.grid, data.links.cell, seconds) : null), [seconds, data, meta]);
  const scale = useMemo(() => (raster ? makeScale(raster.values, style === "gradient" ? null : Number(style)) : null), [raster, style]);
  const originPoint = useMemo(() => (data && origin !== null ? cellCentre(meta, data.links, origin) : null), [data, origin, meta]);

  const colorCss = useCallback(
    (m: number) => (scale ? rampCss(scaleT(m, scale), theme, palette) : tokens.nodata),
    [scale, theme, tokens, palette],
  );

  // Labels: OSM cities and towns, each with its time from the chosen place
  const labels = useMemo<MapLabel[]>(() => {
    if (!data || !seconds) return [];
    // The farthest place reached, labelled first so it always shows
    let far = -1;
    for (let i = 0; i < seconds.length; i++) {
      if (data.farGrid?.[data.links.cell[i]]) continue; // off-road guesses are not "farthest"
      if (Number.isFinite(seconds[i]) && (far < 0 || seconds[i] > seconds[far])) far = i;
    }
    const farthest: MapLabel[] = [];
    if (far >= 0) {
      const p = cellCentre(meta, data.links, far);
      const places = meta.places ?? [];
      let near = "";
      let best = Infinity;
      for (const q of places) {
        const d = (q.lon - p.lon) ** 2 + (q.lat - p.lat) ** 2;
        if (d < best) {
          best = d;
          near = q.name;
        }
      }
      farthest.push({
        lon: p.lon,
        lat: p.lat,
        name: near ? `Farthest (near ${near})` : "Farthest",
        detail: formatMinutes(seconds[far] / 60),
        strong: true,
        highlight: true,
      });
    }
    return farthest.concat((meta.places ?? []).map((p) => {
      const i = cellAt(meta, data.links, p.lon, p.lat);
      return {
        lon: p.lon,
        lat: p.lat,
        name: p.name,
        detail: i >= 0 ? formatMinutes(seconds[i] / 60) : "",
        strong: p.kind === "city",
      };
    }));
  }, [data, seconds, meta]);

  // Map setup
  useEffect(() => {
    if (view !== "map") return;
    let cancelled = false;
    (async () => {
      const probe = document.createElement("canvas");
      if (!probe.getContext("webgl2") && !probe.getContext("webgl")) {
        setError("This browser cannot draw WebGL maps. The cartogram view and the table still work.");
        return;
      }
      const { Map: MapLibrary, Marker, setWorkerUrl, addProtocol } = await import("maplibre-gl");
      setWorkerUrl("/release/maplibre-gl-worker.mjs");
      // Street basemap without labels (D-067), used when our own labels are on
      const hasStreets = await fetch("/release/basemap/lk-z0-12.pmtiles", { method: "HEAD" })
        .then((r) => r.ok)
        .catch(() => false);
      if (hasStreets) await registerPmtiles(addProtocol as never);
      if (cancelled || !container.current) return;
      const t = MAP_TOKENS[theme];
      const map = new MapLibrary({
        container: container.current,
        style: basemapStyle(t.sea, readBasemap("plain")),
        bounds: [79.4, 5.8, 82.1, 9.95],
        attributionControl: {
          compact: true,
          customAttribution:
            'Travel times modelled from <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a> (ODbL)',
        },
        dragRotate: false,
      });
      mapRef.current = map;
      map.on("load", () => {
        const blank = document.createElement("canvas");
        blank.width = 1;
        blank.height = 1;
        map.addSource("tt", {
          type: "image",
          url: blank.toDataURL(),
          coordinates: [
            [79.4, 9.95],
            [82.1, 9.95],
            [82.1, 5.8],
            [79.4, 5.8],
          ],
        });
        map.addLayer({ id: "tt", type: "raster", source: "tt", paint: { "raster-resampling": "nearest", "raster-fade-duration": 0 } });
        streetIds.current = hasStreets ? addStreets(map, "/release/basemap", theme, "tt") : [];
        map.addSource("far", {
          type: "image",
          url: blank.toDataURL(),
          coordinates: [
            [79.4, 9.95],
            [82.1, 9.95],
            [82.1, 5.8],
            [79.4, 5.8],
          ],
        });
        map.addLayer({ id: "far", type: "raster", source: "far", paint: { "raster-resampling": "nearest", "raster-fade-duration": 0 } });
        map.addSource("outline", { type: "geojson", data: EMPTY });
        map.addLayer({
          id: "outline",
          type: "line",
          source: "outline",
          paint: { "line-color": theme === "dark" ? "#eef0f6" : "#0a0e1a", "line-width": 1, "line-opacity": 0.7, "line-dasharray": [3, 2] },
        });
        map.addSource("iso", { type: "geojson", data: EMPTY });
        map.addLayer({
          id: "iso",
          type: "line",
          source: "iso",
          paint: {
            "line-color": theme === "dark" ? "#eef0f6" : "#0a0e1a",
            "line-width": 1.2,
            "line-opacity": 0.75,
          },
        });
        map.addSource("origin", { type: "geojson", data: EMPTY });
        map.addLayer({
          id: "origin",
          type: "circle",
          source: "origin",
          paint: { "circle-radius": 6, "circle-color": t.select, "circle-stroke-color": t.selectCasing, "circle-stroke-width": 2 },
        });
        labelRef.current = new LabelLayer(map, Marker);
        setMapReady(true);
      });
    })();
    return () => {
      cancelled = true;
      labelRef.current?.destroy();
      labelRef.current = null;
      mapRef.current?.remove();
      mapRef.current = null;
      setMapReady(false);
    };
  }, [view, theme]);

  // Click and hover
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !data) return;
    const onClick = (e: { lngLat: { lng: number; lat: number } }) => {
      const i = cellAt(meta, data.links, e.lngLat.lng, e.lngLat.lat);
      if (i >= 0) setOrigin(i);
    };
    const onMove = (e: { lngLat: { lng: number; lat: number } }) => {
      const i = cellAt(meta, data.links, e.lngLat.lng, e.lngLat.lat, 0);
      setHover(i >= 0 && seconds ? { lon: e.lngLat.lng, lat: e.lngLat.lat, minutes: seconds[i] / 60 } : null);
    };
    map.on("click", onClick);
    map.on("mousemove", onMove);
    map.getCanvas().style.cursor = "crosshair";
    return () => {
      map.off("click", onClick);
      map.off("mousemove", onMove);
    };
  }, [mapReady, data, meta, seconds]);

  // Paint
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !raster || !scale || !data) return;
    const nodata = rampRgbFromHex(tokens.nodata);
    const alpha = basemap === "osm" ? 150 : 255;
    const { canvas, coordinates } =
      terrain && relief
        ? paintRelief(raster, relief, (v) => rampRgb(scaleT(v, scale), theme, palette), nodata, alpha)
        : paint(raster, (v) => {
            if (!Number.isFinite(v)) return [nodata[0], nodata[1], nodata[2], alpha];
            const [r, g, b] = rampRgb(scaleT(v, scale), theme, palette);
            return [r, g, b, alpha];
          });
    (map.getSource("tt") as ImageSource).updateImage({ url: canvas.toDataURL(), coordinates });
    const farGrid = data.farGrid;
    if (farGrid) {
      const ink = theme === "dark" ? [238, 240, 246, 200] : [10, 14, 26, 170];
      const stripes = paintStripes(raster, (cell) => farGrid[cell] === 1, ink as [number, number, number, number]);
      (map.getSource("far") as ImageSource).updateImage({ url: stripes.canvas.toDataURL(), coordinates: stripes.coordinates });
    }
    // Steps only: lines on whole hours, from a lightly smoothed copy, so they read as isochrones.
    // The gradient view has no lines.
    const hours = scale.banded ? scale.edges.filter((e) => e % 60 === 0).slice(0, 24) : [];
    (map.getSource("iso") as GeoJSONSource).setData(isolines(smooth(raster, 2), hours) as never);
    (map.getSource("outline") as GeoJSONSource).setData(data.outline as never);
    if (originPoint) {
      (map.getSource("origin") as GeoJSONSource).setData({
        type: "Feature",
        properties: {},
        geometry: { type: "Point", coordinates: [originPoint.lon, originPoint.lat] },
      });
    }
  }, [mapReady, raster, scale, theme, tokens, basemap, data, originPoint, palette, terrain, relief]);

  useEffect(() => {
    if (mapReady) labelRef.current?.set(showLabels ? labels : []);
  }, [mapReady, labels, showLabels]);

  const changeBasemap = (next: Basemap) => {
    setBasemapState(next);
    saveBasemap(next);
    if (mapRef.current) setBasemap(mapRef.current, next);
  };

  const modeLabel = mode === "car" ? "by car" : "by public transport (modelled)";

  return (
    <div className="travel-panel">
      <div className="travel-controls">
        <Segmented
          label="Travel by"
          value={mode}
          options={[
            ["car", "Car"],
            ["transit", "Public transport"],
          ]}
          onChange={setMode}
        />
        <Segmented
          label="Colour"
          value={style}
          options={[
            ["15", "15 min steps"],
            ["30", "30 min steps"],
            ["60", "1 h steps"],
            ["gradient", "Gradient"],
          ]}
          onChange={setStyle}
        />
        {paletteControl}
        <Segmented
          label="View"
          value={view}
          options={[
            ["map", "Map"],
            ["cartogram", "Travel-time cartogram"],
            ["centred", "Centred (km)"],
          ]}
          onChange={setView}
        />
        <div className="travel-toggles" role="group" aria-label="Layers">
          {meta.relief?.lk ? (
            <label>
              <input type="checkbox" checked={terrain} onChange={(e) => setTerrain(e.target.checked)} /> Terrain
            </label>
          ) : null}
          <label>
            <input type="checkbox" checked={showLabels} onChange={(e) => setShowLabels(e.target.checked)} /> Labels
          </label>
          <label>
            <input type="checkbox" checked={showBorders} onChange={(e) => setShowBorders(e.target.checked)} /> Borders
          </label>
        </div>
        {data ? (
          <label className="travel-pick">
            Start from{" "}
            <select
              value=""
              onChange={(e) => {
                const place = [...meta.checks.map((c) => ({ name: c.to, lon: c.lon, lat: c.lat })), ...(meta.places ?? []).filter((p) => p.kind === "city" || p.kind === "town")].find(
                  (c) => c.name === e.target.value,
                );
                if (place) {
                  const i = cellAt(meta, data.links, place.lon, place.lat);
                  if (i >= 0) setOrigin(i);
                }
              }}
            >
              <option value="">a town…</option>
              {[...new Set([...meta.checks.map((c) => c.to), ...(meta.places ?? []).filter((p) => p.kind === "city" || p.kind === "town").map((p) => p.name)])]
                .sort((a, b) => a.localeCompare(b))
                .map((name) => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
            </select>
          </label>
        ) : null}
      </div>
      <p className="travel-status" aria-live="polite">
        {originPoint ? (
          <>
            From <strong>{fmtCoord(originPoint)}</strong> {modeLabel}
            <span className="muted"> · worked out in this browser</span>
            {view === "map" ? <span className="muted"> · click the map to start somewhere else</span> : null}
          </>
        ) : error ? null : (
          "Loading the road and rail network…"
        )}
      </p>
      {error ? <p className="muted">{error}</p> : null}
      {view === "map" ? (
        <div className="travel-map-wrap">
          <div ref={container} className="travel-map" />
          <BasemapSwitch value={basemap} onChange={changeBasemap} />
          {hover ? (
            <div className="travel-hover" role="status">
              {formatMinutes(hover.minutes)} {modeLabel}
            </div>
          ) : null}
        </div>
      ) : raster && scale && originPoint && data ? (
        <CartogramCanvas
          key={view}
          raster={raster}
          origin={originPoint}
          outline={showBorders ? data.outline : null}
          color={colorCss}
          nodata={tokens.nodata}
          ink={theme === "dark" ? "#eef0f6" : "#0a0e1a"}
          ringStep={view === "centred" ? 25 : style === "gradient" ? 60 : Number(style)}
          fitMinutes={scale.max}
          densifyDeg={0.05}
          smoothCells={view === "centred" ? 0 : 4}
          labels={showLabels ? labels : []}
          halo={tokens.sea}
          radius={view === "centred" ? "distance" : "time"}
          relief={terrain ? relief : null}
          label={
            view === "centred"
              ? `Sri Lanka centred on ${fmtCoord(originPoint)}, true distance, coloured by travel time ${modeLabel}`
              : `Travel-time cartogram of Sri Lanka: travel time ${modeLabel} from ${fmtCoord(originPoint)}`
          }
        />
      ) : null}
      {data?.farGrid && view === "map" ? (
        <p className="travel-note">
          Hatched: more than 5 km from any mapped road, or more than 1 h from the main road network along tracks and
          minor roads. Times there are rough: a straight-line walk to the nearest road, then the slow road.
        </p>
      ) : null}
      {scale ? (
        <TravelLegend scale={scale} theme={theme} palette={palette} nodata={tokens.nodata} title={`Travel time ${modeLabel}`} />
      ) : null}
      {seconds && data ? (
        <table className="travel-table">
          <caption>Modelled times from the chosen place to six towns</caption>
          <thead>
            <tr>
              <th scope="col">To</th>
              <th scope="col">{mode === "car" ? "Car" : "Public transport (modelled)"}</th>
            </tr>
          </thead>
          <tbody>
            {meta.checks.map((c) => {
              const i = cellAt(meta, data.links, c.lon, c.lat);
              return (
                <tr key={c.to}>
                  <th scope="row">{c.to}</th>
                  <td>{i >= 0 ? formatMinutes(seconds[i] / 60) : "outside the grid"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      ) : null}
    </div>
  );
}

function rampRgbFromHex(hex: string): [number, number, number] {
  const v = parseInt(hex.slice(1), 16);
  return [(v >> 16) & 255, (v >> 8) & 255, v & 255];
}
