import type { Raster } from "./types";

/** A raster of minutes from per-land-cell seconds; sea and missing cells are NaN. */
export function cellRaster(
  grid: { lon0: number; lat0: number; step: number; ncols: number; nrows: number },
  cells: ArrayLike<number>,
  seconds: ArrayLike<number>,
): Raster {
  const values = new Float32Array(grid.ncols * grid.nrows).fill(Number.NaN);
  for (let i = 0; i < cells.length; i++) values[cells[i]] = seconds[i] / 60;
  return { ...grid, values };
}

/** Value at (lon, lat): the cell there, else the nearest cell with a finite value within `reach`. */
export function sample(raster: Raster, lon: number, lat: number, reach = 2): number {
  const c = Math.floor((lon - raster.lon0) / raster.step);
  const r = Math.floor((lat - raster.lat0) / raster.step);
  let best = Number.NaN;
  let bestD = Infinity;
  for (let dr = -reach; dr <= reach; dr++) {
    for (let dc = -reach; dc <= reach; dc++) {
      const rr = r + dr;
      const cc = c + dc;
      if (rr < 0 || cc < 0 || rr >= raster.nrows || cc >= raster.ncols) continue;
      const v = raster.values[rr * raster.ncols + cc];
      const d = dr * dr + dc * dc;
      if (Number.isFinite(v) && d < bestD) {
        best = v;
        bestD = d;
        if (d === 0) return v;
      }
    }
  }
  return best;
}

const mercY = (lat: number) => Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360));
const invMercY = (y: number) => (360 / Math.PI) * Math.atan(Math.exp(y)) - 90;

/**
 * Paint a raster to a canvas whose rows are evenly spaced in Web Mercator, so MapLibre's image
 * source (which stretches linearly between its corners in Mercator) puts every cell in place.
 * `color` returns RGBA for a value; NaN values are left transparent.
 */
export function paint(
  raster: Raster,
  color: (value: number) => [number, number, number, number] | null,
  rowsPerCell = 2,
): { canvas: HTMLCanvasElement; coordinates: [[number, number], [number, number], [number, number], [number, number]] } {
  const { ncols, nrows, lon0, lat0, step, values } = raster;
  const lon1 = lon0 + ncols * step;
  const lat1 = Math.min(85, lat0 + nrows * step);
  const height = nrows * rowsPerCell;
  const canvas = document.createElement("canvas");
  canvas.width = ncols;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("no 2D canvas");
  const image = ctx.createImageData(ncols, height);
  const y0 = mercY(lat0);
  const y1 = mercY(lat1);
  const cache = new Map<number, [number, number, number, number] | null>();
  for (let py = 0; py < height; py++) {
    const lat = invMercY(y1 - ((py + 0.5) / height) * (y1 - y0));
    const r = Math.floor((lat - lat0) / step);
    if (r < 0 || r >= nrows) continue;
    for (let c = 0; c < ncols; c++) {
      const v = values[r * ncols + c];
      if (Number.isNaN(v)) continue;
      let rgba = cache.get(v);
      if (rgba === undefined) {
        rgba = color(v);
        cache.set(v, rgba);
      }
      if (!rgba) continue;
      const o = (py * ncols + c) * 4;
      image.data[o] = rgba[0];
      image.data[o + 1] = rgba[1];
      image.data[o + 2] = rgba[2];
      image.data[o + 3] = rgba[3];
    }
  }
  ctx.putImageData(image, 0, 0);
  return {
    canvas,
    coordinates: [
      [lon0, lat1],
      [lon1, lat1],
      [lon1, lat0],
      [lon0, lat0],
    ],
  };
}

/**
 * Mean of the finite values within `radius` cells (cells with no value stay NaN). Used only to
 * draw calmer isolines; the coloured cells always show the unsmoothed times.
 */
export function smooth(raster: Raster, radius = 2): Raster {
  const { ncols, nrows, values } = raster;
  const out = new Float32Array(values.length).fill(Number.NaN);
  for (let r = 0; r < nrows; r++) {
    for (let c = 0; c < ncols; c++) {
      if (!Number.isFinite(values[r * ncols + c])) continue;
      let sum = 0;
      let n = 0;
      for (let dr = -radius; dr <= radius; dr++) {
        const rr = r + dr;
        if (rr < 0 || rr >= nrows) continue;
        for (let dc = -radius; dc <= radius; dc++) {
          const cc = c + dc;
          if (cc < 0 || cc >= ncols) continue;
          const v = values[rr * ncols + cc];
          if (Number.isFinite(v)) {
            sum += v;
            n++;
          }
        }
      }
      out[r * ncols + c] = sum / n;
    }
  }
  return { ...raster, values: out };
}
