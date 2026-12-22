import fs from "node:fs";
import path from "node:path";

import type { CardIndicator } from "@/components/start/start-page";
import type { Chapter } from "@/components/start/types";
import type { DotIndex } from "@/lib/dots/data";
import { formatValue } from "@/lib/format";
import { getChildren, getGeography, getIndicator, getIndicatorLevel, getNationalValues } from "@/lib/release";

const WATER = "households_water_pipe_nwsdb_share";
const WOOD = "households_cooking_firewood_share";
const AGE = "population_age_60_plus_share";
const CARDS = [AGE, "population_sector_urban_share", WATER, WOOD, "households_cooking_gas_share"];
const SOURCE = "Census 2024, Department of Census and Statistics.";

function dotIndex(): DotIndex | null {
  const file = path.join(process.cwd(), "public/release/dots/index.json");
  return fs.existsSync(file) ? (JSON.parse(fs.readFileSync(file, "utf8")) as DotIndex) : null;
}

/** Highest and lowest district for one indicator, as "name at value". */
function extremes(id: string): { low: string; high: string } | null {
  const rows = (getIndicatorLevel(id, "district")?.values ?? [])
    .filter((row) => row.value !== null)
    .sort((a, b) => a.value! - b.value!);
  if (rows.length === 0) return null;
  const say = (row: (typeof rows)[number]) => ({
    value: formatValue(row.value, getIndicator(id)?.unit ?? "", getIndicator(id)?.decimals),
    name: getGeography(row.geography_id)?.name_en ?? row.geography_id,
  });
  const low = say(rows[0]);
  const high = say(rows[rows.length - 1]);
  return { low: `${low.value} in ${low.name}`, high: `${high.value} in ${high.name}` };
}

/**
 * The start page's chapters, every figure read from the release (or, for the share of land,
 * from the dot bundle). A chapter whose figure the release does not hold is left out.
 */
export function buildStory(): {
  chapters: Chapter[];
  cards: CardIndicator[];
  districts: Record<string, string>;
} | null {
  const dots = dotIndex();
  const national = getNationalValues();
  const total = national.get("population_total");
  if (!dots || !total) return null;
  const west = getIndicatorLevel("population_total", "province")?.values.find(
    (row) => row.geography_id === "LK1",
  )?.value;
  const percent = (value: number) => `${Math.round(value)}%`;

  const share = (
    id: string,
    chapter: Omit<Chapter, "stat" | "body" | "look" | "source">,
    body: (e: { low: string; high: string }) => string,
    note = "",
  ): Chapter | null => {
    const value = national.get(id);
    const range = extremes(id);
    if (value === undefined || !range) return null;
    return {
      ...chapter,
      stat: percent(value),
      body: body(range),
      source: `${SOURCE} ${note}Colour is the GN division figure.`,
      look: { kind: "indicator", id },
    };
  };

  const chapters: (Chapter | null)[] = [
    {
      id: "island",
      kicker: "Census 2024",
      title: "One island. Look closer.",
      stat: total.toLocaleString("en"),
      body: "people, drawn where they live. Every number about every place, with its source.",
      source: "Scroll to travel the island. Dots are modelled, not houses.",
      accent: ["#ff6b8b", "#ffc371"],
      sky: "#1b2a6b",
      camera: null,
      look: { kind: "people" },
    },
    {
      id: "half",
      kicker: "Crowded and empty",
      title: "of the land holds half of the people",
      stat: percent(dots.stats.half_land_share),
      body: "A few places carry as many people as the whole of the rest of the island.",
      source:
        "Modelled estimate: WorldPop 2025 pattern scaled to 2024 census totals, on hexagons about 130 m across.",
      accent: ["#ffd166", "#ff5f6d"],
      sky: "#4a2350",
      camera: null,
      look: { kind: "half" },
    },
    west
      ? {
          id: "west",
          kicker: "The western surge",
          title: "live in the Western Province",
          stat: percent((west / total) * 100),
          body: "Tilt the map and the west coast rises like a mountain range.",
          source: `${SOURCE} Peak heights are modelled.`,
          accent: ["#ffc371", "#ff3d81"],
          sky: "#5a1f4f",
          camera: { center: [80.1, 7.0], zoom: 9 },
          look: { kind: "people", spikes: true },
        }
      : null,
    share(
      WOOD,
      {
        id: "firewood",
        kicker: "In the kitchen",
        title: "of households cook with firewood",
        accent: ["#ff9e2c", "#ffe066"],
        sky: "#5b2a12",
        camera: null,
      },
      (e) => `From ${e.low} to ${e.high}. Brighter means a higher share.`,
    ),
    share(
      WATER,
      {
        id: "water",
        kicker: "At the tap",
        title: "get piped water from the Water Board",
        accent: ["#38d9a9", "#4dabf7"],
        sky: "#0b3f55",
        camera: { center: [79.95, 6.88], zoom: 11 },
      },
      () => "Colombo city and its suburbs, seen division by division.",
      "National Water Supply and Drainage Board supply only. ",
    ),
    share(
      AGE,
      {
        id: "age",
        kicker: "Growing older",
        title: "are aged 60 or over",
        accent: ["#d0a2ff", "#ff9ec7"],
        sky: "#33206b",
        camera: null,
      },
      (e) => `From ${e.low} to ${e.high}.`,
    ),
    {
      id: "find",
      kicker: "Your turn",
      title: "Find your place",
      stat: null,
      body: "Type the name of a Grama Niladhari division.",
      source: SOURCE,
      accent: ["#ffe066", "#63e6be"],
      sky: "#14466b",
      camera: null,
      look: { kind: "find" },
    },
  ];

  const cards = CARDS.flatMap((id) => {
    const indicator = getIndicator(id);
    return indicator
      ? [{ id, name: indicator.short_name ?? indicator.name, unit: indicator.unit, decimals: indicator.decimals ?? 1 }]
      : [];
  });
  const districts = Object.fromEntries(
    getChildren("LK")
      .flatMap((province) => getChildren(province.geography_id))
      .map((district) => [district.geography_id, district.name_en ?? district.geography_id]),
  );
  return { chapters: chapters.filter((c): c is Chapter => c !== null), cards, districts };
}
