import { describe, expect, it } from "vitest";

import { distanceBearing, medianSpeed, polar } from "@/lib/travel/cartogram";
import { bandIndex, bandScale, formatMinutes, makeScale, scaleT } from "@/lib/travel/colors";
import { isolines } from "@/lib/travel/contours";
import { unpack } from "@/lib/travel/decode";
import { cellRaster, sample } from "@/lib/travel/raster";
import { findCell, NO, shortestTimes, timesFromCell, transitTimes, UNREACHABLE, type Graph } from "@/lib/travel/route";

/** 0 -road- 1 -rail- 2 ; nodes 1 and 2 are stations (the pipeline test uses the same toy). */
function toyGraph(): Graph {
  const edges: [number, number, number, number, number, number][] = [
    [0, 1, 100, 200, 1000, NO],
    [1, 0, 100, 200, 1000, NO],
    [1, 2, NO, NO, NO, 300],
    [2, 1, NO, NO, NO, 300],
  ];
  const col = (k: number) => Uint16Array.from(edges.map((e) => e[k]));
  return {
    n: 3,
    offsets: Uint32Array.from([0, 1, 3, 4]),
    targets: Uint32Array.from(edges.map((e) => e[1])),
    car: col(2),
    bus: col(3),
    walk: col(4),
    rail: col(5),
    station: Uint8Array.from([0, 1, 1]),
  };
}

const WAITS = { bus: 600, rail: 900 };

describe("routing", () => {
  it("finds car times and leaves rail-only nodes unreached", () => {
    const d = shortestTimes(toyGraph(), toyGraph().car, 0);
    expect(Array.from(d)).toEqual([0, 100, Infinity]);
  });

  it("charges a wait to board a bus and a train (matches the pipeline)", () => {
    const d = transitTimes(toyGraph(), 0, WAITS);
    expect(d[1]).toBe(600 + 200);
    expect(d[2]).toBe(600 + 200 + 900 + 300);
  });

  it("walks when walking is faster than waiting", () => {
    const d = transitTimes(toyGraph(), 0, { bus: 5000, rail: 900 });
    expect(d[1]).toBe(1000);
  });

  it("reads 16-bit node ids with their own no-link value", () => {
    const links = {
      cell: Uint32Array.from([1, 2]),
      carNode: Uint16Array.from([0, 0xffff]),
      carS: Uint16Array.from([5, 5]),
      walkNode: Uint16Array.from([0, 1]),
      walkS: Uint16Array.from([5, 5]),
      unreachable: 0xffff,
    };
    expect(Array.from(timesFromCell(toyGraph(), links, 0, "car", WAITS))).toEqual([0, Infinity]);
  });

  it("adds both access legs for cells and marks unlinked cells unreached", () => {
    const links = {
      cell: Uint32Array.from([3, 7, 9]),
      carNode: Uint32Array.from([0, 1, UNREACHABLE]),
      carS: Uint16Array.from([10, 20, NO]),
      walkNode: Uint32Array.from([0, 2, 1]),
      walkS: Uint16Array.from([30, 40, 50]),
      unreachable: UNREACHABLE,
    };
    const car = timesFromCell(toyGraph(), links, 0, "car", WAITS);
    expect(Array.from(car)).toEqual([0, 10 + 100 + 20, Infinity]);
    const pt = timesFromCell(toyGraph(), links, 0, "transit", WAITS);
    expect(pt[1]).toBe(30 + 2000 + 40);
    expect(findCell(links.cell, 7)).toBe(1);
    expect(findCell(links.cell, 8)).toBe(-1);
  });
});

describe("decode", () => {
  it("reads aligned little-endian views", () => {
    const buf = new ArrayBuffer(16);
    const view = new DataView(buf);
    view.setUint32(0, 7, true);
    view.setUint16(4, 9, true);
    view.setUint16(6, 65535, true);
    view.setInt32(8, -5, true);
    const out = unpack(buf, [
      { name: "a", type: "uint32", offset: 0, length: 1 },
      { name: "b", type: "uint16", offset: 4, length: 2 },
      { name: "c", type: "int32", offset: 8, length: 1 },
    ]);
    expect(Array.from(out.a)).toEqual([7]);
    expect(Array.from(out.b)).toEqual([9, 65535]);
    expect(Array.from(out.c)).toEqual([-5]);
  });
});

describe("isolines", () => {
  it("draws the 30 min line between a 20 and a 40 min cell", () => {
    const raster = cellRaster({ lon0: 0, lat0: 0, step: 1, ncols: 2, nrows: 2 }, [0, 1, 2, 3], [1200, 2400, 1200, 2400]);
    const fc = isolines(raster, [30]);
    const segs = fc.features[0].geometry.coordinates;
    expect(segs).toHaveLength(1);
    for (const [lon] of segs[0]) expect(lon).toBeCloseTo(1.0);
  });

  it("skips squares touching the sea", () => {
    const raster = cellRaster({ lon0: 0, lat0: 0, step: 1, ncols: 2, nrows: 2 }, [0, 1, 2], [0, 3600, 0]);
    expect(isolines(raster, [30]).features[0].geometry.coordinates).toHaveLength(0);
    expect([0, 60]).toContain(sample(raster, 1.5, 1.5, 1));
    expect(Number.isNaN(sample(raster, 1.5, 1.5, 0))).toBe(true);
  });
});

describe("colour scales", () => {
  it("bands evenly up to the 98th percentile", () => {
    const minutes = Float32Array.from({ length: 101 }, (_, i) => i); // 0..100, p98 = 98
    const s = makeScale(minutes, 30);
    expect(s.max).toBe(120);
    expect(s.edges).toEqual([30, 60, 90, 120]);
    expect(scaleT(10, s)).toBe(0);
    expect(scaleT(119, s)).toBe(1);
    expect(scaleT(500, s)).toBe(1);
    expect(makeScale(Float32Array.from([Infinity]), null).max).toBe(60);
  });

  it("keeps an open last band on the world scale", () => {
    const s = bandScale([180, 360, Infinity]);
    expect(s.max).toBe(360);
    expect(bandIndex(100, s)).toBe(0);
    expect(bandIndex(5000, s)).toBe(2);
  });

  it("formats minutes", () => {
    expect(formatMinutes(45)).toBe("45 min");
    expect(formatMinutes(120)).toBe("2 h");
    expect(formatMinutes(150)).toBe("2 h 30 min");
    expect(formatMinutes(Infinity)).toBe("not reached");
  });
});

describe("cartogram", () => {
  it("keeps the bearing and puts the point at time × speed", () => {
    const [dist, bearing] = distanceBearing(80, 7, 80, 8);
    expect(dist).toBeCloseTo(111.2, 0);
    expect(bearing).toBeCloseTo(0);
    const [x, y] = polar(60 * 2, bearing);
    expect(x).toBeCloseTo(0);
    expect(y).toBeCloseTo(120);
    const [, east] = distanceBearing(80, 7, 81, 7);
    expect(east).toBeCloseTo(Math.PI / 2, 1);
  });

  it("uses the median ground speed for the scale", () => {
    expect(medianSpeed([10, 20, 30], [10, 10, 10])).toBe(2);
    expect(medianSpeed([10], [Infinity])).toBe(1);
  });
});

describe("labels and palettes", () => {
  it("keeps labels in priority order and drops overlaps", async () => {
    const { declutter } = await import("@/lib/travel/labels");
    const shown = declutter([
      { x: 0, y: 0, w: 50, h: 10 },
      { x: 10, y: 5, w: 50, h: 10 },
      { x: 100, y: 0, w: 20, h: 10 },
    ]);
    expect(shown).toEqual([true, false, true]);
  });

  it("finds a point inside a polygon but not inside its hole", async () => {
    const { inPolygon } = await import("@/lib/travel/labels");
    const square = [
      [0, 0],
      [10, 0],
      [10, 10],
      [0, 10],
      [0, 0],
    ];
    const hole = [
      [4, 4],
      [6, 4],
      [6, 6],
      [4, 6],
      [4, 4],
    ];
    const g = { type: "Polygon" as const, coordinates: [square, hole] };
    expect(inPolygon(g, 2, 2)).toBe(true);
    expect(inPolygon(g, 5, 5)).toBe(false);
    expect(inPolygon(g, 12, 2)).toBe(false);
  });

  it("runs the multi-hue ramp from bright to dark in both themes", async () => {
    const { rampRgb } = await import("@/lib/travel/colors");
    const lum = ([r, g, b]: [number, number, number]) => 0.2126 * r + 0.7152 * g + 0.0722 * b;
    for (const theme of ["light", "dark"] as const) {
      const near = lum(rampRgb(0, theme, "multi"));
      const mid = lum(rampRgb(0.5, theme, "multi"));
      const far = lum(rampRgb(1, theme, "multi"));
      expect(near).toBeGreaterThan(mid);
      expect(mid).toBeGreaterThan(far);
    }
  });
});
