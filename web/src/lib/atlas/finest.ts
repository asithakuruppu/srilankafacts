/**
 * Rules for the finest view (D-067): native-resolution raster tiles, which region file holds a
 * tile, the colour of each class and which view a dataset is best read in. No DOM or map imports.
 */

import type { AdminMapLevel, MapLevel } from "@/lib/atlas/scale";

export type TileClass = { value: number; slug: string; label: string; color: string };
export type Region = { z: number; x: number; y: number; file: string; bytes: number };

/** Value layers spread lo..hi over codes 1..255; the ramp colours are evenly spaced stops. */
export type Scale = { lo: number; hi: number; unit: string; colors: string[] };

export type Tileset = {
  id: string;
  title: string;
  year: string;
  pixel_m: number;
  min_zoom: number;
  max_zoom: number;
  /** Region files hold this tile zoom and closer; the overview file holds the rest. */
  region_min_zoom: number;
  classes: TileClass[];
  /** Null for class layers. */
  scale?: Scale | null;
  /** What kind of reading this is, in plain words. */
  note: string;
  overview: { file: string; bytes: number };
  regions: Region[];
  licence: string | null;
  attribution: string | null;
};

export type TileIndex = {
  tilesets: Record<string, Tileset>;
  /** Indicator id to the tileset and the class slugs it is about. */
  indicators: Record<string, { tileset: string; classes: string[] }>;
};

/** Map zoom from which Auto shows native pixels, and region files start to load. */
export const FINEST_MIN_ZOOM = 11;

/** Shade for classes the indicator is not about: [r, g, b, a]. */
export const OTHER_CLASS: [number, number, number, number] = [140, 140, 140, 60];

/** The file holding tile z/x/y, or null where the island has no data. */
export function tileFile(set: Tileset, z: number, x: number, y: number): string | null {
  if (z < set.region_min_zoom) {
    return set.overview.file;
  }
  const region = set.regions.find((r) => r.z <= z && x >> (z - r.z) === r.x && y >> (z - r.z) === r.y);
  return region?.file ?? null;
}

const rgb = (color: string) => {
  const hex = parseInt(color.slice(1), 16);
  return [hex >> 16, (hex >> 8) & 255, hex & 255];
};

/** Legend steps of a value layer: one per ramp colour, the outer ones saying they are open. */
export function scaleSteps(scale: Scale): { color: string; label: string }[] {
  const last = scale.colors.length - 1;
  return scale.colors.map((color, i) => {
    const value = +(scale.lo + ((scale.hi - scale.lo) * i) / last).toFixed(1);
    return { color, label: `${value} ${scale.unit}${i === last ? " or more" : ""}` };
  });
}

/** RGBA for each of the 256 pixel values: chosen classes (or the value ramp), 0 transparent. */
export function classPalette(set: Tileset, slugs: string[]): Uint8ClampedArray {
  const palette = new Uint8ClampedArray(256 * 4);
  if (set.scale) {
    const stops = set.scale.colors.map(rgb);
    for (let code = 1; code < 256; code += 1) {
      const at = ((code - 1) / 254) * (stops.length - 1);
      const low = Math.min(Math.floor(at), stops.length - 2);
      const mix = at - low;
      const mixed = stops[low].map((v, i) => v + (stops[low + 1][i] - v) * mix);
      palette.set([...mixed, 255], code * 4);
    }
    return palette;
  }
  for (const item of set.classes) {
    const rgba = slugs.includes(item.slug) ? [...rgb(item.color), 255] : OTHER_CLASS;
    palette.set(rgba, item.value * 4);
  }
  return palette;
}

/** Native pixels are drawn when asked for, or in Auto once well zoomed in. */
export function finestActive(pinned: MapLevel | "finest" | null, zoom: number, hasLayer: boolean): boolean {
  return hasLayer && (pinned === "finest" || (pinned === null && zoom >= FINEST_MIN_ZOOM));
}

export type View = AdminMapLevel | "finest";

/**
 * The view a dataset is best read in: its native pixels if it has them, otherwise the finest
 * area level it is published for (`available` runs coarse to fine).
 */
export function recommendView(hasLayer: boolean, available: MapLevel[]): View | null {
  if (hasLayer) {
    return "finest";
  }
  const deepest = available[available.length - 1];
  return deepest && deepest !== "ed" ? deepest : null;
}

export const isShowing = (view: View, finest: boolean, level: MapLevel): boolean =>
  view === "finest" ? finest : !finest && level === view;
