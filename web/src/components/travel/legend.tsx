"use client";

import { formatMinutes, rampCss, type Palette, type Scale } from "@/lib/travel/colors";

/** Bands as labelled swatches, or a gradient bar with hour ticks. Unreached land in grey. */
export default function TravelLegend({
  scale,
  theme,
  palette = "blue",
  nodata,
  title,
}: {
  scale: Scale;
  theme: "light" | "dark";
  palette?: Palette;
  nodata: string;
  title: string;
}) {
  if (scale.banded) {
    const n = scale.edges.length;
    return (
      <figure className="travel-legend" aria-label={title}>
        <figcaption>{title}</figcaption>
        <ul>
          {scale.edges.map((edge, i) => {
            const from = i === 0 ? 0 : scale.edges[i - 1];
            const label = !Number.isFinite(edge)
              ? `${formatMinutes(from)} or more`
              : i === 0
                ? `under ${formatMinutes(edge)}`
                : `${formatMinutes(from)} to ${formatMinutes(edge)}`;
            return (
              <li key={edge}>
                <span className="swatch" style={{ background: rampCss(n === 1 ? 0 : i / (n - 1), theme, palette) }} />
                {label}
              </li>
            );
          })}
          <li>
            <span className="swatch" style={{ background: nodata }} />
            not reached
          </li>
        </ul>
      </figure>
    );
  }
  const stops = Array.from({ length: 11 }, (_, i) => `${rampCss(i / 10, theme, palette)} ${i * 10}%`).join(", ");
  const ticks = scale.edges.filter((_, i, all) => all.length <= 8 || i % Math.ceil(all.length / 8) === 0 || i === all.length - 1);
  return (
    <figure className="travel-legend" aria-label={title}>
      <figcaption>{title}</figcaption>
      <div className="gradient" style={{ background: `linear-gradient(to right, ${stops})` }} />
      <div className="ticks">
        <span style={{ left: "0%" }}>0</span>
        {ticks.map((t) => (
          <span key={t} style={{ left: `${(t / scale.max) * 100}%` }}>
            {formatMinutes(t)}
            {t === scale.max ? "+" : ""}
          </span>
        ))}
      </div>
      <p className="muted">
        <span className="swatch" style={{ background: nodata }} /> not reached
      </p>
    </figure>
  );
}
