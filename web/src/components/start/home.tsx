"use client";

import { useSearchParams } from "next/navigation";
import type { ReactNode } from "react";

/** Any of these in the address opens the atlas; a bare `/` opens the start page. */
const ATLAS_PARAMS = ["view", "place", "lens", "ind", "level", "m", "cmp", "lind"];

export default function Home({ start, atlas }: { start: ReactNode; atlas: ReactNode }) {
  const params = useSearchParams();
  return ATLAS_PARAMS.some((name) => params.has(name)) ? atlas : start;
}
