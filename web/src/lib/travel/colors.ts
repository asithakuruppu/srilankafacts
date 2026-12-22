/**
 * Colour for travel time, in one of two palettes:
 * - "blue": one hue, sequential (dataviz reference ramp 700 -> 100). Nearest places are the
 *   strongest step; dark mode runs from the light end so near places still stand out.
 * - "multi": a multi-hue ramp (viridis stops, yellow -> green -> blue -> purple) for more
 *   separation between steps. Its lightness still falls steadily, so order survives colour-blind
 *   vision and greyscale; it is not a rainbow.
 */
export type Palette = "blue" | "multi";

const RAMPS: Record<Palette, string[]> = {
  blue: ["#0e3d7e", "#1757ac", "#2370cd", "#338ced", "#6aabf1", "#9dc8f7", "#cce3fd"],
  multi: ["#fde725", "#b5de2b", "#6ece58", "#35b779", "#1f9e89", "#26828e", "#31688e", "#3e4989", "#482878", "#440154"],
};

function hexToRgb(hex: string): [number, number, number] {
  const v = parseInt(hex.slice(1), 16);
  return [(v >> 16) & 255, (v >> 8) & 255, v & 255];
}

const RGB: Record<Palette, [number, number, number][]> = {
  blue: RAMPS.blue.map(hexToRgb),
  multi: RAMPS.multi.map(hexToRgb),
};

/** RGB for t in [0, 1] (0 = nearest). */
export function rampRgb(t: number, theme: "light" | "dark", palette: Palette = "blue"): [number, number, number] {
  const stops = RGB[palette];
  const flip = palette === "blue" && theme === "dark";
  const u = Math.min(1, Math.max(0, flip ? 1 - t : t));
  const x = u * (stops.length - 1);
  const i = Math.min(stops.length - 2, Math.floor(x));
  const f = x - i;
  const a = stops[i];
  const b = stops[i + 1];
  return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];
}

export function rampCss(t: number, theme: "light" | "dark", palette: Palette = "blue"): string {
  const [r, g, b] = rampRgb(t, theme, palette);
  return `rgb(${Math.round(r)} ${Math.round(g)} ${Math.round(b)})`;
}

export type Scale = {
  /** Upper end of the scale in minutes. */
  max: number;
  /** Band edges (banded) or tick marks (gradient), ascending, ending at `max`. */
  edges: number[];
  /** Banded: one flat colour per band. Otherwise a continuous gradient. */
  banded: boolean;
};

/**
 * Even bands of `step` minutes (or a gradient with hour ticks when `step` is null) reaching the
 * 98th percentile of the finite values, rounded up to a whole step.
 */
export function makeScale(minutes: ArrayLike<number>, step: number | null): Scale {
  const finite: number[] = [];
  for (let i = 0; i < minutes.length; i++) {
    const v = minutes[i];
    if (Number.isFinite(v)) finite.push(v);
  }
  finite.sort((a, b) => a - b);
  const p98 = finite.length ? finite[Math.floor(0.98 * (finite.length - 1))] : 60;
  const unit = step ?? 60;
  const max = Math.max(unit, Math.ceil(p98 / unit) * unit);
  const edges: number[] = [];
  for (let e = unit; e <= max; e += unit) edges.push(e);
  return { max, edges, banded: step !== null };
}

/**
 * Uneven fixed bands (the world map). End `edges` with Infinity for an open last band
 * ("48 h or more"); `max` is the last finite edge.
 */
export function bandScale(edges: number[]): Scale {
  const finite = edges.filter((e) => Number.isFinite(e));
  return { max: finite[finite.length - 1] ?? 60, edges, banded: true };
}

/** Index of the band a time falls in (0-based; the last band takes everything beyond). */
export function bandIndex(minutes: number, scale: Scale): number {
  for (let i = 0; i < scale.edges.length; i++) {
    if (minutes < scale.edges[i]) return i;
  }
  return scale.edges.length - 1;
}

/** Position on the ramp for a time; banded scales give every band one flat step. */
export function scaleT(minutes: number, scale: Scale): number {
  if (!scale.banded) return Math.min(1, minutes / scale.max);
  const n = scale.edges.length;
  return n === 1 ? 0 : bandIndex(minutes, scale) / (n - 1);
}

/** "45 min", "2 h", "2 h 30 min". */
export function formatMinutes(minutes: number): string {
  if (!Number.isFinite(minutes)) return "not reached";
  const m = Math.round(minutes);
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60);
  const rest = m % 60;
  return rest ? `${h} h ${rest} min` : `${h} h`;
}
