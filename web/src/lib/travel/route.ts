import type { Mode } from "./types";

/** "Not allowed" in the uint16 second arrays. */
export const NO = 65535;
/** Default "no link" node id for uint32 files; uint16 files use 0xffff (see `CellLinks`). */
export const UNREACHABLE = 0xffffffff;

export type Graph = {
  n: number;
  offsets: Uint32Array;
  targets: Uint32Array | Uint16Array;
  car: Uint16Array;
  bus: Uint16Array;
  walk: Uint16Array;
  rail: Uint16Array;
  station: Uint8Array;
};

export type CellLinks = {
  cell: Uint32Array;
  carNode: Uint32Array | Uint16Array;
  carS: Uint16Array;
  walkNode: Uint32Array | Uint16Array;
  walkS: Uint16Array;
  /** Node id meaning "this cell has no link" (the largest value of the node id type). */
  unreachable: number;
};

export type Waits = { bus: number; rail: number };

/** A binary min-heap of (key, id) kept in parallel arrays. */
class Heap {
  private keys: number[] = [];
  private ids: number[] = [];
  get size(): number {
    return this.keys.length;
  }
  push(key: number, id: number): void {
    const keys = this.keys;
    const ids = this.ids;
    let i = keys.length;
    keys.push(key);
    ids.push(id);
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (keys[p] <= key) break;
      keys[i] = keys[p];
      ids[i] = ids[p];
      i = p;
    }
    keys[i] = key;
    ids[i] = id;
  }
  pop(): [number, number] {
    const keys = this.keys;
    const ids = this.ids;
    const topKey = keys[0];
    const topId = ids[0];
    const lastKey = keys.pop() as number;
    const lastId = ids.pop() as number;
    const n = keys.length;
    if (n > 0) {
      let i = 0;
      for (;;) {
        const l = 2 * i + 1;
        if (l >= n) break;
        const r = l + 1;
        const c = r < n && keys[r] < keys[l] ? r : l;
        if (keys[c] >= lastKey) break;
        keys[i] = keys[c];
        ids[i] = ids[c];
        i = c;
      }
      keys[i] = lastKey;
      ids[i] = lastId;
    }
    return [topKey, topId];
  }
}

/** Fastest seconds from `source` to every node using one weight array. */
export function shortestTimes(graph: Graph, weight: Uint16Array, source: number): Float64Array {
  const dist = new Float64Array(graph.n).fill(Infinity);
  dist[source] = 0;
  const heap = new Heap();
  heap.push(0, source);
  const { offsets, targets } = graph;
  while (heap.size) {
    const [d, u] = heap.pop();
    if (d > dist[u]) continue;
    for (let k = offsets[u]; k < offsets[u + 1]; k++) {
      const w = weight[k];
      if (w === NO) continue;
      const v = targets[k];
      const nd = d + w;
      if (nd < dist[v]) {
        dist[v] = nd;
        heap.push(nd, v);
      }
    }
  }
  return dist;
}

/** Nodes where a bus can be boarded: any node with a bus edge. */
export function busNodes(graph: Graph): Uint8Array {
  const out = new Uint8Array(graph.n);
  for (let u = 0; u < graph.n; u++) {
    for (let k = graph.offsets[u]; k < graph.offsets[u + 1]; k++) {
      if (graph.bus[k] !== NO) {
        out[u] = 1;
        break;
      }
    }
  }
  return out;
}

/**
 * Public transport, modelled (no timetables exist, D-052): three layers per node, on foot,
 * on a bus, on a train. Boarding a bus costs `waits.bus` seconds at any bus node, boarding a
 * train costs `waits.rail` at a station, getting off is free. Same algorithm as the pipeline's
 * `dijkstra_transit`.
 */
export function transitTimes(
  graph: Graph,
  source: number,
  waits: Waits,
  hasBus: Uint8Array = busNodes(graph),
): Float64Array {
  const n = graph.n;
  const dist = new Float64Array(3 * n).fill(Infinity);
  dist[source] = 0;
  const heap = new Heap();
  heap.push(0, source);
  const { offsets, targets } = graph;
  const weights = [graph.walk, graph.bus, graph.rail];
  const relax = (state: number, nd: number) => {
    if (nd < dist[state]) {
      dist[state] = nd;
      heap.push(nd, state);
    }
  };
  while (heap.size) {
    const [d, s] = heap.pop();
    if (d > dist[s]) continue;
    const layer = Math.floor(s / n);
    const u = s - layer * n;
    if (layer === 0) {
      if (hasBus[u]) relax(n + u, d + waits.bus);
      if (graph.station[u]) relax(2 * n + u, d + waits.rail);
    } else {
      relax(u, d);
    }
    const weight = weights[layer];
    const base = layer * n;
    for (let k = offsets[u]; k < offsets[u + 1]; k++) {
      const w = weight[k];
      if (w !== NO) relax(base + targets[k], d + w);
    }
  }
  const best = new Float64Array(n);
  for (let u = 0; u < n; u++) {
    best[u] = Math.min(dist[u], dist[n + u], dist[2 * n + u]);
  }
  return best;
}

/** Index of a land cell by its raster cell number, or -1. `cell` is sorted. */
export function findCell(cells: Uint32Array, wanted: number): number {
  let lo = 0;
  let hi = cells.length - 1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    const v = cells[mid];
    if (v === wanted) return mid;
    if (v < wanted) lo = mid + 1;
    else hi = mid - 1;
  }
  return -1;
}

/**
 * Seconds from the land cell `origin` to every land cell. The leg from a cell centre to the
 * graph is the same out and back (an assumption: access legs are treated as symmetric).
 */
export function timesFromCell(
  graph: Graph,
  links: CellLinks,
  origin: number,
  mode: Mode,
  waits: Waits,
  hasBus?: Uint8Array,
): Float32Array {
  const nodes = mode === "car" ? links.carNode : links.walkNode;
  const secs = mode === "car" ? links.carS : links.walkS;
  const out = new Float32Array(nodes.length).fill(Infinity);
  const start = nodes[origin];
  if (start === links.unreachable) return out;
  const nodeTime =
    mode === "car" ? shortestTimes(graph, graph.car, start) : transitTimes(graph, start, waits, hasBus);
  const first = secs[origin];
  for (let i = 0; i < nodes.length; i++) {
    const node = nodes[i];
    if (node !== links.unreachable) out[i] = first + nodeTime[node] + secs[i];
  }
  out[origin] = 0;
  return out;
}
