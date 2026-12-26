# QA report: `aqueduct-water-risk`


## Checks

- ✅ covers the island: 66,265 km², expected about 65,600

## Notes

- 74 pieces of river basins in `basins.parquet`, 66,265 km² in all, from layer `baseline_annual`.
- Yearly water stress by area: Medium - High (20-40%) 98%, High (40-80%) 2%, No Data 0%.
- **Too coarse for places.** The world model has only a few basins for the island and does not know village tanks or Mahaweli transfers. Kept as a map layer; no figures by place.
- Future scenarios are in the archive too: held, not built.
