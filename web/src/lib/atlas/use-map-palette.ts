"use client";

import { useEffect, useState } from "react";

import type { MapPalette } from "@/lib/atlas/palettes";

/** The visitor's map colour choice (`data-map-palette` on <html>); vivid without one. */
export function useMapPalette(): MapPalette {
  const [palette, setPalette] = useState<MapPalette>("vivid");
  useEffect(() => {
    const read = () => {
      const chosen = document.documentElement.dataset.mapPalette;
      setPalette(chosen === "blue" || chosen === "classic" ? chosen : "vivid");
    };
    read();
    const observer = new MutationObserver(read);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-map-palette"],
    });
    return () => observer.disconnect();
  }, []);
  return palette;
}
