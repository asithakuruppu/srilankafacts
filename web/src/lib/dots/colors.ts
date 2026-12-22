export type Rgb = [number, number, number];

export const rgb = (hex: string): Rgb =>
  [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as Rgb;

/** How crowded a cell is, from few to many people. */
export const DENSITY_RAMP = {
  dark: ["#2b1b6e", "#7a2a9c", "#e0486b", "#ffa94d", "#fffbe0"],
  light: ["#ffe58a", "#fdae3d", "#f26b2d", "#c41f3b", "#5c0a3d"],
} as const;

/** 256 colours along a ramp, indexed by a dot's people class. */
export function densityLut(ramp: readonly string[]): Uint8Array {
  const stops = ramp.map(rgb);
  const lut = new Uint8Array(256 * 3);
  for (let value = 0; value < 256; value += 1) {
    const at = (value / 255) * (stops.length - 1);
    const i = Math.min(stops.length - 2, Math.floor(at));
    for (let channel = 0; channel < 3; channel += 1) {
      lut[value * 3 + channel] = Math.round(
        stops[i][channel] + (stops[i + 1][channel] - stops[i][channel]) * (at - i),
      );
    }
  }
  return lut;
}

/**
 * The colour each GN division's dots take from an area map: the colour of the unit the
 * division belongs to at whatever level the map is showing. Null means the map has no colour
 * for that division.
 */
export function colorsByGn(
  gnIds: string[],
  dsIds: string[],
  colors: Map<string, string>,
  unitOf?: (gnId: string) => string | null,
): (Rgb | null)[] {
  const cache = new Map<string, Rgb>();
  return gnIds.map((gn, i) => {
    const hex =
      colors.get(gn) ??
      colors.get(dsIds[i]) ??
      colors.get(gn.slice(0, 4)) ??
      colors.get(gn.slice(0, 3)) ??
      colors.get(unitOf?.(gn) ?? "");
    if (!hex) {
      return null;
    }
    let value = cache.get(hex);
    if (!value) {
      value = rgb(hex);
      cache.set(hex, value);
    }
    return value;
  });
}
