# QA report: `fao-eve-flood-exposure`

- Observations: 22,325 across 25 places; 47 periods from 2025-08-21 to 2026-12-01
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ every row has a spine district code: 25 districts, 0 rows dropped
- ✅ each district appears once in every period: 1175 rows
- ✅ seasonal and exceptional area add up: largest gap 0.10 km²

## Notes

- 47 ten-day periods, 2025-08-21 to 2026-12-10.
- Most exceptional flooding: 2,784 km² in the ten days from 2025-12-01.
- Cloud hid more than half the district in 9 of 1175 district-periods.
- District names spelled differently from the spine (codes are used, not names): none.
- People and animals are modelled from population maps. They are not counts of anyone affected.
