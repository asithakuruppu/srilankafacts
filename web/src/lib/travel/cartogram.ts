/**
 * Distance cartogram: every point keeps its bearing from the origin, and its distance from the
 * origin becomes its travel time. Distances are great-circle (azimuthal equidistant), so the
 * same code serves Sri Lanka and the world.
 */

const R = 6371.0088; // km

export function toRad(d: number): number {
  return (d * Math.PI) / 180;
}

/** Great-circle distance (km) and initial bearing (radians, clockwise from north). */
export function distanceBearing(lon0: number, lat0: number, lon: number, lat: number): [number, number] {
  const p1 = toRad(lat0);
  const p2 = toRad(lat);
  const dl = toRad(lon - lon0);
  const a = Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  const dist = 2 * R * Math.asin(Math.min(1, Math.sqrt(a)));
  const y = Math.sin(dl) * Math.cos(p2);
  const x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
  return [dist, Math.atan2(y, x)];
}

/** Screen-plane position (x east, y north) at `radius` along `bearing`. */
export function polar(radius: number, bearing: number): [number, number] {
  return [radius * Math.sin(bearing), radius * Math.cos(bearing)];
}

/**
 * Median ground speed (km per minute) over points with a finite, positive time: used to set the
 * cartogram scale so a typical place stays about where the map puts it.
 */
export function medianSpeed(dists: ArrayLike<number>, minutes: ArrayLike<number>): number {
  const ratios: number[] = [];
  for (let i = 0; i < dists.length; i++) {
    const t = minutes[i];
    if (Number.isFinite(t) && t > 1 && dists[i] > 0) ratios.push(dists[i] / t);
  }
  if (!ratios.length) return 1;
  ratios.sort((a, b) => a - b);
  return ratios[Math.floor(ratios.length / 2)];
}
