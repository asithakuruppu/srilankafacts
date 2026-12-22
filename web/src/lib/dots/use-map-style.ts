"use client";

import { useEffect, useState } from "react";

/** How every map is drawn: population dots, the same dots raised into peaks, or filled areas. */
export type MapStyle = "dots" | "3d" | "areas";
export const MAP_STYLE_KEY = "slf-map-style";

const read = (): MapStyle => {
  const value = document.documentElement.dataset.mapStyle;
  return value === "3d" || value === "areas" ? value : "dots";
};

export function setMapStyle(style: MapStyle) {
  document.documentElement.dataset.mapStyle = style;
  try {
    window.localStorage.setItem(MAP_STYLE_KEY, style);
  } catch {
    // Storage can be unavailable (private windows); the switch still works for this page.
  }
}

export function useMapStyle(): MapStyle {
  const [style, setStyle] = useState<MapStyle>("dots");
  useEffect(() => {
    const update = () => setStyle(read());
    update();
    const observer = new MutationObserver(update);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-map-style"],
    });
    return () => observer.disconnect();
  }, []);
  return style;
}
