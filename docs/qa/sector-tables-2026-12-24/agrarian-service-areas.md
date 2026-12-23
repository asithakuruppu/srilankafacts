# QA report: `agrarian-service-areas`


## Checks

- ✅ 565 areas: 565
- ✅ every area has a name: 0 blank
- ✅ 95% of GN divisions lie almost wholly in one area: 100.0%

## Notes

- 565 areas in 25 districts, in `areas.parquet`. Ids (`LK-ASC-...`) come from the layer's row number, because the source's own numbers repeat: ['24/20'].
- `gn_overlap.parquet` gives the share of each GN division in each area. 14,040 of 14,043 divisions lie at least 95% inside one area; 0 touch none.
- Who published the layer and on what terms is not known. It looks like the Department of Agrarian Development. Not an official crosswalk, and not in `catalog/geographies/relations/`.
- Outlines are simplified to about 10 m by the server, because the full layer could not be fetched whole.
