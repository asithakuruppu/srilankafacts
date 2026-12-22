/**
 * Map colours, a site-wide choice next to the theme switch:
 * - "vivid": bright many-hue ramps, one family per kind of topic, the default (D-070).
 * - "blue": the house ramps (one hue).
 * - "classic": the colours each kind of map traditionally uses (ColorBrewer ramps, terrain
 *   tints, the ESA WorldCover and Impact Observatory land cover hues, viridis where there is no
 *   convention). Colour is never a judgement: people topics get the neutral viridis ramp.
 */
import { DIVERGING, PROXIMITY, rampFor, SEQUENTIAL } from "@/lib/atlas/scale";

export type MapPalette = "vivid" | "blue" | "classic";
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

type ThemeRamps = Record<Theme, string[]>;

/** Low to high: deep to bright on a dark map, pale to deep on a light one. */
const VIVID: Record<"heat" | "sea" | "leaf" | "rose" | "sky", ThemeRamps> = {
  heat: {
    dark: ["#6a3fc0", "#a93a86", "#d04c3f", "#f79a1e", "#fff07a"],
    light: ["#fff0b8", "#ffb454", "#f4624f", "#b0237c", "#3d1478"],
  },
  sea: {
    dark: ["#4a52c8", "#2f7fd6", "#1fa3b5", "#4fd39a", "#e8ff8f"],
    light: ["#eafbc0", "#86e0a6", "#27b3b8", "#2467b3", "#27206e"],
  },
  leaf: {
    dark: ["#2c7f86", "#27996a", "#45b25a", "#a5dd4b", "#f7ff9c"],
    light: ["#f6fbb6", "#b5e25c", "#4fbb5c", "#178064", "#0d3b4a"],
  },
  rose: {
    dark: ["#6440b8", "#9c3aa8", "#d6478b", "#ff9e7a", "#fff2c2"],
    light: ["#ffe8cc", "#ffaa93", "#ee5a92", "#9c2c92", "#31126b"],
  },
  sky: {
    dark: ["#4257c4", "#2479d8", "#19a7d8", "#66e3d0", "#f2ffd6"],
    light: ["#e4fbd9", "#78dfd0", "#20a9dd", "#2160c2", "#241a70"],
  },
};

function vividRamp(theme: Theme, id: string): string[] {
  const family = /rainfall|flood|water|travel|access|nearest|evac/.test(id)
    ? VIVID.sea
    : /tree|forest|canopy|biomass|paddy|ndvi|land_cover|elevation|soil/.test(id)
      ? VIVID.leaf
      : /age_|sex_|household|housing|poverty|poor_|mpi|dengue|deaths|unemploy/.test(id)
        ? VIVID.rose
        : /sector|built|density|population|school|health|turnout|votes|electors/.test(id)
          ? VIVID.sky
          : VIVID.heat;
  const fuel = /cooking|lighting|solar|fire|temperature/.test(id);
  return (fuel ? VIVID.heat : family)[theme];
}

/** Five-class sequential ramp for an indicator. */
export function sequentialColors(palette: MapPalette, theme: Theme, id: string): string[] {
  if (palette === "vivid") {
    return vividRamp(theme, id);
  }
  if (palette === "blue") {
    return rampFor(SEQUENTIAL, theme);
  }
  const ramp = classicRamp(id);
  // Viridis runs dark to light on a dark map, so high values still stand out.
  return ramp === VIRIDIS && theme === "dark" ? [...VIRIDIS].reverse() : ramp;
}

/** Change over time: classic is red (fall) to blue (rise). */
export function changeColors(palette: MapPalette, theme: Theme): string[] {
  if (palette === "vivid") {
    return theme === "dark"
      ? ["#ff7a3d", "#a8562a", "#2f3650", "#2b6fb0", "#5fe0ff"]
      : ["#e8590c", "#ffb184", "#eef0f4", "#86c5ff", "#2352d8"];
  }
  return palette === "blue"
    ? rampFor(DIVERGING, theme)
    : ["#ca0020", "#f4a582", "#f7f7f7", "#92c5de", "#0571b0"];
}

/** Below and above the national figure: classic is orange to purple (no judgement implied). */
export const CLASSIC_COMPARE = ["#e66101", "#fdb863", "#f7f7f7", "#b2abd2", "#5e3c99"];

/** Similarity, nearest first. */
export function proximityColors(palette: MapPalette, theme: Theme): string[] {
  if (palette === "vivid") {
    return theme === "dark"
      ? ["#fff07a", "#f79a1e", "#d04c3f", "#6b2a73", "#2b2466"]
      : ["#3d1478", "#b0237c", "#f4624f", "#ffb454", "#fff0b8"];
  }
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
