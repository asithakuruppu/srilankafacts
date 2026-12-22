import { describe, expect, it } from "vitest";

import { sharesText } from "@/lib/atlas/commuting";

describe("sharesText", () => {
  it("lists districts as whole percentages and leaves out slivers under 1%", () => {
    expect(
      sharesText([
        { geography_id: "LK12", name: "Gampaha", share: 0.9237 },
        { geography_id: "LK11", name: "Colombo", share: 0.0538 },
        { geography_id: "LK92", name: "Kegalle", share: 0.004 },
      ]),
    ).toBe("Gampaha 92%, Colombo 5%");
  });
});
