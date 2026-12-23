# QA report: `disaster-displacement`

- Observations: 81 across 1 places; 18 periods from 2008 to 2025
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ event years and dates agree: 640 events
- ✅ no event without a figure: 0 blank

## Notes

- 640 events, 2008 to 2025, kept in `events.parquet`. National only: the source gives no district.
- **Not a clean trend in the number of events:** 4 in 2008, 54 in 2025. Small events are recorded more fully in recent years.
- Displacements are movements, not people. One person can be counted twice.
- 3 events end before they start in the source (a wrong year). Their dates are kept as given; the year column is used.
