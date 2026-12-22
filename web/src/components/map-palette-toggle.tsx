"use client";

import { MAP_PALETTE_KEY } from "@/lib/atlas/palettes";
import { useMapPalette } from "@/lib/atlas/use-map-palette";

/** Blue / classic map colours, for every map on the site. The choice is kept in localStorage. */
export default function MapPaletteToggle() {
  const palette = useMapPalette();
  const classic = palette === "classic";

  function toggle() {
    const next = classic ? "blue" : "classic";
    document.documentElement.dataset.mapPalette = next;
    try {
      window.localStorage.setItem(MAP_PALETTE_KEY, next);
    } catch {
      // Storage can be unavailable (private windows); the switch still works for this page.
    }
  }

  const label = classic ? "Use blue map colours" : "Use classic map colours";
  const swatches = classic
    ? ["#1a9641", "#fecc5c", "#f03b20", "#7a0177"]
    : ["#b7c4f1", "#7f93e0", "#3f5cc6", "#152c85"];

  return (
    <button
      type="button"
      className="theme-toggle"
      onClick={toggle}
      aria-label={label}
      aria-pressed={classic}
      title={label}
    >
      <svg viewBox="0 0 16 16" aria-hidden="true">
        {swatches.map((fill, i) => (
          <rect key={i} x={i % 2 ? 8.5 : 1.5} y={i > 1 ? 8.5 : 1.5} width="6" height="6" fill={fill} />
        ))}
      </svg>
    </button>
  );
}
