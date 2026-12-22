"use client";

import { useEffect, useMemo, useRef, useState, type RefObject } from "react";
import type { Map as MapLibreMap } from "maplibre-gl";

import { colorsByGn } from "@/lib/dots/colors";
import { loadDotIndex, type DotIndex } from "@/lib/dots/data";
import { createDotLayer, type DotLayer, type DotLook } from "@/lib/dots/layer";
import { setMapStyle, useMapStyle, type MapStyle } from "@/lib/dots/use-map-style";
import { useLoaded } from "@/lib/atlas/use-loaded";

type Props = {
  /** The component's MapLibre map, read once `ready` is true (its style has loaded). */
  mapRef: RefObject<MapLibreMap | null>;
  ready: boolean;
  theme: "light" | "dark";
  /** Fill colour per unit id from the area map; null colours dots by crowding. */
  colors: Map<string, string> | null;
  /** Area fill layers to fade back while dots are drawn. */
  fills: string[];
  /** Draw the dots under this layer (usually the first border layer). */
  before: string;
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

/** Population dots on a map, with the switch between dots, peaks and areas. */
export default function PopulationDots({
  mapRef,
  ready,
  theme,
  colors,
  fills,
  before,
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

  const byGn = useMemo(
    () => (index && colors ? colorsByGn(index.gn.id, index.gn.ds, colors, unitOf) : null),
    [colors, index, unitOf],
  );
  const look = useMemo<DotLook>(
    () => ({ theme, spikes: style === "3d", byGn, missing }),
    [byGn, missing, style, theme],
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

  // Fills stay in place (hover and click need them) but fade to a faint tint under the dots.
  useEffect(() => {
    if (!map || !added) {
      return;
    }
    const ids = fillKey.split(",").filter((id) => map.getLayer(id));
    const previous = ids.map((id) => map.getPaintProperty(id, "fill-opacity"));
    ids.forEach((id) => map.setPaintProperty(id, "fill-opacity", 0.1));
    return () => {
      try {
        ids.forEach((id, i) => map.setPaintProperty(id, "fill-opacity", previous[i] ?? 1));
      } catch {}
    };
  }, [added, fillKey, map]);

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
    <div className="dot-switch" role="group" aria-label="Map style">
      {OPTIONS.map(([id, label]) => (
        <button key={id} type="button" aria-pressed={style === id} onClick={() => setMapStyle(id)}>
          {label}
        </button>
      ))}
      {active ? <span title={index.attribution}>Dots are modelled, not houses</span> : null}
    </div>
  );
}
