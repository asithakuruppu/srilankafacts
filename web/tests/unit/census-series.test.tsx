import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { CensusTable, Series } from "@/components/atlas/charts";

// Two DCS tables report 2001 and 2012, as in change.json (history build).
const rows = [
  { year: 1871, population: 2400400, source: "Abstract", page: "1" },
  { year: 2001, population: 18797300, source: "Abstract", page: "1" },
  { year: 2012, population: 20359400, source: "Abstract", page: "1" },
  { year: 2001, population: 18797257, source: "Final Report", page: "69" },
  { year: 2012, population: 20359439, source: "Final Report", page: "69" },
  { year: 2024, population: 21781800, source: "Final Report", page: "69" },
];
const format = (value: number) => String(value);

describe("census history with a year in two sources", () => {
  const errors = vi.spyOn(console, "error");
  afterEach(() => errors.mockClear());

  it("draws every value, one line per source, without duplicate-key errors", () => {
    const { container } = render(
      <Series points={rows.map((r) => ({ year: r.year, value: r.population, source: r.source }))} format={format} />,
    );
    expect(errors).not.toHaveBeenCalled();
    expect(container.querySelectorAll("svg.series circle")).toHaveLength(rows.length);
    expect(container.querySelectorAll("svg.series path.series-line")).toHaveLength(2);
    expect(screen.getByText("2001: 18797300 (Abstract)")).toBeDefined();
    expect(screen.getByText("2001: 18797257 (Final Report)")).toBeDefined();
  });

  it("lists both figures in year order with their sources", () => {
    const { container } = render(<CensusTable rows={rows} format={format} />);
    expect(errors).not.toHaveBeenCalled();
    const body = [...container.querySelectorAll("tbody tr")].map((tr) => tr.textContent);
    expect(body).toEqual([
      "18712400400Abstract, p. 1",
      "200118797300Abstract, p. 1",
      "200118797257Final Report, p. 69",
      "201220359400Abstract, p. 1",
      "201220359439Final Report, p. 69",
      "202421781800Final Report, p. 69",
    ]);
    expect(screen.getByText(/More than one source table reports 2001, 2012,/)).toBeDefined();
  });
});
