# QA report: `school-census-2006-2008`

- Observations: 3,746 across 26 places; 17 periods from 1991 to 2008
- Without a value (`not_available`): 3
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ 2006 schools and pupils by type: 25 of 25 districts
- ✅ 2006 teachers: 25 of 25 districts
- ✅ 2006 private schools: 18 of 18 districts
- ❌ 2007 schools and pupils by type: 21 of 25 districts; columns [1, 2, 4, 5, 7, 8, 10, 11] do not add up
- ❌ 2007 teachers: 25 of 25 districts; columns [1] do not add up
- ✅ 2007 private schools: 18 of 18 districts
- ✅ 2008 schools and pupils by type: 25 of 25 districts
- ✅ 2008 teachers: 25 of 25 districts
- ❌ 2008 private schools: 17 of 18 districts; columns [5, 8] do not add up
- ✅ primary_net_enrolment, p. 68: 25 districts, 1998 to 2002
- ✅ primary_net_enrolment, p. 69: 25 districts, 2003 to 2007
- ✅ primary_survival_rate, p. 72: 25 districts, 1996 to 2002
- ✅ primary_survival_rate, p. 73: 25 districts, 2003 to 2007
- ✅ girls per 100 boys, primary: 25 districts, 16 years
- ✅ girls per 100 boys, junior_secondary: 25 districts, 16 years
- ✅ girls per 100 boys, secondary: 25 districts, 16 years

## Notes

- All school counts are marked provisional by the source.
- 211 enrolment and survival values are above 110 per 100. That is not possible as a true share: the population or intake figures behind them were wrong. Prefer the country and large districts.
- The 2007 report is a scan, and one 2008 row has an empty cell. Rows that could not be read: 2007 schools and pupils by type (LK13, LK51, LK71, LK81); 2008 private schools (LK92). Rows withheld because their printed shares do not fit: none. One damaged figure leaves its column without a test.
- Newer schools, pupils and teachers by district (2018 to 2023) are in the Statistical Abstract datasets. Those count all types together.
- Held, not built: medium of instruction, school size, grade one entry, completion and gross enrolment rates.
