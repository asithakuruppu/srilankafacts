"use client";

import { useEffect, useMemo, useRef, useState, type RefObject } from "react";
import type { Map as MapLibreMap } from "maplibre-gl";

import { colorsByGn } from "@/lib/dots/colors";
import { loadDotIndex, type DotIndex } from "@/lib/dots/data";
import { createDotLayer, type DotLayer, type DotLook } from "@/lib/dots/layer";
import { holdPaint } from "@/lib/dots/hold-paint";
import {
  setBackdrop,
  setMapStyle,
  useBackdrop,
  useMapStyle,
  type Backdrop,
  type MapStyle,
} from "@/lib/dots/use-map-style";
import { useLoaded } from "@/lib/atlas/use-loaded";

type Props = {
  /** The component's MapLibre map, read once `ready` is true (its style has loaded). */
  mapRef: RefObject<MapLibreMap | null>;
  ready: boolean;
  theme: "light" | "dark";
  /** Fill colour per unit id from the area map; null colours dots by crowding. */
  colors: Map<string, string> | null;
  /** Area fill layers to clear while dots are drawn (they still take hover and clicks). */
  fills: string[];
  /** Draw the dots under this layer (usually the first border layer). */
  before: string;
  /** Border line layers, hidden on the black backdrop. */
  borders?: string[];
  /** What to do with places the area map has no colour for. */
  missing?: "grey" | "hide";
  /** Maps a GN to a unit its p-code does not nest in, such as an electoral district. */
  unitOf?: (gnId: string) => string | null;
  /** Turns the dots off regardless of the visitor's choice (native-pixel views). */
  disabled?: boolean;
  /** Set false to hide the switch, when the page has its own. */
  controls?: boolean;
  /** Override the visitor's choice (the start page story). */
  force?: MapStyle;
};

const OPTIONS: [MapStyle, string][] = [
  ["dots", "Dots"],
  ["3d", "3D"],
  ["areas", "Areas"],
];

/** From this zoom the visitor can choose what sits behind the dots. */
const ZOOMED_IN = 8.5;

const BACKDROPS: [Backdrop, string][] = [
  ["borders", "Borders only"],
  ["black", "Black"],
];

/** Population dots on a map, with the switch between dots, peaks and areas. */
export default function PopulationDots({
  mapRef,
  ready,
  theme,
  colors,
  fills,
  before,
  borders = [before],
  missing = "grey",
  unitOf,
  disabled = false,
  controls = true,
  force,
}: Props) {
  const [map, setMap] = useState<MapLibreMap | null>(null);
  useEffect(() => {
    setMap(ready ? mapRef.current : null);
  }, [mapRef, ready]);
  const chosen = useMapStyle();
  const style = force ?? chosen;
  const index = useLoaded<DotIndex | null>(loadDotIndex, "dot-index");
  const active = Boolean(index) && !disabled && style !== "areas";
  const layer = useRef<DotLayer | null>(null);
  const [added, setAdded] = useState<MapLibreMap | null>(null);
  const fillKey = fills.join();
  const borderKey = borders.join();
  const backdrop = useBackdrop();
  const [zoomed, setZoomed] = useState(false);
  useEffect(() => {
    if (!map) {
      return;
    }
    const update = () => setZoomed(map.getZoom() >= ZOOMED_IN);
    update();
    map.on("zoom", update);
    return () => {
      map.off("zoom", update);
    };
  }, [map]);
  const black = active && zoomed && backdrop === "black";

  const byGn = useMemo(
    () => (index && colors ? colorsByGn(index.gn.id, index.gn.ds, colors, unitOf) : null),
    [colors, index, unitOf],
  );
  const look = useMemo<DotLook>(
    () => ({ theme: black ? "dark" : theme, spikes: style === "3d", byGn, missing }),
    [black, byGn, missing, style, theme],
  );
  const latest = useRef(look);
  useEffect(() => {
    latest.current = look;
    layer.current?.setLook(look);
  }, [added, look]);

  useEffect(() => {
    if (!map || !active || !index) {
      return;
    }
    const made = createDotLayer(index, latest.current);
    map.addLayer(made, map.getLayer(before) ? before : undefined);
    layer.current = made;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- tells the effects below the layer exists
    setAdded(map);
    return () => {
      layer.current = null;
      setAdded(null);
      // The map may already be gone when its component unmounts first.
      try {
        if (map.getLayer(made.id)) {
          map.removeLayer(made.id);
        }
      } catch {}
    };
  }, [active, before, index, map]);

  // Borders only: the area colours are cleared, since the dots carry them.
  useEffect(() => {
    if (!map || !added) {
      return;
    }
    return holdPaint(map, fillKey.split(","), "fill-opacity", 0);
  }, [added, fillKey, map]);

  // Borders drawn to separate filled areas are too dark to see on the deep sea.
  useEffect(() => {
    if (!map || !added || theme !== "dark" || black) {
      return;
    }
    return holdPaint(map, borderKey.split(","), "line-color", "rgba(190, 202, 255, 0.45)");
  }, [added, black, borderKey, map, theme]);

  useEffect(() => {
    if (!map || !added || !black || !map.getLayer("population-dots")) {
      return;
    }
    map.addLayer(
      { id: "dot-black", type: "background", paint: { "background-color": "#000000" } },
      "population-dots",
    );
    const restore = holdPaint(map, borderKey.split(","), "line-opacity", 0);
    return () => {
      restore();
      try {
        if (map.getLayer("dot-black")) {
          map.removeLayer("dot-black");
        }
      } catch {}
    };
  }, [added, black, borderKey, map]);

  // A deep sea behind the dots, so they glow; the map's own colour comes back afterwards.
  useEffect(() => {
    if (!map || !added || theme !== "dark" || !map.getLayer("sea")) {
      return;
    }
    const previous = map.getPaintProperty("sea", "background-color");
    map.setPaintProperty("sea", "background-color", "#070a18");
    return () => {
      try {
        map.setPaintProperty("sea", "background-color", previous);
      } catch {}
    };
  }, [added, map, theme]);

  const tilted = active && style === "3d";
  useEffect(() => {
    if (!map) {
      return;
    }
    const pitch = tilted ? 55 : 0;
    if (Math.abs(map.getPitch() - pitch) > 1) {
      map.easeTo({ pitch, duration: 900 });
    }
  }, [map, tilted]);

  if (!index || disabled || !controls) {
    return null;
  }
  return (
    <>
    <div className="dot-switch" role="group" aria-label="Map style">
      {OPTIONS.map(([id, label]) => (
        <button key={id} type="button" aria-pressed={style === id} onClick={() => setMapStyle(id)}>
          {label}
        </button>
      ))}
      {active ? <span title={index.attribution}>Dots are modelled, not houses</span> : null}
    </div>
    {active && zoomed ? (
      <div className="dot-switch dot-backdrop" role="group" aria-label="Map background">
        {BACKDROPS.map(([id, label]) => (
          <button key={id} type="button" aria-pressed={backdrop === id} onClick={() => setBackdrop(id)}>
            {label}
          </button>
        ))}
      </div>
    ) : null}
    </>
  );
}
