import { describe, expect, it } from "vitest";

import { classPalette, finestActive, isShowing, OTHER_CLASS, recommendView, scaleSteps, tileFile, type Tileset } from "@/lib/atlas/finest";

const set = {
  region_min_zoom: 12,
  overview: { file: "overview.pmtiles", bytes: 1 },
  regions: [
    { z: 9, x: 370, y: 245, file: "r9.pmtiles", bytes: 1 },
    { z: 10, x: 742, y: 490, file: "r10.pmtiles", bytes: 1 },
  ],
  classes: [
    { value: 10, slug: "tree", label: "Tree cover", color: "#006400" },
    { value: 80, slug: "water", label: "Water", color: "#0064c8" },
  ],
} as Tileset;

describe("finest view rules", () => {
  it("reads zoomed-out tiles from the overview and close ones from their region", () => {
    expect(tileFile(set, 11, 1480, 980)).toBe("overview.pmtiles");
    expect(tileFile(set, 12, 370 * 8 + 7, 245 * 8)).toBe("r9.pmtiles");
    expect(tileFile(set, 14, 742 * 16, 490 * 16 + 15)).toBe("r10.pmtiles");
    expect(tileFile(set, 12, 0, 0)).toBeNull();
  });

  it("colours the chosen class, shades the others and leaves no data clear", () => {
    const palette = classPalette(set, ["tree"]);
    expect([...palette.slice(40, 44)]).toEqual([0, 100, 0, 255]);
    expect([...palette.slice(320, 324)]).toEqual(OTHER_CLASS);
    expect([...palette.slice(0, 4)]).toEqual([0, 0, 0, 0]);
  });

  it("turns on when asked, or in Auto once well zoomed in, only where pixels exist", () => {
    expect(finestActive("finest", 6, true)).toBe(true);
    expect(finestActive(null, 11, true)).toBe(true);
    expect(finestActive(null, 10.9, true)).toBe(false);
    expect(finestActive("district", 13, true)).toBe(false);
    expect(finestActive("finest", 13, false)).toBe(false);
  });

  it("recommends pixels, otherwise the finest level published", () => {
    expect(recommendView(true, ["province", "district", "ds", "gn"])).toBe("finest");
    expect(recommendView(false, ["province", "district", "ds", "gn"])).toBe("gn");
    expect(recommendView(false, ["district"])).toBe("district");
    expect(recommendView(false, ["ed"])).toBeNull();
    expect(isShowing("gn", false, "gn")).toBe(true);
    expect(isShowing("finest", false, "gn")).toBe(false);
  });
});

describe("value layers", () => {
  const scaled = {
    ...set,
    classes: [],
    scale: { lo: 0, hi: 254, unit: "m", colors: ["#000000", "#ffffff"] },
  } as Tileset;

  it("spreads the colour ramp over codes 1 to 255 and leaves 0 clear", () => {
    const palette = classPalette(scaled, []);
    expect([...palette.slice(0, 4)]).toEqual([0, 0, 0, 0]);
    expect([...palette.slice(4, 8)]).toEqual([0, 0, 0, 255]);
    expect([...palette.slice(1020, 1024)]).toEqual([255, 255, 255, 255]);
  });

  it("labels the ramp with the values it stands for", () => {
    expect(scaleSteps(scaled.scale!).map((step) => step.label)).toEqual(["0 m", "254 m or more"]);
  });
});
