/**
 * Rules for the finest view (D-067): native-resolution raster tiles, which region file holds a
 * tile, the colour of each class and which view a dataset is best read in. No DOM or map imports.
 */

import type { AdminMapLevel, MapLevel } from "@/lib/atlas/scale";

export type TileClass = { value: number; slug: string; label: string; color: string };
export type Region = { z: number; x: number; y: number; file: string; bytes: number };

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

/** RGBA for each of the 256 pixel values: chosen classes in colour, no data transparent. */
export function classPalette(set: Tileset, slugs: string[]): Uint8ClampedArray {
  const palette = new Uint8ClampedArray(256 * 4);
  for (const item of set.classes) {
    const hex = parseInt(item.color.slice(1), 16);
    const rgba = slugs.includes(item.slug) ? [hex >> 16, (hex >> 8) & 255, hex & 255, 255] : OTHER_CLASS;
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
