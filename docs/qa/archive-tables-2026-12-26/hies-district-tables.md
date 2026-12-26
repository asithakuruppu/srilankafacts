# QA report: `hies-district-tables`

- Observations: 1,042 across 23 places; 3 periods from 1990 to 2009
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ hies-1990-91.pdf p. 33: spending = food + other: 16 rows agree
- ✅ hies-1995-96.pdf p. 33: spending = food + other: 18 rows agree
- ✅ hies-2009-10.pdf p. 39: spending = food + other: 23 rows agree
- ✅ hies-2009-10.pdf p. 104: shares add up to 100: 23 rows, off: none
- ✅ hies-2009-10.pdf p. 111: shares add up to 100: 23 rows, off: none
- ✅ hies-2009-10.pdf p. 114: shares add up to 100: 23 rows, off: none
- ✅ hies-2009-10.pdf p. 116: shares add up to 100: 23 rows, off: none
- ✅ hies-2009-10.pdf p. 117: shares add up to 100: 23 rows, off: none
- ✅ the middle income is below the average everywhere: 58 pairs
- ✅ 2009/10 poverty: the report names Batticaloa 20.3 highest and Vavuniya 2.3 lowest: LK51 20.3, LK43 2.3

## Notes

- **Rupees are not adjusted for prices.** Mean household income in the country: 1990/91 Rs. 3,549, 1995/96 Rs. 6,476, 2009/10 Rs. 36,451.
- **1990/91 and 1995/96 cover 17 districts**, without the north and east; 2009/10 covers 22, without Mannar, Mullaitivu and Kilinochchi. The country figure means something different each time.
- `period` is the first year of the survey (1990, 1995, 2009); `time_start` and `time_end` cover both calendar years.
- Rows that could not be read from the old scans: hies-1990-91.pdf p. 28: 17 of 18 rows (LK91 not readable); hies-1990-91.pdf p. 33: 16 of 18 rows (LK12, LK91 not readable).
- Rows withheld because the parts do not add up: none.
- Held, not built: calories, age and education tables of 1990/91 (badly scanned), 2005 (no district results in the report) and the 2012/13 preliminary report (its only table by district is the sample).
