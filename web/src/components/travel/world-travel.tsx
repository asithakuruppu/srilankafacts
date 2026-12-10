"use client";

import { unpack } from "@/lib/travel/decode";
import "maplibre-gl/dist/maplibre-gl.css";

import type { GeoJSONSource, ImageSource, Map as MapLibreMap } from "maplibre-gl";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { MAP_TOKENS } from "@/components/atlas/atlas-map";
import { useTheme } from "@/lib/atlas/use-theme";
import { distanceBearing } from "@/lib/travel/cartogram";
import { bandScale, formatMinutes, rampCss, rampRgb, scaleT, type Palette } from "@/lib/travel/colors";
import { inPolygon } from "@/lib/travel/labels";
import { paint, sample } from "@/lib/travel/raster";
import type { Raster, TravelMeta, WorldFile } from "@/lib/travel/types";

import CartogramCanvas, { type Outline } from "./cartogram-canvas";
import TravelLegend from "./legend";
import { LabelLayer, type MapLabel } from "./map-labels";
import Segmented from "./segmented";

const BASE = "/release/travel";
const EDGES = [180, 360, 540, 720, 1080, 1440, 2160, 2880, Infinity];
type View = "map" | "cartogram" | "centred";

type CountryProps = { name: string; iso: string; lx: number; ly: number; rank: number };
type Countries = {
  type: "FeatureCollection";
  features: {
    properties: CountryProps;
    geometry: { type: "Polygon"; coordinates: number[][][] } | { type: "MultiPolygon"; coordinates: number[][][][] };
  }[];
};
type Loaded = { world: WorldFile; outline: Countries; raster: Raster; airport: ArrayLike<number> };

const NONE = 65535;

async function load(): Promise<Loaded> {
  const [world, outline, bin] = await Promise.all([
    fetch(`${BASE}/world.json`).then((r) => {
      if (!r.ok) throw new Error(`world.json: ${r.status}`);
      return r.json() as Promise<WorldFile>;
    }),
    fetch(`${BASE}/world_outline.json`).then((r) => r.json() as Promise<Countries>),
    fetch(`${BASE}/world.bin`).then((r) => {
      if (!r.ok) throw new Error(`world.bin: ${r.status}`);
      return r.arrayBuffer();
    }),
  ]);
  const g = world.grid;
  const arrays = unpack(bin, world.layout);
  const minutes = arrays.minutes;
  const values = new Float32Array(g.ncols * g.nrows).fill(Number.NaN);
  for (let i = 0; i < values.length; i++) if (minutes[i] !== NONE) values[i] = minutes[i];
  return { world, outline, raster: { ...g, values }, airport: arrays.airport };
}

/** Minutes, arrival airport (-1: by road inside Sri Lanka) and flights for one grid cell. */
function cellInfo(data: Loaded, cell: number): { minutes: number; airport: number; flights: number } | null {
  const minutes = data.raster.values[cell];
  if (!Number.isFinite(minutes)) return null;
  const a = data.airport[cell];
  if (a === NONE) return { minutes, airport: -1, flights: 0 };
  return { minutes, airport: a, flights: chain(data.world, a).length - 1 };
}

function cellAt(data: Loaded, lon: number, lat: number): number {
  const g = data.world.grid;
  const c = Math.floor((lon - g.lon0) / g.step);
  const r = Math.floor((lat - g.lat0) / g.step);
  return c >= 0 && r >= 0 && c < g.ncols && r < g.nrows ? r * g.ncols + c : -1;
}

/** The airport chain from Colombo to an airport, e.g. "CMB → DXB → LHR". */
export function chain(world: WorldFile, airportIndex: number): string[] {
  const index = new Map(world.airports.map((a, i) => [a[0], i]));
  const out: string[] = [];
  let code = world.airports[airportIndex]?.[0];
  let guard = 0;
  while (code && guard++ < 12) {
    out.unshift(code);
    const i = index.get(code);
    code = i === undefined ? "" : world.via[i];
  }
  return out;
}

/**
 * World: a static map of the fastest modelled trip from Colombo, by road to the airport, then
 * flights on the 2014 OpenFlights network, then by road from the arrival airport.
 */
const escapeHtml = (text: string) =>
  text.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c] ?? c);

/** What a point on the world map says: country, nearest airport town, time and route. */
export function describePoint(data: Loaded, lon: number, lat: number): { title: string; lines: string[] } | null {
  const cell = cellAt(data, lon, lat);
  const info = cell >= 0 ? cellInfo(data, cell) : null;
  const country = data.outline.features.find((f) => inPolygon(f.geometry, lon, lat))?.properties.name;
  if (!info) {
    return country ? { title: country, lines: [`No modelled time here (no land cell in the ${data.world.grid.step}° grid).`] } : null;
  }
  const { minutes, airport, flights } = info;
  if (airport < 0) {
    return { title: country ?? "Sri Lanka", lines: [`About ${formatMinutes(minutes)} by road from Colombo.`] };
  }
  const a = data.world.airports[airport];
  const [km] = distanceBearing(a[2], a[3], lon, lat);
  const town = a[5] ? `${a[5]} (${a[0]})` : `${a[1]} (${a[0]})`;
  return {
    title: country ?? `Near ${town}`,
    lines: [
      `About ${formatMinutes(minutes)} from Colombo.`,
      `Fly ${chain(data.world, airport).join(" → ")} (${flights} flight${flights === 1 ? "" : "s"}), land at ${town}, then about ${Math.round(km)} km by road.`,
    ],
  };
}

export default function WorldTravel({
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
  const popupRef = useRef<import("maplibre-gl").Popup | null>(null);
  const [mapReady, setMapReady] = useState(false);
  const [data, setData] = useState<Loaded | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<View>("map");
  const [hover, setHover] = useState<{ lon: number; lat: number; cell: number } | null>(null);
  const scale = useMemo(() => bandScale(EDGES), []);

  useEffect(() => {
    load()
      .then(setData)
      .catch((e: unknown) => setError(`The world travel-time file could not be loaded (${String(e)}).`));
  }, []);

  useEffect(() => {
    if (view !== "map") return;
    let cancelled = false;
    (async () => {
      const probe = document.createElement("canvas");
      if (!probe.getContext("webgl2") && !probe.getContext("webgl")) {
        setError("This browser cannot draw WebGL maps. The cartogram view still works.");
        return;
      }
      const { Map: MapLibrary, Marker, Popup, NavigationControl, setWorkerUrl } = await import("maplibre-gl");
      setWorkerUrl("/release/maplibre-gl-worker.mjs");
      if (cancelled || !container.current) return;
      const t = MAP_TOKENS[theme];
      const map = new MapLibrary({
        container: container.current,
        style: { version: 8, sources: {}, layers: [{ id: "sea", type: "background", paint: { "background-color": t.sea } }] },
        bounds: [-170, -56, 179, 75],
        attributionControl: {
          compact: true,
          customAttribution:
            'Modelled from <a href="https://openflights.org/data.php" target="_blank" rel="noopener">OpenFlights</a> routes (2014, ODbL), <a href="https://ourairports.com/data/" target="_blank" rel="noopener">OurAirports</a>, <a href="https://www.naturalearthdata.com/" target="_blank" rel="noopener">Natural Earth</a> and <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a>',
        },
        dragRotate: false,
        renderWorldCopies: false,
        minZoom: 0,
        maxZoom: 7,
      });
      map.addControl(new NavigationControl({ showCompass: false }), "top-right");
      map.touchZoomRotate.disableRotation();
      mapRef.current = map;
      map.on("load", () => {
        const blank = document.createElement("canvas");
        blank.width = 1;
        blank.height = 1;
        map.addSource("tt", {
          type: "image",
          url: blank.toDataURL(),
          coordinates: [
            [-180, 85],
            [180, 85],
            [180, -60],
            [-180, -60],
          ],
        });
        map.addLayer({ id: "tt", type: "raster", source: "tt", paint: { "raster-resampling": "nearest", "raster-fade-duration": 0 } });
        map.addSource("outline", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
        map.addLayer({
          id: "outline",
          type: "line",
          source: "outline",
          paint: { "line-color": theme === "dark" ? "#eef0f6" : "#0a0e1a", "line-width": 0.8, "line-opacity": 0.75 },
        });
        map.addSource("origin", {
          type: "geojson",
          data: { type: "Feature", properties: {}, geometry: { type: "Point", coordinates: [meta.origin.lon, meta.origin.lat] } },
        });
        map.addLayer({
          id: "origin",
          type: "circle",
          source: "origin",
          paint: { "circle-radius": 5, "circle-color": t.select, "circle-stroke-color": t.selectCasing, "circle-stroke-width": 2 },
        });
        labelRef.current = new LabelLayer(map, Marker);
        popupRef.current = new Popup({ closeButton: true, maxWidth: "300px" });
        setMapReady(true);
      });
    })();
    return () => {
      cancelled = true;
      labelRef.current?.destroy();
      labelRef.current = null;
      popupRef.current?.remove();
      popupRef.current = null;
      mapRef.current?.remove();
      mapRef.current = null;
      setMapReady(false);
    };
  }, [view, theme, meta]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !data) return;
    const { canvas, coordinates } = paint(
      data.raster,
      (v) => {
        const [r, g, b] = rampRgb(scaleT(v, scale), theme, palette);
        return [r, g, b, 255];
      },
      2,
    );
    (map.getSource("tt") as ImageSource).updateImage({ url: canvas.toDataURL(), coordinates });
    (map.getSource("outline") as GeoJSONSource).setData(data.outline as never);
    const onMove = (e: { lngLat: { lng: number; lat: number } }) => {
      const cell = cellAt(data, e.lngLat.lng, e.lngLat.lat);
      setHover(cell >= 0 && Number.isFinite(data.raster.values[cell]) ? { lon: e.lngLat.lng, lat: e.lngLat.lat, cell } : null);
    };
    const onClick = (e: { lngLat: { lng: number; lat: number } }) => {
      const info = describePoint(data, e.lngLat.lng, e.lngLat.lat);
      if (!info || !popupRef.current) return;
      popupRef.current
        .setLngLat([e.lngLat.lng, e.lngLat.lat])
        .setHTML(
          `<strong>${escapeHtml(info.title)}</strong>${info.lines.map((l) => `<br>${escapeHtml(l)}`).join("")}<br><span class="travel-popup-note">Modelled, not measured.</span>`,
        )
        .addTo(map);
    };
    map.on("mousemove", onMove);
    map.on("click", onClick);
    map.getCanvas().style.cursor = "pointer";
    return () => {
      map.off("mousemove", onMove);
      map.off("click", onClick);
    };
  }, [mapReady, data, scale, theme, palette]);

  const colorCss = useCallback((m: number) => rampCss(scaleT(m, scale), theme, palette), [scale, theme, palette]);

  // Major city labels (Natural Earth populated places, biggest first), with the time there
  const labels = useMemo<MapLabel[]>(() => {
    if (!data) return [];
    return (data.world.cities ?? []).map(([name, , lon, lat, rank]) => {
      const t = sample(data.raster, lon, lat, 2);
      return { lon, lat, name, detail: Number.isFinite(t) ? formatMinutes(t) : "", strong: rank === 0 };
    });
  }, [data]);

  useEffect(() => {
    if (mapReady) labelRef.current?.set(labels);
  }, [mapReady, labels]);
  const cartoLabels = useMemo(() => labels.filter((l, i) => l.strong || i < 40), [labels]);
  const origin = useMemo(() => ({ lon: meta.origin.lon, lat: meta.origin.lat }), [meta]);

  let hoverText: string | null = null;
  if (hover && data) {
    const info = cellInfo(data, hover.cell);
    if (info) {
      const { minutes, airport, flights } = info;
      if (airport < 0) {
        hoverText = `about ${formatMinutes(minutes)} by road from Colombo`;
      } else {
        const a = data.world.airports[airport];
        const [km] = distanceBearing(a[2], a[3], hover.lon, hover.lat);
        hoverText = `about ${formatMinutes(minutes)}: ${chain(data.world, airport).join(" → ")} (${flights} flight${flights === 1 ? "" : "s"}), then about ${Math.round(km)} km by road`;
      }
    }
  }

  return (
    <div className="travel-panel">
      <div className="travel-controls">
        {paletteControl}
        <Segmented
          label="View"
          value={view}
          options={[
            ["map", "Map"],
            ["cartogram", "Distance cartogram"],
            ["centred", "Centred on Sri Lanka"],
          ]}
          onChange={setView}
        />
      </div>
      <p className="travel-status">
        Click anywhere for the place and its time. Fastest modelled trip from <strong>{meta.origin.name}</strong>: by road to Bandaranaike International Airport
        {data ? ` (about ${Math.round(data.world.colombo_to_cmb_min)} min)` : ""}, flights on the{" "}
        <strong>June 2014</strong> OpenFlights route network, then by road. Static: it always starts in Colombo.
      </p>
      {error ? <p className="muted">{error}</p> : null}
      {view === "map" ? (
        <div className="travel-map-wrap">
          <div ref={container} className="travel-map travel-map-world" />
          {hoverText ? (
            <div className="travel-hover" role="status">
              {hoverText}
            </div>
          ) : null}
        </div>
      ) : data ? (
        <CartogramCanvas
          raster={data.raster}
          origin={origin}
          outline={data.outline as unknown as Outline}
          color={colorCss}
          nodata={tokens.nodata}
          ink={theme === "dark" ? "#eef0f6" : "#0a0e1a"}
          ringStep={view === "centred" ? 2000 : 360}
          fitMinutes={2880}
          densifyDeg={1}
          smoothCells={view === "centred" ? 0 : 2}
          breakFraction={0.05}
          outlineSmoothCells={view === "centred" ? 0 : 5}
          outlineAlpha={view === "centred" ? 0.8 : 0.45}
          radius={view === "centred" ? "distance" : "time"}
          labels={cartoLabels}
          halo={tokens.sea}
          label={
            view === "centred"
              ? "World map centred on Colombo (azimuthal equidistant), coloured by modelled travel time"
              : "Distance cartogram of the world: modelled travel time from Colombo"
          }
        />
      ) : null}
      <TravelLegend scale={scale} theme={theme} palette={palette} nodata={tokens.nodata} title="Fastest modelled trip from Colombo" />
    </div>
  );
}
