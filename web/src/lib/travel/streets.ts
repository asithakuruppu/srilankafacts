import { layers, namedFlavor } from "@protomaps/basemaps";
import type { LayerSpecification, Map as MapLibreMap } from "maplibre-gl";

/**
 * A street basemap without labels (D-067): Protomaps vector tiles for Sri Lanka (OSM, ODbL), cut
 * into two PMTiles files so each stays under the static host's 25 MiB file limit (D-053). Zoom
 * 0-12 come from one file and zoom 13 from the other; beyond 13 MapLibre over-zooms. Every
 * symbol (label and icon) layer is dropped, so only the page's own labels show.
 */
export const STREETS_ATTRIBUTION =
  '<a href="https://protomaps.com" target="_blank" rel="noopener">Protomaps</a> © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>';

const FILES = [
  { id: "streets", file: "lk-z0-12.pmtiles", minzoom: 0, maxzoom: 13 },
  { id: "streets13", file: "lk-z13.pmtiles", minzoom: 13, maxzoom: 24 },
];

let registered: Promise<void> | null = null;

/** Register the pmtiles:// protocol with MapLibre once per page. */
export function registerPmtiles(addProtocol: (name: string, fn: never) => void): Promise<void> {
  registered ??= import("pmtiles").then(({ Protocol }) => {
    const protocol = new Protocol();
    addProtocol("pmtiles", protocol.tile as never);
  });
  return registered;
}

/** Layers without labels for one source, shown between `minzoom` and `maxzoom`. */
export function streetLayers(source: string, theme: "light" | "dark", minzoom: number, maxzoom: number): LayerSpecification[] {
  return layers(source, namedFlavor(theme === "dark" ? "dark" : "light"), { lang: "en" })
    .filter((l) => l.type !== "symbol" && l.type !== "background")
    .map((l) => ({ ...l, id: `${source}-${l.id}`, minzoom, maxzoom }) as LayerSpecification);
}

/** Add both sources and their layers, hidden, just above `beforeId`'s predecessor. */
export function addStreets(map: MapLibreMap, base: string, theme: "light" | "dark", beforeId: string): string[] {
  const ids: string[] = [];
  for (const f of FILES) {
    map.addSource(f.id, {
      type: "vector",
      url: `pmtiles://${new URL(`${base}/${f.file}`, window.location.href).href}`,
      attribution: STREETS_ATTRIBUTION,
    });
    for (const layer of streetLayers(f.id, theme, f.minzoom, f.maxzoom)) {
      map.addLayer({ ...layer, layout: { ...(layer.layout ?? {}), visibility: "none" } } as LayerSpecification, beforeId);
      ids.push(layer.id);
    }
  }
  return ids;
}

export function showStreets(map: MapLibreMap, ids: string[], visible: boolean): void {
  for (const id of ids) if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", visible ? "visible" : "none");
}
