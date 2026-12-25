# QA report: `climate-projections`

- Observations: 102 across 1 places; 5 periods from 2005 to 2090
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ low, middle and high in order: 102 values

## Notes

- **Projections, not facts.** Never show one scenario alone, or a value without its range.
- Change by 2080 to 2099 against the models' own 1995 to 2014: temperature ssp126 +0.9, ssp245 +1.7, ssp370 +2.4, ssp585 +3.3 degrees; rain ssp126 +6%, ssp245 +10%, ssp370 +12%, ssp585 +17%.
- The country only. The service gave no answer for provinces, and the grid is too coarse (about 25 km) for smaller places.
- `period` is the middle of the twenty years; the full span is in `time_start`, `time_end` and `years`.
