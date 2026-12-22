/** Data for the commuting-zones overlay (`slf commuting-zones`, atlas `commuting/`). */

import { loadJson } from "@/lib/atlas/data";
import type { Collection } from "@/lib/atlas/types";

export type DistrictShare = { geography_id: string; name: string; share: number };

export type CommutingZone = {
  zone_id: string;
  name: string;
  population: number;
  area_km2: number;
  districts: DistrictShare[];
};

export type CommutingInfo = {
  zones: number;
  attribution: string;
  licence: string;
  url: string;
  caveats: string[];
};

export type CommutingData = {
  info: CommutingInfo;
  zones: Collection<CommutingZone>;
};

export async function loadCommuting(): Promise<CommutingData> {
  const base = "/release/atlas/commuting";
  const [info, zones] = await Promise.all([
    loadJson<CommutingInfo>(`${base}/commuting.json`),
    loadJson<CommutingData["zones"]>(`${base}/zones.geojson`),
  ]);
  return { info, zones };
}

/** "Gampaha 92%, Colombo 5%"; shares under 1% are not listed. */
export function sharesText(districts: DistrictShare[]): string {
  return districts
    .filter((d) => d.share >= 0.01)
    .map((d) => `${d.name} ${Math.round(d.share * 100)}%`)
    .join(", ");
}
