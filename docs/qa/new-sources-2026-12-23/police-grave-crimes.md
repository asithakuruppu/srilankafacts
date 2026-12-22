# QA report: `police-grave-crimes`

- Observations: 3,016 across 52 places; 2 periods from 2022 to 2023
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ 2022: 52 rows read: 52 rows; other widths none; unknown names none
- ✅ 2022: crime types add up in every row: differs in none
- ✅ 2022: divisions add up to the printed total: 37,152 crimes
- ✅ 2023: 52 rows read: 52 rows; other widths none; unknown names none
- ✅ 2023: crime types add up in every row: differs in none
- ✅ 2023: divisions add up to the printed total: 44,969 crimes

## Notes

- 2022: 37,152 grave crimes in 52 divisions and units.
- 2023: 44,969 grave crimes in 52 divisions and units.
- Seven rows are special units (such as CID and Narcotics), not areas; the match file says which.
- Cheating and breach of trust counts cases over Rs 500,000 in 2022 and over Rs 300,000 in 2023, so the two years are not comparable for that type or, strictly, for the total.
- No boundary is held, so nothing is shown on a map or joined to a district.
