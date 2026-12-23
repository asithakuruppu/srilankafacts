"use client";

import { useEffect, useState, useSyncExternalStore } from "react";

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

/** What sits behind the dots once zoomed in: the area borders, or nothing but black. */
export type Backdrop = "borders" | "black";
const BACKDROP_KEY = "slf-dot-backdrop";
const BACKDROP_EVENT = "slf-dot-backdrop";
let backdrop: Backdrop | null = null;

const readBackdrop = (): Backdrop => {
  if (backdrop === null) {
    backdrop = "borders";
    try {
      backdrop = window.localStorage.getItem(BACKDROP_KEY) === "black" ? "black" : "borders";
    } catch {
      // Storage can be unavailable; the default applies.
    }
  }
  return backdrop;
};

export function setBackdrop(value: Backdrop) {
  backdrop = value;
  try {
    window.localStorage.setItem(BACKDROP_KEY, value);
  } catch {
    // The switch still works for this page.
  }
  window.dispatchEvent(new Event(BACKDROP_EVENT));
}

export function useBackdrop(): Backdrop {
  return useSyncExternalStore(
    (notify) => {
      window.addEventListener(BACKDROP_EVENT, notify);
      return () => window.removeEventListener(BACKDROP_EVENT, notify);
    },
    readBackdrop,
    () => "borders",
  );
}
