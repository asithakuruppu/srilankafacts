import { describe, expect, it } from "vitest";

import { changeColors, classicRamp, sequentialColors } from "@/lib/atlas/palettes";
import { SEQUENTIAL } from "@/lib/atlas/scale";

describe("map palettes", () => {
  it("keeps the blue ramps as they were", () => {
    expect(sequentialColors("blue", "light", "elevation_mean")).toEqual(SEQUENTIAL.light);
  });

  it("gives each kind of indicator its own five colours", () => {
    const ids = ["elevation_mean", "rainfall_annual", "population_density", "land_cover_tree_share"];
    const ramps = ids.map((id) => classicRamp(id));
    expect(new Set(ramps.map((ramp) => ramp.join())).size).toBe(ids.length);
    for (const ramp of ramps) {
      expect(ramp).toHaveLength(5);
      ramp.forEach((colour) => expect(colour).toMatch(/^#[0-9a-f]{6}$/));
    }
  });

  it("does not read people topics as counts or hardship", () => {
    expect(classicRamp("population_ethnicity_malay_share")).toEqual(classicRamp("sex_ratio"));
  });

  it("has five classes for change", () => {
    expect(changeColors("classic", "light")).toHaveLength(5);
  });
});
