/**
 * Map colours, a site-wide choice next to the theme switch:
 * - "blue": the house ramps (one hue), the default.
 * - "classic": the colours each kind of map traditionally uses (ColorBrewer ramps, terrain
 *   tints, the ESA WorldCover and Impact Observatory land cover hues, viridis where there is no
 *   convention). Colour is never a judgement: people topics get the neutral viridis ramp.
 */
import { DIVERGING, PROXIMITY, rampFor, SEQUENTIAL } from "@/lib/atlas/scale";

export type MapPalette = "blue" | "classic";
type Theme = "light" | "dark";

export const MAP_PALETTE_KEY = "slf-map-palette";

const VIRIDIS = ["#fde725", "#5ec962", "#21918c", "#3b528b", "#440154"];
const YL_OR_RD = ["#ffffb2", "#fecc5c", "#fd8d3c", "#f03b20", "#bd0026"];
const YL_GN_BU = ["#ffffcc", "#a1dab4", "#41b6c4", "#2c7fb8", "#253494"];
const YL_GN = ["#ffffcc", "#c2e699", "#78c679", "#31a354", "#006837"];
const YL_OR_BR = ["#ffffd4", "#fed98e", "#fe9929", "#d95f0e", "#993404"];
const OR_RD = ["#fef0d9", "#fdcc8a", "#fc8d59", "#e34a33", "#b30000"];
const REDS = ["#fee5d9", "#fcae91", "#fb6a4a", "#de2d26", "#a50f15"];
const RD_PU = ["#feebe2", "#fbb4b9", "#f768a1", "#c51b8a", "#7a0177"];
const BU_PU = ["#edf8fb", "#b3cde3", "#8c96c6", "#8856a7", "#810f7c"];
const PURPLES = ["#f2f0f7", "#cbc9e2", "#9e9ac8", "#756bb1", "#54278f"];
const TERRAIN = ["#2f8f4e", "#a6c96a", "#f2e394", "#bd8a4a", "#6e4128"];
const SOIL = ["#f6e8c3", "#dfc27d", "#bf812d", "#8c510a", "#543005"];
const NDVI = ["#a6611a", "#dfc27d", "#ffffbf", "#a6d96a", "#1a9641"];
const TEMPERATURE = ["#2c7bb6", "#abd9e9", "#ffffbf", "#fdae61", "#d7191c"];

/** Land cover class hues (ESA WorldCover, Impact Observatory legends), darkened where pale. */
const LAND_COVER: Record<string, string> = {
  tree: "#006400",
  trees: "#397d49",
  cropland: "#c93fd6",
  crops: "#d9791a",
  grassland: "#b8a800",
  shrubland: "#e09b00",
  rangeland: "#8f8a45",
  built_up: "#d40000",
  built: "#c4281b",
  bare: "#7d746a",
  water: "#0064c8",
  wetland: "#007f88",
  flooded_vegetation: "#5a68ad",
  mangrove: "#00995a",
};

/** Five steps from near-white to a class hue. */
function tints(hue: string): string[] {
  const from = [247, 247, 242];
  const to = [1, 3, 5].map((i) => parseInt(hue.slice(i, i + 2), 16));
  return [0.12, 0.32, 0.54, 0.77, 1].map(
    (t) =>
      `#${from.map((f, i) => Math.round(f + (to[i] - f) * t).toString(16).padStart(2, "0")).join("")}`,
  );
}

/** First match wins. Matched against indicator ids (and election measure ids). */
const FAMILIES: [RegExp, string[]][] = [
  [/^(turnout|votes_|electors_)/, PURPLES],
  [/tree_cover_loss/, RD_PU],
  [/^(canopy|tree_cover|forest|biomass)/, YL_GN],
  [/ndvi/, NDVI],
  [/^paddy/, YL_GN],
  [/^(elevation|slope|steep)/, TERRAIN],
  [/^soil_moisture/, YL_GN_BU],
  [/^soil/, SOIL],
  [/temperature/, TEMPERATURE],
  [/^evac_|^nearest_/, VIRIDIS],
  [/rainfall|flood|water/, YL_GN_BU],
  [/solar|cooking|lighting/, YL_OR_BR],
  [/^fire/, YL_OR_RD],
  [/^(mpi|poverty|poor_|di_|dengue|deaths|crude_death|lfs_unemploy)/, OR_RD],
  [/^(access_|rural_access|schools|health_facilit|osm_|places_|wikidata)/, BU_PU],
  [/built_up|settlement|building/, REDS],
  [/^(population_(total|density|female|male|midyear|estimated)|heigit|households_total|occupied_)/, YL_OR_RD],
];

/** The traditional ramp for an indicator, low to high. */
export function classicRamp(id: string): string[] {
  const cover = /land_cover_(.+)_(share|area)$/.exec(id);
  if (cover && LAND_COVER[cover[1]]) {
    return tints(LAND_COVER[cover[1]]);
  }
  return FAMILIES.find(([pattern]) => pattern.test(id))?.[1] ?? VIRIDIS;
}

/** Five-class sequential ramp for an indicator. */
export function sequentialColors(palette: MapPalette, theme: Theme, id: string): string[] {
  if (palette === "blue") {
    return rampFor(SEQUENTIAL, theme);
  }
  const ramp = classicRamp(id);
  // Viridis runs dark to light on a dark map, so high values still stand out.
  return ramp === VIRIDIS && theme === "dark" ? [...VIRIDIS].reverse() : ramp;
}

/** Change over time: classic is red (fall) to blue (rise). */
export function changeColors(palette: MapPalette, theme: Theme): string[] {
  return palette === "blue"
    ? rampFor(DIVERGING, theme)
    : ["#ca0020", "#f4a582", "#f7f7f7", "#92c5de", "#0571b0"];
}

/** Below and above the national figure: classic is orange to purple (no judgement implied). */
export const CLASSIC_COMPARE = ["#e66101", "#fdb863", "#f7f7f7", "#b2abd2", "#5e3c99"];

/** Similarity, nearest first. */
export function proximityColors(palette: MapPalette, theme: Theme): string[] {
  if (palette === "blue") {
    return rampFor(PROXIMITY, theme);
  }
  return theme === "dark" ? [...VIRIDIS].reverse() : VIRIDIS;
}

/** The place a similarity map is measured from. */
export function subjectColor(palette: MapPalette, theme: Theme): string {
  if (palette === "classic") {
    return "#e31a1c";
  }
  return theme === "dark" ? "#8da6ff" : "#1c3fae";
}
