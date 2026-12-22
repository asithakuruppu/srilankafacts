import fs from "node:fs";
import path from "node:path";

import type { Metadata } from "next";

import TravelExplorer from "@/components/travel/travel-explorer";
import TravelSources from "@/components/travel/travel-sources";
import type { TravelMeta } from "@/lib/travel/types";

import "../atlas.css";

export const metadata: Metadata = {
  title: "Travel time",
  description:
    "How long it takes to get anywhere in Sri Lanka by car or public transport, and anywhere in the world from Colombo. Modelled from open data, with every source cited.",
  alternates: { canonical: "/travel" },
};

function readMeta(): TravelMeta | null {
  const file = path.resolve(process.cwd(), "public/release/travel/travel.json");
  if (!fs.existsSync(file)) return null;
  return JSON.parse(fs.readFileSync(file, "utf8")) as TravelMeta;
}

export default function TravelPage() {
  const meta = readMeta();
  return (
    <section className="shell travel-page">
      <p className="eyebrow">Travel time</p>
      <h1>How long does it take to get there?</h1>
      <p className="lede">
        Pick a place in Sri Lanka and see how far you can get by car or by public transport, in steps of minutes and hours.
        The world map shows the fastest trip from Colombo to anywhere, flying where that is quicker. Switch either map to a
        distance cartogram, where distance shows time instead of kilometres.
      </p>
      {meta ? (
        <>
          <TravelExplorer meta={meta} />
          <TravelSources meta={meta} />
        </>
      ) : (
        <p className="muted">
          This build has no travel-time files. They come from <code>slf travel-time build</code> (see the methods page).
        </p>
      )}
    </section>
  );
}
