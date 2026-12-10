/** Shapes of the travel-time files (`slf travel-time build`, D-066). All times are modelled. */

export type LayoutEntry = { name: string; type: string; offset: number; length: number };

export type TravelSource = {
  id: string;
  title: string;
  publisher: string;
  licence: string;
  attribution: string;
  landing: string;
  used_for: string;
  url: string;
  retrieved_at: string;
  sha256: string;
  snapshot_key: string;
};

export type TravelMeta = {
  kind: string;
  verification: string;
  origin: { name: string; lon: number; lat: number };
  graph: { nodes: number; edges: number; layout: LayoutEntry[] };
  grid: {
    lon0: number;
    lat0: number;
    step: number;
    ncols: number;
    nrows: number;
    cells: number;
    layout: LayoutEntry[];
  };
  no_value: number;
  unreachable_node: number;
  information_floor: { lk: string; world: string };
  assumptions: Record<string, unknown>;
  sources: TravelSource[];
  checks: { to: string; lon: number; lat: number; car_s: number; transit_s: number }[];
  /** Map labels: OpenStreetMap place=city|town nodes, cities first, then by population. */
  places?: { name: string; lon: number; lat: number; kind: "city" | "town" }[];
  sizes: Record<string, number>;
};

export type WorldFile = {
  grid: { lon0: number; lat0: number; step: number; ncols: number; nrows: number };
  /** [iata, name, lon, lat, iso country, municipality] */
  airports: [string, string, number, number, string, string?][];
  /** Previous airport on the fastest chain, "" for the origin airport. */
  via: string[];
  /** Layout of `world.bin`: `minutes` and `airport` (uint16 per grid cell; 65535 = none). */
  layout: LayoutEntry[];
  colombo_to_cmb_min: number;
  /** [name, country, lon, lat, Natural Earth scalerank], major cities first. */
  cities?: [string, string, number, number, number][];
};

export type Mode = "car" | "transit";

/** A regular lon/lat raster of values, row 0 at the south edge; NaN where there is no land. */
export type Raster = {
  lon0: number;
  lat0: number;
  step: number;
  ncols: number;
  nrows: number;
  values: Float32Array;
};
