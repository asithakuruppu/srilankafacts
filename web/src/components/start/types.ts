export type Chapter = {
  id: string;
  kicker: string;
  /** The large figure, already formatted, if the chapter has one. */
  stat: string | null;
  title: string;
  body: string;
  source: string;
  accent: [string, string];
  sky: string;
  /** Where the camera goes; null shows the whole island. */
  camera: { center: [number, number]; zoom: number } | null;
  look:
    | { kind: "people"; spikes?: boolean }
    | { kind: "half" }
    | { kind: "indicator"; id: string }
    | { kind: "find" };
};
