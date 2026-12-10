/**
 * Browser side of the finest view: a `finest://tileset/indicator/z/x/y` map protocol that reads
 * the PMTiles file holding the tile and colours its class values for that indicator.
 */

import { PMTiles, type RangeResponse, type Source } from "pmtiles";

import { loadTiles } from "@/lib/atlas/data";
import { classPalette, tileFile } from "@/lib/atlas/finest";

const SIZE = 256;

/** Range requests; a host that ignores them sends the whole file, which is kept and sliced. */
class FileSource implements Source {
  private whole: ArrayBuffer | null = null;

  constructor(private url: string) {}

  getKey() {
    return this.url;
  }

  async getBytes(offset: number, length: number): Promise<RangeResponse> {
    if (!this.whole) {
      const response = await fetch(this.url, { headers: { Range: `bytes=${offset}-${offset + length - 1}` } });
      if (!response.ok) {
        throw new Error(`${this.url}: ${response.status}`);
      }
      if (response.status === 206) {
        return { data: await response.arrayBuffer() };
      }
      this.whole = await response.arrayBuffer();
    }
    return { data: this.whole.slice(offset, offset + length) };
  }
}

const archives = new Map<string, PMTiles>();

function archive(url: string): PMTiles {
  let found = archives.get(url);
  if (!found) {
    found = new PMTiles(new FileSource(url));
    archives.set(url, found);
  }
  return found;
}

export async function loadFinestTile(request: { url: string }): Promise<{ data: ImageBitmap }> {
  const [tileset, indicator, z, x, y] = request.url.replace("finest://", "").split("/");
  const index = await loadTiles();
  const set = index.tilesets[tileset];
  const file = set && tileFile(set, Number(z), Number(x), Number(y));
  const tile = file ? await archive(`/release/atlas/tiles/${tileset}/${file}`).getZxy(Number(z), Number(x), Number(y)) : undefined;
  const image = new ImageData(SIZE, SIZE);
  if (tile) {
    // No colour conversion: the grey values are class codes.
    const bitmap = await createImageBitmap(new Blob([tile.data], { type: "image/png" }), {
      colorSpaceConversion: "none",
      premultiplyAlpha: "none",
    });
    const context = new OffscreenCanvas(SIZE, SIZE).getContext("2d", { willReadFrequently: true });
    if (!context) {
      throw new Error("no 2d canvas");
    }
    context.drawImage(bitmap, 0, 0);
    const values = context.getImageData(0, 0, SIZE, SIZE).data;
    const palette = classPalette(set, index.indicators[indicator]?.classes ?? []);
    for (let i = 0; i < values.length; i += 4) {
      image.data.set(palette.subarray(values[i] * 4, values[i] * 4 + 4), i);
    }
  }
  return { data: await createImageBitmap(image) };
}
