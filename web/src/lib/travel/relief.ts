import type { Relief, ReliefGrid } from "./types";

/** Flat ground in the pipeline's hillshade (sun at 45°): 1 + 254 × sin 45°. */
export const FLAT = 181;

/** Load a greyscale relief PNG into a byte array (red channel; 0 = no data). */
export async function loadRelief(url: string, grid: ReliefGrid): Promise<Relief> {
  const blob = await fetch(url).then((r) => {
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    return r.blob();
  });
  const bitmap = await createImageBitmap(blob);
  const canvas = document.createElement("canvas");
  canvas.width = bitmap.width;
  canvas.height = bitmap.height;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  if (!ctx) throw new Error("no 2D canvas");
  ctx.drawImage(bitmap, 0, 0);
  const rgba = ctx.getImageData(0, 0, bitmap.width, bitmap.height).data;
  const shade = new Uint8ClampedArray(bitmap.width * bitmap.height);
  for (let i = 0; i < shade.length; i++) shade[i] = rgba[i * 4];
  return { ...grid, ncols: bitmap.width, nrows: bitmap.height, shade };
}

/** Shade at (lon, lat): 0 = no data. */
export function shadeAt(relief: Relief, lon: number, lat: number): number {
  const c = Math.floor((lon - relief.lon0) / relief.step);
  const r = Math.floor((relief.lat1 - lat) / relief.step);
  if (c < 0 || r < 0 || c >= relief.ncols || r >= relief.nrows) return 0;
  return relief.shade[r * relief.ncols + c];
}

/**
 * Multiply an RGB colour by a relief shade, keeping flat ground at its own colour: darker on
 * slopes facing away from the sun, lighter on slopes facing it. `strength` 0..1.
 */
export function shadeRgb(rgb: [number, number, number], shade: number, strength = 0.75): [number, number, number] {
  if (!shade) return rgb;
  const f = 1 + strength * ((shade - FLAT) / FLAT);
  return [Math.min(255, rgb[0] * f), Math.min(255, rgb[1] * f), Math.min(255, rgb[2] * f)];
}
