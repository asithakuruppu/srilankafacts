/** Greedy label placement: keep labels in priority order, drop any that overlap a kept one. */
export type Box = { x: number; y: number; w: number; h: number };

export function declutter(boxes: Box[], pad = 2): boolean[] {
  const kept: Box[] = [];
  return boxes.map((b) => {
    const hit = kept.some(
      (k) => b.x < k.x + k.w + pad && b.x + b.w + pad > k.x && b.y < k.y + k.h + pad && b.y + b.h + pad > k.y,
    );
    if (!hit) kept.push(b);
    return !hit;
  });
}

/** Approximate width of a label in pixels (no font metrics needed for the overlap test). */
export function textWidth(text: string, px = 12): number {
  return Math.ceil(text.length * px * 0.58);
}

type Ring = number[][];

function inRing(ring: Ring, x: number, y: number): boolean {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

/** Point in a GeoJSON Polygon or MultiPolygon (outer ring minus holes). */
export function inPolygon(
  geometry: { type: "Polygon"; coordinates: Ring[] } | { type: "MultiPolygon"; coordinates: Ring[][] },
  x: number,
  y: number,
): boolean {
  const polys = geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;
  return polys.some((poly) => inRing(poly[0], x, y) && !poly.slice(1).some((hole) => inRing(hole, x, y)));
}
