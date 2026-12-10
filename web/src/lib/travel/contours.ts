import type { Raster } from "./types";

type Pt = [number, number];

/**
 * Isolines of a raster at the given levels (marching squares over cell centres). Squares
 * touching a cell with no value are skipped, so lines stop at the coast and at unreached land.
 * Returns one MultiLineString of short segments per level, in lon/lat.
 */
export function isolines(
  raster: Raster,
  levels: number[],
): { type: "FeatureCollection"; features: { type: "Feature"; properties: { level: number }; geometry: { type: "MultiLineString"; coordinates: Pt[][] } }[] } {
  const { ncols, nrows, values, lon0, lat0, step } = raster;
  const x = (c: number) => lon0 + (c + 0.5) * step;
  const y = (r: number) => lat0 + (r + 0.5) * step;
  const features = levels.map((level) => {
    const segments: Pt[][] = [];
    for (let r = 0; r < nrows - 1; r++) {
      for (let c = 0; c < ncols - 1; c++) {
        const a = values[r * ncols + c]; // bottom-left
        const b = values[r * ncols + c + 1]; // bottom-right
        const d = values[(r + 1) * ncols + c]; // top-left
        const e = values[(r + 1) * ncols + c + 1]; // top-right
        if (!Number.isFinite(a) || !Number.isFinite(b) || !Number.isFinite(d) || !Number.isFinite(e)) continue;
        const pts: Pt[] = [];
        const cross = (v1: number, v2: number, p1: Pt, p2: Pt) => {
          if ((v1 < level) !== (v2 < level)) {
            const t = (level - v1) / (v2 - v1);
            pts.push([p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])]);
          }
        };
        const bl: Pt = [x(c), y(r)];
        const br: Pt = [x(c + 1), y(r)];
        const tl: Pt = [x(c), y(r + 1)];
        const tr: Pt = [x(c + 1), y(r + 1)];
        cross(a, b, bl, br); // bottom
        cross(b, e, br, tr); // right
        cross(e, d, tr, tl); // top
        cross(d, a, tl, bl); // left
        if (pts.length === 2) segments.push([pts[0], pts[1]]);
        else if (pts.length === 4) {
          segments.push([pts[0], pts[1]], [pts[2], pts[3]]);
        }
      }
    }
    return {
      type: "Feature" as const,
      properties: { level },
      geometry: { type: "MultiLineString" as const, coordinates: segments },
    };
  });
  return { type: "FeatureCollection", features };
}
