# QA report: `ntc-transport-statistics`

- Observations: 860 across 10 places; 15 periods from 2010 to 2024
- Without a value (`not_available`): 8
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ roads: 15 years from 2010 read: 15 years
- ✅ vehicles: provinces add up to the total: 9 places; largest gap 0; no odd rows
- ✅ vehicles: types add up in every row: differs in none; 74,410 vehicles

## Notes

- Road length 2013, expressway: 3 of 10 cells printed; the line is not used.
- Road length 2014, expressway: 3 of 10 cells printed; the line is not used.
- Road length 2015, expressway: 3 of 10 cells printed; the line is not used.
- Road length 2016, expressway: 8 of 10 cells printed; the line is not used.
- Road length: 37 of 150 year-province columns do not add up to the printed total within 3 km. A figure is kept only if its column or its row adds up; the rest are not_available.
- Not built: bus depots and fleet by SLTB region (table 5.1), because the regions are not provinces or districts.
