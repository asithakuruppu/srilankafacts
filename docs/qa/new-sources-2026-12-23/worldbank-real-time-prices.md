# QA report: `worldbank-real-time-prices`


## Checks

- ✅ one row for each market and month: 10,148 rows, 0 repeated

## Notes

- 43 markets, 3 foods with prices (rice_fao, rice_various, wheat_flour), 2007-01 to 2026-08.
- Only 12.2% of 30,444 food-months have a price someone collected. The rest are machine-learning estimates; the two are in separate columns.
- Not markets, left out: Market Average. Markets in no GN division: 0 (positions are rounded to 0.01 degree).
- Prices are in rupees; the unit of each food is in the source's components text, kept with each market.
- Overlaps with wfp-food-prices, which this is built from. Prefer that for observed prices.
