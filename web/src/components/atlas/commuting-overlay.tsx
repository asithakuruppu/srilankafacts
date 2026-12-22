"use client";

/**
 * Commuting zones (Data for Good at Meta) drawn as outlines over the atlas. Zones only: no
 * flows. The control appears only when the atlas bundle carries `commuting/`.
 */

import type { GeoJSONSource, Map as MapLibreMap, MapMouseEvent } from "maplibre-gl";
import { useEffect, useState } from "react";

import { type CommutingData, loadCommuting, sharesText } from "@/lib/atlas/commuting";

const SOURCE = "cz";
const LAYERS = ["cz-fill", "cz-casing", "cz-line", "cz-active"] as const;
const NONE = "__none__";
const COLORS = {
  light: { line: "#8a1c7c", casing: "#ffffff" },
  dark: { line: "#f29be6", casing: "#14161c" },
};

export default function CommutingOverlay({
  map,
  theme,
}: {
  /** The ready map, or null while it loads. */
  map: MapLibreMap | null;
  theme: "light" | "dark";
}) {
  const [data, setData] = useState<CommutingData | null>(null);
  const [on, setOn] = useState(false);
  const [active, setActive] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    loadCommuting()
      .then((loaded) => {
        if (!cancelled) {
          setData(loaded);
        }
      })
      // A bundle without the zones simply has no control.
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!map || !data || !on) {
      return;
    }
    map.addSource(SOURCE, { type: "geojson", data: data.zones as never });
    map.addLayer({ id: "cz-fill", type: "fill", source: SOURCE, paint: { "fill-opacity": 0 } });
    map.addLayer({ id: "cz-casing", type: "line", source: SOURCE, paint: { "line-width": 4 } });
    map.addLayer({ id: "cz-line", type: "line", source: SOURCE, paint: { "line-width": 1.8 } });
    map.addLayer({
      id: "cz-active",
      type: "line",
      source: SOURCE,
      paint: { "line-width": 4.5 },
      filter: ["==", ["get", "zone_id"], NONE],
    });
    const move = (event: MapMouseEvent) => {
      const hit = map.queryRenderedFeatures(event.point, { layers: ["cz-fill"] })[0];
      setActive(hit ? String(hit.properties?.zone_id) : null);
    };
    map.on("mousemove", move);
    map.on("click", move);
    return () => {
      map.off("mousemove", move);
      map.off("click", move);
      setActive(null);
      // The map may already be gone when the whole atlas unmounts.
      if (map.getSource(SOURCE) as GeoJSONSource | undefined) {
        for (const id of LAYERS) {
          map.removeLayer(id);
        }
        map.removeSource(SOURCE);
      }
    };
  }, [data, map, on]);

  useEffect(() => {
    if (!map || !data || !on) {
      return;
    }
    const colors = COLORS[theme];
    map.setPaintProperty("cz-casing", "line-color", colors.casing);
    map.setPaintProperty("cz-line", "line-color", colors.line);
    map.setPaintProperty("cz-active", "line-color", colors.line);
  }, [data, map, on, theme]);

  useEffect(() => {
    if (map && on && map.getLayer("cz-active")) {
      map.setFilter("cz-active", ["==", ["get", "zone_id"], active ?? NONE]);
    }
  }, [active, map, on]);

  if (!data) {
    return null;
  }
  const chosen = data.zones.features.find((f) => f.properties.zone_id === active)?.properties;
  return (
    <div className="commuting">
      <button type="button" aria-pressed={on} className={on ? "is-active" : ""} onClick={() => setOn(!on)}>
        Commuting zones
      </button>
      {on ? (
        <section className="commuting-card" aria-label="Commuting zones">
          <p>
            <strong>{data.info.zones} modelled zones</strong>, March 2023. They show areas linked by
            daily travel, not flows or commuter numbers.
          </p>
          <p aria-live="polite">
            {chosen ? (
              <>
                <strong>Zone “{chosen.name}”</strong>: about{" "}
                {chosen.population.toLocaleString("en-LK")} people (Meta estimate),{" "}
                {Math.round(chosen.area_km2).toLocaleString("en-LK")} km². Area by district:{" "}
                {sharesText(chosen.districts)}.
              </>
            ) : (
              "Point at or tap a zone."
            )}
          </p>
          <details>
            <summary>Zones and limits</summary>
            <ul className="commuting-list">
              {data.zones.features.map((f) => (
                <li key={f.properties.zone_id}>
                  <button type="button" onClick={() => setActive(f.properties.zone_id)}>
                    {f.properties.name}
                  </button>
                </li>
              ))}
            </ul>
            <ul>
              {data.info.caveats.map((caveat) => (
                <li key={caveat}>{caveat}</li>
              ))}
            </ul>
          </details>
          <p className="commuting-credit">
            {data.info.attribution} · {data.info.licence} · <a href={data.info.url}>source file</a>
          </p>
        </section>
      ) : null}
    </div>
  );
}
