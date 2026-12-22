# Native-resolution map tiles (D-067)

`slf tiles build` turns a held raster snapshot into map tiles. The atlas draws them in its finest view.

| Step | What happens |
|---|---|
| Input | The newest snapshot of each file; each file's sha256 is checked against its record. Raw files are only read. |
| Reproject | EPSG:4326 to web mercator, nearest source pixel, at zoom 14 (about 9.5 m at 7 degrees north). |
| Clip | Pixels outside the country polygon of the geography spine become "no data". |
| Lower zooms | Most common non-empty value of each 2x2 block, repeated. Ties take one of the tied classes. |
| Files | `overview.pmtiles` (zoom 6-11) and region files (zoom 12-14), one per zoom-9 square, each at most 25 MiB. |
| Values | Pixels hold source class codes (0 = no data). Colours are applied in the browser. |

## QA (written to `tileset.json`)
- Sampled tile pixels compared with the source value at the pixel centre.
- Area per class, for comparison with the per-GN roll-ups.

ESA WorldCover 2021, run on 2026-12-11: 11,500 of 11,500 sampled pixels equal the source; tree cover 72.06% of classified area (per-GN roll-up: 72.12%); 51 MB in total, largest file 5.5 MB.

## Other layers (run on 2026-12-11)
`pipeline/slf/tile_layers.py` lists 16 tilesets. Value layers store codes 1-255 over a fixed or measured range (0 = no data), and lower zooms take the mean. Coarse sources have only the overview file. Pixel sizes follow each source (10 m to 1 km); canopy height is averaged from about 1.2 m to about 10 m. National means or shares agree closely with the published figures. Total size about 1 GB; largest file 22.0 MB (canopy height).

The slope, steep-land and canopy layers are derived or averaged, so they have no source pixel check.

## Limits
- For value layers, a pixel zoomed out is the average around it.
- The classes are a model's reading of satellite images, not a survey.
- Zoomed out, a pixel shows the most common class around it, which overstates the dominant class by eye. Use the area figures for totals.
- The country edge follows the spine polygon; coastal pixels can differ from other coastlines.
