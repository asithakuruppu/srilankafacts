/**
 * The population-dot bundle (`slf grid dots`, D-070), copied to /release/dots by
 * prepare-release. One dot is a small cell with modelled population; it is not a house.
 */
export type DotIndex = {
  release: string;
  box: [number, number, number, number];
  attribution: string;
  gn: { id: string[]; name: string[]; ds: string[]; people: (number | null)[] };
  overview: { cells: number; people: number };
  districts: Record<string, number>;
  stats: { census_total: number; people_on_dots: number; detail_cells: number; half_land_share: number };
};

export type DotPart = {
  n: number;
  /** Web Mercator position relative to ORIGIN, two floats per dot. */
  position: Float32Array;
  gn: Uint16Array;
  /** People class 1..255 (log scale, comparable between resolutions). */
  value: Uint8Array;
};

export const mercatorX = (lon: number) => (lon + 180) / 360;
export const mercatorY = (lat: number) =>
  (1 - Math.asinh(Math.tan((lat * Math.PI) / 180)) / Math.PI) / 2;

/** Positions are stored relative to this point, so 32-bit floats keep sub-metre detail. */
export const ORIGIN: [number, number] = [mercatorX(80.7), mercatorY(7.9)];

/** Read one binary part: x[n] u16, y[n] u16, gn[n] u16, value[n] u8. */
export function parsePart(buffer: ArrayBuffer, box: DotIndex["box"]): DotPart {
  const n = buffer.byteLength / 7;
  if (!Number.isInteger(n)) {
    throw new Error("population dots: unexpected file length");
  }
  const x = new Uint16Array(buffer, 0, n);
  const y = new Uint16Array(buffer, 2 * n, n);
  const position = new Float32Array(2 * n);
  for (let i = 0; i < n; i += 1) {
    position[2 * i] = mercatorX(box[0] + (x[i] / 65535) * (box[2] - box[0])) - ORIGIN[0];
    position[2 * i + 1] = mercatorY(box[1] + (y[i] / 65535) * (box[3] - box[1])) - ORIGIN[1];
  }
  return { n, position, gn: new Uint16Array(buffer, 4 * n, n), value: new Uint8Array(buffer, 6 * n, n) };
}

/** Split a part by district, keeping the draw order (least crowded first). */
export function splitByDistrict(part: DotPart, gnIds: string[]): Map<string, DotPart> {
  const districtOf = gnIds.map((id) => id.slice(0, 4));
  const rows = new Map<string, number[]>();
  for (let i = 0; i < part.n; i += 1) {
    const district = districtOf[part.gn[i]];
    const list = rows.get(district);
    if (list) {
      list.push(i);
    } else {
      rows.set(district, [i]);
    }
  }
  return new Map(
    [...rows].map(([district, list]) => {
      const position = new Float32Array(2 * list.length);
      const gn = new Uint16Array(list.length);
      const value = new Uint8Array(list.length);
      list.forEach((source, i) => {
        position[2 * i] = part.position[2 * source];
        position[2 * i + 1] = part.position[2 * source + 1];
        gn[i] = part.gn[source];
        value[i] = part.value[source];
      });
      return [district, { n: list.length, position, gn, value }];
    }),
  );
}

async function get(path: string): Promise<Response> {
  const response = await fetch(`/release/dots/${path}`);
  if (!response.ok) {
    throw new Error(`population dots: ${path} returned ${response.status}`);
  }
  return response;
}

let index: Promise<DotIndex | null> | null = null;
/** Null when this build has no dot bundle (for example the CI fixture). */
export function loadDotIndex(): Promise<DotIndex | null> {
  index ??= get("index.json")
    .then((response) => response.json() as Promise<DotIndex>)
    .catch(() => null);
  return index;
}

const parts = new Map<string, Promise<DotPart>>();
export function loadDotPart(path: string, box: DotIndex["box"]): Promise<DotPart> {
  let part = parts.get(path);
  if (!part) {
    part = get(path)
      .then((response) => response.arrayBuffer())
      .then((buffer) => parsePart(buffer, box));
    part.catch(() => parts.delete(path));
    parts.set(path, part);
  }
  return part;
}
