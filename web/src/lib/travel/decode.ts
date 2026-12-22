import type { LayoutEntry } from "./types";

export type Typed = Uint32Array | Int32Array | Uint16Array | Uint8Array;

const CTORS: Record<string, new (buffer: ArrayBuffer, offset: number, length: number) => Typed> = {
  uint32: Uint32Array,
  int32: Int32Array,
  uint16: Uint16Array,
  uint8: Uint8Array,
};

/** Views over a packed little-endian file, one per layout entry (no copying). */
export function unpack(buffer: ArrayBuffer, layout: LayoutEntry[]): Record<string, Typed> {
  const out: Record<string, Typed> = {};
  for (const entry of layout) {
    const Ctor = CTORS[entry.type];
    if (!Ctor) {
      throw new Error(`unknown array type ${entry.type}`);
    }
    out[entry.name] = new Ctor(buffer, entry.offset, entry.length);
  }
  return out;
}
