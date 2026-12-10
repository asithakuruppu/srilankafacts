"use client";

import { useEffect, useMemo, useRef, useState } from "react";

import { distanceBearing, medianSpeed, polar } from "@/lib/travel/cartogram";
import { formatMinutes } from "@/lib/travel/colors";
import { declutter, textWidth } from "@/lib/travel/labels";
import { sample, smooth } from "@/lib/travel/raster";
import { FLAT } from "@/lib/travel/relief";
import type { Raster, Relief } from "@/lib/travel/types";

import type { MapLabel } from "./map-labels";

type Geometry =
  | { type: "Polygon"; coordinates: number[][][] }
  | { type: "MultiPolygon"; coordinates: number[][][][] };
export type Outline = { type: "FeatureCollection"; features: { geometry: Geometry }[] };

/**
 * Distance cartogram on a 2D canvas. Each place keeps its compass bearing from the origin;
 * its distance from the origin shows its modelled travel time (rings every `ringStep` minutes).
 * Cells are drawn as quads from their displaced corners; outlines are displaced vertex by vertex.
 */
export default function CartogramCanvas({
  raster,
  origin,
  outline,
  color,
  nodata,
  ink,
  ringStep,
  fitMinutes,
  densifyDeg,
  smoothCells = 0,
  breakFraction = 0.25,
  outlineSmoothCells,
  outlineAlpha = 0.85,
  labels = [],
  halo,
  radius = "time",
  relief = null,
  label,
}: {
  raster: Raster;
  origin: { lon: number; lat: number };
  outline: Outline | null;
  color: (minutes: number) => string;
  nodata: string;
  ink: string;
  ringStep: number;
  fitMinutes: number;
  densifyDeg: number;
  /** Positions use times averaged over this many cells around each point (colours do not). */
  smoothCells?: number;
  /** Outline segments longer than this share of the radius are not drawn (wrap-arounds). */
  breakFraction?: number;
  /** Smoothing for outline positions only (defaults to `smoothCells`). */
  outlineSmoothCells?: number;
  outlineAlpha?: number;
  /** Place labels, in priority order; overlapping ones are dropped. */
  labels?: MapLabel[];
  /** Halo colour behind label text (the background). */
  halo: string;
  /**
   * "time": distance from the centre is travel time (the cartogram). "distance": it is the true
   * great-circle distance (azimuthal equidistant projection centred on the origin); `ringStep`
   * is then in km and `fitMinutes` is ignored.
   */
  radius?: "time" | "distance";
  /** Shaded relief warped through the same mapping as the times (terrain view), or null. */
  relief?: Relief | null;
  label: string;
}) {
  const wrap = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [size, setSize] = useState({ w: 600, h: 600 });

  useEffect(() => {
    const el = wrap.current;
    if (!el) return;
    const observer = new ResizeObserver(([entry]) => {
      const w = Math.max(280, Math.floor(entry.contentRect.width));
      setSize({ w, h: Math.min(w, Math.max(320, Math.floor(window.innerHeight * 0.7))) });
    });
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  // Corner times (mean of the finite cells around each corner) and positions, in km-equivalents.
  const geometry = useMemo(() => {
    const byDistance = radius === "distance";
    const shaped = smoothCells > 0 && !byDistance ? smooth(raster, smoothCells) : raster;
    const { ncols, nrows, lon0, lat0, step, values } = shaped;
    const centreD: number[] = [];
    const centreT: number[] = [];
    for (let r = 0; r < nrows; r++) {
      for (let c = 0; c < ncols; c++) {
        const v = values[r * ncols + c];
        if (!Number.isFinite(v)) continue;
        centreD.push(distanceBearing(origin.lon, origin.lat, lon0 + (c + 0.5) * step, lat0 + (r + 0.5) * step)[0]);
        centreT.push(v);
      }
    }
    const speed = medianSpeed(centreD, centreT);
    const cw = ncols + 1;
    const cx = new Float32Array(cw * (nrows + 1)).fill(Number.NaN);
    const cy = new Float32Array(cw * (nrows + 1)).fill(Number.NaN);
    for (let r = 0; r <= nrows; r++) {
      for (let c = 0; c <= ncols; c++) {
        let sum = 0;
        let n = 0;
        for (const [rr, cc] of [
          [r - 1, c - 1],
          [r - 1, c],
          [r, c - 1],
          [r, c],
        ]) {
          if (rr < 0 || cc < 0 || rr >= nrows || cc >= ncols) continue;
          const v = values[rr * ncols + cc];
          if (Number.isFinite(v)) {
            sum += v;
            n++;
          }
        }
        if (!n) continue;
        const [d, bearing] = distanceBearing(origin.lon, origin.lat, lon0 + c * step, lat0 + r * step);
        const [x, y] = polar(byDistance ? d : (sum / n) * speed, bearing);
        cx[r * cw + c] = x;
        cy[r * cw + c] = y;
      }
    }
    const lines: [number, number][][] = [];
    const lineShape =
      outlineSmoothCells !== undefined && outlineSmoothCells !== smoothCells ? smooth(raster, outlineSmoothCells) : shaped;
    if (outline) {
      for (const feature of outline.features) {
        const polys = feature.geometry.type === "Polygon" ? [feature.geometry.coordinates] : feature.geometry.coordinates;
        for (const poly of polys) {
          for (const ring of poly) {
            const out: [number, number][] = [];
            for (let i = 0; i < ring.length; i++) {
              const [x1, y1] = ring[i];
              const next = ring[i + 1];
              const parts = next ? Math.max(1, Math.ceil(Math.hypot(next[0] - x1, next[1] - y1) / densifyDeg)) : 1;
              for (let k = 0; k < parts; k++) {
                const lon = next ? x1 + ((next[0] - x1) * k) / parts : x1;
                const lat = next ? y1 + ((next[1] - y1) * k) / parts : y1;
                const [dist, bearing] = distanceBearing(origin.lon, origin.lat, lon, lat);
                const t = sample(lineShape, lon, lat, 2);
                const minutes = Number.isFinite(t) ? t : dist / speed;
                out.push(polar(byDistance ? dist : minutes * speed, bearing));
              }
            }
            lines.push(out);
          }
        }
      }
    }
    const placed = labels.map((l) => {
      const [dist, bearing] = distanceBearing(origin.lon, origin.lat, l.lon, l.lat);
      const t = sample(shaped, l.lon, l.lat, 3);
      const [x, y] = polar(byDistance ? dist : (Number.isFinite(t) ? t : dist / speed) * speed, bearing);
      return { ...l, x, y };
    });
    // Relief samples: each relief pixel on land with a time, moved like the cells around it
    let rx: Float32Array | null = null;
    let ry: Float32Array | null = null;
    let rs: Uint8Array | null = null;
    if (relief) {
      const stride = Math.max(1, Math.ceil(Math.sqrt((relief.ncols * relief.nrows) / 2_500_000)));
      const xs: number[] = [];
      const ys: number[] = [];
      const ss: number[] = [];
      for (let r = 0; r < relief.nrows; r += stride) {
        const lat = relief.lat1 - (r + 0.5) * relief.step;
        const tr = Math.floor((lat - lat0) / step);
        if (tr < 0 || tr >= nrows) continue;
        for (let c = 0; c < relief.ncols; c += stride) {
          const sh = relief.shade[r * relief.ncols + c];
          if (!sh) continue;
          const lon = relief.lon0 + (c + 0.5) * relief.step;
          const tc = Math.floor((lon - lon0) / step);
          if (tc < 0 || tc >= ncols) continue;
          const t = values[tr * ncols + tc];
          if (!Number.isFinite(t)) continue;
          const [dist, bearing] = distanceBearing(origin.lon, origin.lat, lon, lat);
          const [x, y] = polar(byDistance ? dist : t * speed, bearing);
          xs.push(x);
          ys.push(y);
          ss.push(sh);
        }
      }
      rx = Float32Array.from(xs);
      ry = Float32Array.from(ys);
      rs = Uint8Array.from(ss);
    }
    const reliefKm = relief ? relief.step * 111 * Math.max(1, Math.ceil(Math.sqrt((relief.ncols * relief.nrows) / 2_500_000))) : 0;
    return { speed: byDistance ? 1 : speed, cx, cy, cw, lines, placed, rx, ry, rs, reliefKm };
  }, [raster, origin, outline, densifyDeg, smoothCells, outlineSmoothCells, labels, radius, relief]);

  // Fit of the drawn shape (places within `fitMinutes`, and the origin) to the canvas
  const layout = useMemo(() => {
    const { speed, cx, cy } = geometry;
    const HALF_EARTH_KM = 20015;
    const limit = radius === "distance" ? HALF_EARTH_KM : fitMinutes * speed;
    let minX = 0;
    let maxX = 0;
    let minY = 0;
    let maxY = 0;
    for (let i = 0; i < cx.length; i++) {
      const x = cx[i];
      const y = cy[i];
      if (Number.isNaN(x) || Math.hypot(x, y) > limit) continue;
      minX = Math.min(minX, x);
      maxX = Math.max(maxX, x);
      minY = Math.min(minY, y);
      maxY = Math.max(maxY, y);
    }
    const margin = 24;
    const k = Math.min((size.w - 2 * margin - 90) / Math.max(1e-9, maxX - minX), (size.h - 2 * margin) / Math.max(1e-9, maxY - minY));
    const ox = margin + (size.w - 2 * margin - 90 - (maxX - minX) * k) / 2 - minX * k;
    const oy = margin + (size.h - 2 * margin - (maxY - minY) * k) / 2 + maxY * k;
    return { k, ox, oy, limit };
  }, [geometry, size, radius, fitMinutes]);

  // Zoom and pan: screen = t + s × (fitted position). Reset whenever the picture changes.
  const [view, setView] = useState({ s: 1, tx: 0, ty: 0 });
  useEffect(() => {
    setView({ s: 1, tx: 0, ty: 0 }); // eslint-disable-line react-hooks/set-state-in-effect -- a new picture starts unzoomed
  }, [geometry, size]);
  const zoomAt = (factor: number, px: number, py: number) =>
    setView((v) => {
      const s = Math.min(40, Math.max(1, v.s * factor));
      const f = s / v.s;
      if (s === 1) return { s: 1, tx: 0, ty: 0 };
      return { s, tx: px - f * (px - v.tx), ty: py - f * (py - v.ty) };
    });

  // The cells and outlines are slow to draw at fine grids, so they are drawn to an offscreen
  // canvas once per view; while zooming, that picture is stretched until a sharp redraw.
  const base = useRef<{ canvas: HTMLCanvasElement; view: { s: number; tx: number; ty: number } } | null>(null);
  const [sharp, setSharp] = useState(0);
  useEffect(() => {
    base.current = null;
  }, [geometry, size, raster, color, nodata, ink, breakFraction, outlineAlpha, layout]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const dpr = window.devicePixelRatio || 1;
    if (canvas.width !== size.w * dpr || canvas.height !== size.h * dpr) {
      canvas.width = size.w * dpr;
      canvas.height = size.h * dpr;
    }
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const { speed, cx, cy, cw, lines, placed } = geometry;
    const { k, ox, oy, limit } = layout;
    const X = (x: number) => view.tx + view.s * (ox + x * k);
    const Y = (y: number) => view.ty + view.s * (oy - y * k);
    const radiusPx = limit * k * view.s;

    const drawBase = (target: CanvasRenderingContext2D) => {
      target.setTransform(dpr, 0, 0, dpr, 0, 0);
      target.clearRect(0, 0, size.w, size.h);
      const jump = radiusPx * 0.25;
      const lineJump = radiusPx * breakFraction;
      const { ncols, nrows, values } = raster;
      target.lineWidth = 0.6;
      const xs = [0, 0, 0, 0];
      const ys = [0, 0, 0, 0];
      for (let r = 0; r < nrows; r++) {
        for (let c = 0; c < ncols; c++) {
          const v = values[r * ncols + c];
          if (Number.isNaN(v)) continue;
          const ids = [r * cw + c, r * cw + c + 1, (r + 1) * cw + c + 1, (r + 1) * cw + c];
          let bad = false;
          for (let q = 0; q < 4; q++) {
            xs[q] = X(cx[ids[q]]);
            ys[q] = Y(cy[ids[q]]);
            if (Number.isNaN(xs[q]) || Number.isNaN(ys[q])) bad = true;
          }
          if (bad) continue;
          const x0 = Math.min(...xs);
          const x1 = Math.max(...xs);
          const y0 = Math.min(...ys);
          const y1 = Math.max(...ys);
          if (x1 < 0 || y1 < 0 || x0 > size.w || y0 > size.h) continue;
          if (x1 - x0 > jump || y1 - y0 > jump) continue;
          const fill = Number.isFinite(v) ? color(v) : nodata;
          target.fillStyle = fill;
          target.strokeStyle = fill;
          target.beginPath();
          target.moveTo(xs[0], ys[0]);
          for (let i = 1; i < 4; i++) target.lineTo(xs[i], ys[i]);
          target.closePath();
          target.fill();
          target.stroke();
        }
      }
      // Terrain: shadows and highlights splatted over the cells at each relief sample's place
      const { rx, ry, rs, reliefKm } = geometry;
      if (rx && ry && rs && rx.length) {
        const W = Math.round(size.w * dpr);
        const H = Math.round(size.h * dpr);
        const img = new ImageData(W, H);
        const d = img.data;
        const sz = Math.max(1, Math.min(8, Math.ceil(reliefKm * k * view.s * dpr)));
        for (let i = 0; i < rx.length; i++) {
          const px = Math.floor(X(rx[i]) * dpr);
          const py = Math.floor(Y(ry[i]) * dpr);
          if (px < -sz || py < -sz || px >= W || py >= H) continue;
          const sh = rs[i];
          const dark = sh < FLAT;
          const a = dark ? ((FLAT - sh) / FLAT) * 230 : ((sh - FLAT) / (255 - FLAT)) * 150;
          const v = dark ? 0 : 255;
          for (let yy = py; yy < py + sz; yy++) {
            if (yy < 0 || yy >= H) continue;
            for (let xx = px; xx < px + sz; xx++) {
              if (xx < 0 || xx >= W) continue;
              const o = (yy * W + xx) * 4;
              d[o] = v;
              d[o + 1] = v;
              d[o + 2] = v;
              d[o + 3] = a;
            }
          }
        }
        const layer = document.createElement("canvas");
        layer.width = W;
        layer.height = H;
        layer.getContext("2d")?.putImageData(img, 0, 0);
        target.setTransform(1, 0, 0, 1, 0, 0);
        target.drawImage(layer, 0, 0);
        target.setTransform(dpr, 0, 0, dpr, 0, 0);
      }
      target.strokeStyle = ink;
      target.globalAlpha = outlineAlpha;
      target.lineWidth = 0.9;
      for (const line of lines) {
        target.beginPath();
        let pen = false;
        let last: [number, number] | null = null;
        for (const [x, y] of line) {
          const px = X(x);
          const py = Y(y);
          if (pen && last && Math.hypot(px - last[0], py - last[1]) < lineJump) target.lineTo(px, py);
          else target.moveTo(px, py);
          pen = true;
          last = [px, py];
        }
        target.stroke();
      }
      target.globalAlpha = 1;
    };

    // Base picture: sharp if drawn for this view, else the last one stretched, and a sharp redraw soon
    let timer: ReturnType<typeof setTimeout> | undefined;
    const cached = base.current;
    const same = cached && cached.view.s === view.s && cached.view.tx === view.tx && cached.view.ty === view.ty;
    if (!cached) {
      const off = document.createElement("canvas");
      off.width = canvas.width;
      off.height = canvas.height;
      const octx = off.getContext("2d");
      if (!octx) return;
      drawBase(octx);
      base.current = { canvas: off, view };
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const b = base.current;
    if (!b) return;
    if (!cached || same) {
      ctx.drawImage(b.canvas, 0, 0);
    } else {
      const f = view.s / b.view.s;
      ctx.setTransform(f, 0, 0, f, dpr * (view.tx - f * b.view.tx), dpr * (view.ty - f * b.view.ty));
      ctx.drawImage(b.canvas, 0, 0);
      timer = setTimeout(() => {
        base.current = null;
        setSharp((n) => n + 1);
      }, 180);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    // Rings
    const ox1 = X(0);
    const oy1 = Y(0);
    ctx.strokeStyle = ink;
    ctx.globalAlpha = 0.8;
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 4]);
    ctx.font = "11px system-ui, sans-serif";
    ctx.fillStyle = ink;
    ctx.textAlign = "center";
    ctx.textBaseline = "alphabetic";
    const span = radius === "distance" ? limit : fitMinutes;
    const every = Math.max(1, Math.ceil(span / ringStep / (8 * view.s)));
    for (let m = ringStep * every; m <= span + 1e-6; m += ringStep * every) {
      const rr = m * speed * k * view.s;
      ctx.beginPath();
      ctx.arc(ox1, oy1, rr, 0, Math.PI * 2);
      ctx.stroke();
      ctx.fillText(radius === "distance" ? `${m.toLocaleString("en")} km` : formatMinutes(m), ox1, oy1 - rr - 3);
    }
    ctx.setLineDash([]);
    ctx.globalAlpha = 1;
    // Place labels (name and time), decluttered in priority order; more show as you zoom in
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    const onScreen = placed.filter((l) => {
      const px = X(l.x);
      const py = Y(l.y);
      return px >= 0 && py >= 0 && px <= size.w && py <= size.h;
    });
    const boxes = onScreen.map((l) => {
      const w = textWidth(`${l.name} ${l.detail}`, 11) + 8;
      return { x: X(l.x) - 3, y: Y(l.y) - 7, w, h: 14 };
    });
    const show = declutter(boxes);
    onScreen.forEach((l, i) => {
      if (!show[i]) return;
      const px = X(l.x);
      const py = Y(l.y);
      ctx.beginPath();
      ctx.arc(px, py, l.highlight ? 4.5 : 2.5, 0, Math.PI * 2);
      ctx.fillStyle = l.highlight ? "#f2b400" : ink;
      ctx.fill();
      const text = `${l.name} ${l.detail}`;
      ctx.font = `${l.strong ? "600 " : ""}11px system-ui, sans-serif`;
      ctx.lineWidth = 3;
      ctx.strokeStyle = halo;
      ctx.strokeText(text, px + 5, py);
      ctx.fillStyle = ink;
      ctx.fillText(text, px + 5, py);
    });
    ctx.beginPath();
    ctx.arc(ox1, oy1, 5, 0, Math.PI * 2);
    ctx.fillStyle = "#f2b400";
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = ink;
    ctx.stroke();
    return () => clearTimeout(timer);
  }, [geometry, layout, size, raster, color, nodata, ink, ringStep, fitMinutes, breakFraction, halo, outlineAlpha, radius, view, sharp]);

  // Wheel and pinch zoom, drag to pan, double-click to reset
  const drag = useRef<{ x: number; y: number; id: number } | null>(null);
  const pointers = useRef(new Map<number, { x: number; y: number }>());
  const pinch = useRef<number | null>(null);
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const rect = canvas.getBoundingClientRect();
      zoomAt(Math.exp(-e.deltaY * 0.0015), e.clientX - rect.left, e.clientY - rect.top);
    };
    canvas.addEventListener("wheel", onWheel, { passive: false });
    return () => canvas.removeEventListener("wheel", onWheel);
  }, []);

  return (
    <div ref={wrap} className="travel-cartogram">
      <div className="travel-cartogram-stage">
        <canvas
          ref={canvasRef}
          style={{ width: size.w, height: size.h, touchAction: "none", cursor: view.s > 1 ? "grab" : "zoom-in" }}
          role="img"
          aria-label={label}
          onPointerDown={(e) => {
            const rect = e.currentTarget.getBoundingClientRect();
            pointers.current.set(e.pointerId, { x: e.clientX - rect.left, y: e.clientY - rect.top });
            e.currentTarget.setPointerCapture(e.pointerId);
            drag.current = { x: e.clientX, y: e.clientY, id: e.pointerId };
            pinch.current = null;
          }}
          onPointerMove={(e) => {
            const rect = e.currentTarget.getBoundingClientRect();
            if (!pointers.current.has(e.pointerId)) return;
            pointers.current.set(e.pointerId, { x: e.clientX - rect.left, y: e.clientY - rect.top });
            if (pointers.current.size === 2) {
              const [a, b] = [...pointers.current.values()];
              const d = Math.hypot(a.x - b.x, a.y - b.y);
              if (pinch.current) zoomAt(d / pinch.current, (a.x + b.x) / 2, (a.y + b.y) / 2);
              pinch.current = d;
              return;
            }
            const d0 = drag.current;
            if (!d0 || d0.id !== e.pointerId) return;
            const dx = e.clientX - d0.x;
            const dy = e.clientY - d0.y;
            drag.current = { x: e.clientX, y: e.clientY, id: e.pointerId };
            setView((v) => (v.s === 1 ? v : { ...v, tx: v.tx + dx, ty: v.ty + dy }));
          }}
          onPointerUp={(e) => {
            pointers.current.delete(e.pointerId);
            drag.current = null;
            pinch.current = null;
          }}
          onPointerCancel={(e) => {
            pointers.current.delete(e.pointerId);
            drag.current = null;
            pinch.current = null;
          }}
          onDoubleClick={() => setView({ s: 1, tx: 0, ty: 0 })}
        />
        <div className="travel-zoom" role="group" aria-label="Zoom">
          <button type="button" aria-label="Zoom in" onClick={() => zoomAt(1.6, size.w / 2, size.h / 2)}>
            +
          </button>
          <button type="button" aria-label="Zoom out" onClick={() => zoomAt(1 / 1.6, size.w / 2, size.h / 2)}>
            −
          </button>
          <button type="button" aria-label="Reset zoom" onClick={() => setView({ s: 1, tx: 0, ty: 0 })} disabled={view.s === 1}>
            ⟲
          </button>
        </div>
      </div>
      <p className="travel-note">
        {radius === "distance"
          ? `True distance from the centre (azimuthal equidistant projection), coloured by modelled travel time. Rings every ${(ringStep * Math.max(1, Math.ceil(20015 / ringStep / 8))).toLocaleString("en")} km.`
          : `Travel-time cartogram: distance from the centre is modelled travel time, not kilometres, and every ring is an isochrone. Direction is kept. Rings every ${formatMinutes(ringStep * Math.max(1, Math.ceil(fitMinutes / ringStep / 8)))}.`}{" "}
        Scroll, pinch or use the buttons to zoom; drag to move; double-click to reset.
      </p>
    </div>
  );
}
