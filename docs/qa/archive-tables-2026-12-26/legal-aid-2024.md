# QA report: `legal-aid-2024`

- Observations: 3 across 1 places; 1 periods from 2024 to 2024
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ centres add up to the printed totals: printed [34296, 92732, 127028], centres [34296, 92732, 127028]

## Notes

- 85 centres in `centres.parquet`, by name as printed. **Not by district:** people may use a centre in another district.
- Centres are not placed on the map yet: that needs a checked list of locations.
- Rows where first and repeat visits do not add up: none. Numbers missing from the list: none.
