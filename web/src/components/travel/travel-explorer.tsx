"use client";

import { useEffect, useState } from "react";

import { useMapPalette } from "@/lib/atlas/use-map-palette";
import type { TravelMeta } from "@/lib/travel/types";

import LkTravel from "./lk-travel";
import WorldTravel from "./world-travel";

type Tab = "lk" | "world";

/** Two tabs, Sri Lanka and World, kept in the address as `?tab=`. */
export default function TravelExplorer({ meta }: { meta: TravelMeta }) {
  const [tab, setTab] = useState<Tab>("lk");
  const palette = useMapPalette() === "classic" ? "multi" : "blue";

  useEffect(() => {
    const wanted = new URLSearchParams(window.location.search).get("tab");
    // eslint-disable-next-line react-hooks/set-state-in-effect -- the address is only readable after hydration
    if (wanted === "world") setTab("world");
  }, []);

  const choose = (next: Tab) => {
    setTab(next);
    const url = new URL(window.location.href);
    url.searchParams.set("tab", next);
    window.history.replaceState(null, "", url);
  };

  return (
    <div className="travel-explorer">
      <div className="travel-tabs" role="tablist" aria-label="Map">
        {(
          [
            ["lk", "Sri Lanka"],
            ["world", "World"],
          ] as [Tab, string][]
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            role="tab"
            id={`travel-tab-${id}`}
            aria-selected={tab === id}
            aria-controls={`travel-panel-${id}`}
            className={tab === id ? "is-active" : undefined}
            onClick={() => choose(id)}
          >
            {label}
          </button>
        ))}
      </div>
      <div role="tabpanel" id={`travel-panel-${tab}`} aria-labelledby={`travel-tab-${tab}`}>
        {tab === "lk" ? (
          <LkTravel meta={meta} palette={palette} />
        ) : (
          <WorldTravel meta={meta} palette={palette} />
        )}
      </div>
    </div>
  );
}
