import type { Map as MapLibreMap, Marker } from "maplibre-gl";

import { declutter, textWidth } from "@/lib/travel/labels";

export type MapLabel = {
  lon: number;
  lat: number;
  name: string;
  detail: string;
  strong: boolean;
  /** Drawn in the accent style (the farthest place). */
  highlight?: boolean;
};

/**
 * Place labels as HTML markers (the map style has no font server, by design: no third-party
 * requests beyond the chosen basemap). Labels are kept in priority order and hidden where they
 * would overlap, after every move.
 */
export class LabelLayer {
  private markers: { marker: Marker; el: HTMLDivElement; label: MapLabel }[] = [];
  private readonly onMove = () => this.layout();

  constructor(
    private readonly map: MapLibreMap,
    private readonly MarkerClass: typeof Marker,
  ) {
    map.on("moveend", this.onMove);
  }

  set(labels: MapLabel[]): void {
    this.clear();
    for (const label of labels) {
      const el = document.createElement("div");
      el.className = `travel-label${label.strong ? " is-strong" : ""}${label.highlight ? " is-highlight" : ""}`;
      const dot = document.createElement("span");
      dot.className = "dot";
      const name = document.createElement("span");
      name.className = "name";
      name.textContent = label.name;
      const detail = document.createElement("span");
      detail.className = "time";
      detail.textContent = label.detail;
      el.append(dot, name, detail);
      const marker = new this.MarkerClass({ element: el, anchor: "left", offset: [-4, 0] })
        .setLngLat([label.lon, label.lat])
        .addTo(this.map);
      this.markers.push({ marker, el, label });
    }
    this.layout();
  }

  layout(): void {
    const boxes = this.markers.map(({ label }) => {
      const p = this.map.project([label.lon, label.lat]);
      const w = textWidth(`${label.name} ${label.detail}`, 12) + 12;
      return { x: p.x - 4, y: p.y - 8, w, h: 16 };
    });
    const show = declutter(boxes);
    this.markers.forEach(({ el }, i) => {
      el.style.visibility = show[i] ? "visible" : "hidden";
    });
  }

  clear(): void {
    for (const { marker } of this.markers) marker.remove();
    this.markers = [];
  }

  destroy(): void {
    this.clear();
    this.map.off("moveend", this.onMove);
  }
}
