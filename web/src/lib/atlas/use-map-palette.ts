"use client";

import { useEffect, useState } from "react";

import type { MapPalette } from "@/lib/atlas/palettes";

/** The visitor's map colour choice (`data-map-palette` on <html>); blue without one. */
export function useMapPalette(): MapPalette {
  const [palette, setPalette] = useState<MapPalette>("blue");
  useEffect(() => {
    const read = () =>
      setPalette(document.documentElement.dataset.mapPalette === "classic" ? "classic" : "blue");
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
