"use client";

import { MAP_PALETTE_KEY } from "@/lib/atlas/palettes";
import { useMapPalette } from "@/lib/atlas/use-map-palette";

const PALETTES = {
  vivid: { name: "vivid", swatches: ["#ffd86f", "#ff5f8f", "#8a4fff", "#20c5c0"] },
  blue: { name: "blue", swatches: ["#b7c4f1", "#7f93e0", "#3f5cc6", "#152c85"] },
  classic: { name: "classic", swatches: ["#1a9641", "#fecc5c", "#f03b20", "#7a0177"] },
} as const;
const NEXT = { vivid: "blue", blue: "classic", classic: "vivid" } as const;

/** Vivid / blue / classic map colours, for every map on the site, kept in localStorage. */
export default function MapPaletteToggle() {
  const palette = useMapPalette();

  function toggle() {
    const next = NEXT[palette];
    document.documentElement.dataset.mapPalette = next;
    try {
      window.localStorage.setItem(MAP_PALETTE_KEY, next);
    } catch {
      // Storage can be unavailable (private windows); the switch still works for this page.
    }
  }

  const label = `Use ${PALETTES[NEXT[palette]].name} map colours`;
  const { swatches } = PALETTES[palette];

  return (
    <button
      type="button"
      className="theme-toggle"
      onClick={toggle}
      aria-label={label}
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
