"use client";

import "maplibre-gl/dist/maplibre-gl.css";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import type { Map as MapLibreMap } from "maplibre-gl";

import type { Chapter } from "@/components/start/types";
import { loadLevelValues } from "@/lib/atlas/data";
import { sequentialColors } from "@/lib/atlas/palettes";
import { colorsByGn } from "@/lib/dots/colors";
import { loadDotIndex, loadDotPart, ORIGIN, type DotIndex } from "@/lib/dots/data";
import { createDotLayer, type DotLayer, type DotLook } from "@/lib/dots/layer";
import { formatValue } from "@/lib/format";

export type CardIndicator = { id: string; name: string; unit: string; decimals: number };

const ISLAND: [[number, number], [number, number]] = [
  [79.5, 5.92],
  [81.9, 9.84],
];
const PEOPLE: DotLook = { theme: "dark", spikes: false, byGn: null, missing: "grey" };

/** The people class above which cells together hold half of the people. */
function halfClass(values: Uint8Array, valueMax: number): number {
  const people = (v: number) => Math.expm1((v / 255) * Math.log1p(valueMax));
  let total = 0;
  for (const v of values) total += people(v);
  // Values arrive least crowded first.
  let seen = 0;
  for (let i = values.length - 1; i >= 0; i -= 1) {
    seen += people(values[i]);
    if (seen >= total / 2) return values[i];
  }
  return 1;
}

async function indicatorColors(index: DotIndex, id: string): Promise<DotLook["byGn"]> {
  const values = await loadLevelValues(id, "gn");
  const sorted = [...values.values()].sort((a, b) => a - b);
  const breaks = [0.2, 0.4, 0.6, 0.8].map((q) => sorted[Math.floor(q * (sorted.length - 1))]);
  const ramp = sequentialColors("vivid", "dark", id);
  const colors = new Map(
    [...values].map(([gn, value]) => [gn, ramp[breaks.filter((b) => value >= b).length]]),
  );
  return colorsByGn(index.gn.id, index.gn.ds, colors);
}

export default function StartPage({
  chapters,
  cards,
  districts,
}: {
  chapters: Chapter[];
  cards: CardIndicator[];
  districts: Record<string, string>;
}) {
  const container = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const layerRef = useRef<DotLayer | null>(null);
  const indexRef = useRef<DotIndex | null>(null);
  const [ready, setReady] = useState(false);
  const [active, setActive] = useState(0);
  const [query, setQuery] = useState("");
  const [picked, setPicked] = useState<number | null>(null);
  const [values, setValues] = useState<Map<string, number | undefined> | null>(null);
  const [names, setNames] = useState<DotIndex["gn"] | null>(null);
  const root = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function start() {
      const index = await loadDotIndex();
      const probe = document.createElement("canvas");
      if (!index || cancelled || !container.current || !probe.getContext("webgl2")) return;
      const { Map: MapLibrary, setWorkerUrl } = await import("maplibre-gl");
      setWorkerUrl("/release/maplibre-gl-worker.mjs");
      if (cancelled || !container.current) return;
      const map = new MapLibrary({
        container: container.current,
        // No tiles and no background: the page's own sky shows through.
        style: { version: 8, sources: {}, layers: [] },
        center: [80.7, 7.9],
        zoom: 6.6,
        interactive: false,
        attributionControl: false,
      });
      map.getCanvas().tabIndex = -1;
      mapRef.current = map;
      map.on("load", () => {
        if (cancelled) return;
        const layer = createDotLayer(index, PEOPLE);
        map.addLayer(layer);
        layerRef.current = layer;
        indexRef.current = index;
        setNames(index.gn);
        setReady(true);
      });
    }
    void start();
    return () => {
      cancelled = true;
      layerRef.current = null;
      mapRef.current?.remove();
      mapRef.current = null;
    };
  }, []);

  // The chapter in the middle of the screen drives the map.
  useEffect(() => {
    if (!window.IntersectionObserver) return;
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            setActive(Number((entry.target as HTMLElement).dataset.chapter));
          }
        }
      },
      { rootMargin: "-45% 0px -45% 0px" },
    );
    root.current?.querySelectorAll("[data-chapter]").forEach((node) => observer.observe(node));
    return () => observer.disconnect();
  }, []);

  const move = useCallback((camera: Chapter["camera"], spikes: boolean) => {
    const map = mapRef.current;
    if (!map) return;
    const { clientWidth: width, clientHeight: height } = map.getContainer();
    const narrow = width < 900;
    // At the top of the page the header pushes part of the map below the screen.
    const hidden = Math.max(0, Math.round(map.getContainer().getBoundingClientRect().bottom - window.innerHeight));
    const padding = narrow
      ? { top: 8, left: 8, right: 8, bottom: Math.round(height * 0.44) }
      : { top: 24, left: Math.round(width * 0.42), right: 24, bottom: 24 + hidden };
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    // Keep the subject clear of the text: beside it on a wide screen, above it on a narrow one.
    const offset: [number, number] = [
      (padding.left - padding.right) / 2,
      (padding.top - padding.bottom) / 2,
    ];
    const whole = map.cameraForBounds(ISLAND, { padding });
    map.easeTo({
      ...(camera
        ? { center: camera.center, zoom: camera.zoom - (narrow ? (spikes ? 1.5 : 0.8) : 0), offset }
        : { center: whole?.center ?? [80.7, 7.88], zoom: whole?.zoom ?? 6.6 }),
      pitch: spikes ? 55 : 0,
      duration: still ? 0 : 1600,
    });
  }, []);

  useEffect(() => {
    const index = indexRef.current;
    const chapter = chapters[active];
    if (!ready || !index || !chapter) return;
    let cancelled = false;
    const { look } = chapter;
    const set = (next: DotLook) => {
      if (!cancelled) layerRef.current?.setLook(next);
    };
    if (look.kind === "find" && picked !== null) {
      return;
    }
    move(chapter.camera, look.kind === "people" && Boolean(look.spikes));
    if (look.kind === "indicator") {
      void indicatorColors(index, look.id).then((byGn) => set({ ...PEOPLE, byGn }));
    } else if (look.kind === "half") {
      void loadDotPart("overview.bin", index.box).then((part) =>
        set({ ...PEOPLE, spotlight: { minClass: halfClass(part.value, 10000) } }),
      );
    } else {
      set({ ...PEOPLE, spikes: look.kind === "people" && Boolean(look.spikes) });
    }
    return () => {
      cancelled = true;
    };
  }, [active, chapters, move, picked, ready]);

  async function pick(gn: number) {
    const index = indexRef.current;
    if (!index) return;
    setPicked(gn);
    setQuery("");
    const id = index.gn.id[gn];
    const loaded = await Promise.all(
      cards.map((card) => loadLevelValues(card.id, "gn").then((m) => [card.id, m.get(id)] as const)),
    );
    setValues(new Map(loaded));
    const part = await loadDotPart(`d/${id.slice(0, 4)}.bin`, index.box);
    let [x, y, n] = [0, 0, 0];
    for (let i = 0; i < part.n; i += 1) {
      if (part.gn[i] === gn) {
        x += part.position[2 * i];
        y += part.position[2 * i + 1];
        n += 1;
      }
    }
    if (!n) return;
    const mx = x / n + ORIGIN[0];
    const my = y / n + ORIGIN[1];
    const lon = mx * 360 - 180;
    const lat = (Math.atan(Math.sinh(Math.PI * (1 - 2 * my))) * 180) / Math.PI;
    layerRef.current?.setLook({ ...PEOPLE, spotlight: { gn } });
    move({ center: [lon, lat], zoom: 13 }, false);
  }

  const typed = query.trim().toLowerCase();
  const hits =
    names && typed.length > 1
      ? names.name
          .map((name, i) => [name, i] as const)
          .filter(([name]) => name?.toLowerCase().startsWith(typed))
          .slice(0, 6)
      : [];

  const chapter = chapters[active] ?? chapters[0];
  return (
    <div className="start" ref={root}>
      <div className="start-stage" style={{ "--sky": chapter.sky } as React.CSSProperties}>
        <div className="start-map" ref={container} aria-hidden="true" />
      </div>
      <div className="start-story">
        {chapters.map((item, i) => (
          <section
            key={item.id}
            id={`start-${item.id}`}
            data-chapter={i}
            className={`start-chapter${i === active ? " is-active" : ""}`}
            style={{ "--a": item.accent[0], "--b": item.accent[1] } as React.CSSProperties}
          >
            <div>
              <p className="start-kicker">{item.kicker}</p>
              {i === 0 ? <h1>{item.title}</h1> : null}
              {item.stat ? <p className="start-stat">{item.stat}</p> : null}
              {i > 0 ? <h2>{item.title}</h2> : null}
              <p className="start-body">{item.body}</p>
              {item.look.kind === "half" ? (
                <p className="start-source">Gold: the most crowded cells. Violet: everywhere else.</p>
              ) : null}
              {i === 0 ? (
                <p className="start-actions">
                  <Link className="start-cta" href="/?view=map">
                    Explore the map
                  </Link>
                  <a href="#start-find">Find your place</a>
                </p>
              ) : null}
              {item.look.kind === "find" ? (
                <div className="start-find">
                  <input
                    type="search"
                    value={query}
                    onChange={(event) => setQuery(event.target.value)}
                    placeholder="Type a GN division name"
                    aria-label="Find a Grama Niladhari division"
                  />
                  <ul>
                    {hits.map(([name, gn]) => (
                      <li key={names!.id[gn]}>
                        <button type="button" onClick={() => void pick(gn)}>
                          {name} <small>{districts[names!.id[gn].slice(0, 4)]}</small>
                        </button>
                      </li>
                    ))}
                  </ul>
                  {picked !== null && names ? (
                    <div className="start-card" role="status">
                      <p>{names.name[picked]} GN division</p>
                      <strong>
                        {names.people[picked] === null
                          ? "No 2024 figure"
                          : `${names.people[picked]!.toLocaleString("en")} people`}
                      </strong>
                      <dl>
                        {cards.map((card) => (
                          <div key={card.id}>
                            <dt>{card.name}</dt>
                            <dd>{formatValue(values?.get(card.id) ?? null, card.unit, card.decimals)}</dd>
                          </div>
                        ))}
                      </dl>
                      <Link href={`/place/${names.id[picked]}`}>Every number about this place</Link>
                    </div>
                  ) : null}
                </div>
              ) : null}
              <p className="start-source">{item.source}</p>
            </div>
          </section>
        ))}
        <section className="start-doors">
          <h2>Where next?</h2>
          <ul>
            {DOORS.map(([href, title, note, colors]) => (
              <li key={href}>
                <Link href={href} style={{ background: `linear-gradient(135deg, ${colors})` }}>
                  <b>{title}</b>
                  <span>{note}</span>
                </Link>
              </li>
            ))}
          </ul>
          <p className="start-source">
            Dots are modelled, not houses. Population pattern: WorldPop 2025 (CC BY 4.0). Totals:
            Department of Census and Statistics, Census 2024, non-commercial use.
          </p>
        </section>
      </div>
    </div>
  );
}

const DOORS = [
  ["/?view=map", "Explore the map", "Every topic, down to GN divisions", "#e0486b, #f79a1e"],
  ["/elections", "Elections", "How each area voted", "#5b21d6, #d6247f"],
  ["/travel", "Travel time", "How far is it, really?", "#1446c4, #118f96"],
  ["/?view=map&lens=landscape", "Landscape", "Trees, crops and built land", "#0f7a54, #5a9418"],
  ["/explore", "Tables", "Every indicator and level", "#a8560c, #b88408"],
  ["/data", "Get the data", "Downloads and API", "#3a3c66, #5a57b4"],
] as const;
