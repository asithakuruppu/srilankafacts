import type { Map as MapLibreMap } from "maplibre-gl";

type PaintName = Parameters<MapLibreMap["getPaintProperty"]>[1];

/**
 * Keeps paint properties at a value while the dots are drawn, even when the map's own effects
 * repaint them (theme, indicator or level changes). Returns a function that puts back whatever
 * the map last asked for.
 */
export function holdPaint(map: MapLibreMap, layers: string[], property: PaintName, value: unknown) {
  const wanted = new Map<string, unknown>();
  const held = JSON.stringify(value);
  const apply = () => {
    for (const id of layers) {
      if (!map.getLayer(id)) {
        continue;
      }
      const current = map.getPaintProperty(id, property);
      if (JSON.stringify(current) !== held) {
        wanted.set(id, current);
        map.setPaintProperty(id, property, value as never);
      }
    }
  };
  apply();
  map.on("styledata", apply);
  return () => {
    // The map may already be gone when its component unmounts first.
    try {
      map.off("styledata", apply);
      wanted.forEach((previous, id) => map.setPaintProperty(id, property, previous as never));
    } catch {}
  };
}
