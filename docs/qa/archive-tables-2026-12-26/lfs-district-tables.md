# QA report: `lfs-district-tables`

- Observations: 5,732 across 26 places; 13 periods from 2002 to 2023
- Without a value (`not_available`): 81
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ 2006: districts add up to the country, rows add up: 12: 17 districts; 12A: 17 districts; 12B: 17 districts; 13: 17 districts; 13A: 17 districts; 13B: 17 districts
- ✅ 2008: districts add up to the country, rows add up: 12: 20 districts; 12A: 20 districts; 12B: 20 districts; 13: 20 districts; 13A: 20 districts; 13B: 20 districts, 2 columns not testable (starred cells)
- ✅ 2009: districts add up to the country, rows add up: 12: 20 districts; 12A: 20 districts; 12B: 20 districts; 13: 20 districts; 13A: 20 districts; 13B: 20 districts, 2 columns not testable (starred cells)
- ✅ 2011: districts add up to the country, rows add up: 12: 25 districts
- ✅ 2014: districts add up to the country, rows add up: 12: 25 districts; 12A: 25 districts; 12B: 25 districts; 13: 25 districts; 13A: 25 districts; 13B: 25 districts
- ✅ 2020: districts add up to the country, rows add up: 12: 25 districts; 12A: 25 districts; 12B: 25 districts; 13: 25 districts; 13A: 25 districts; 13B: 25 districts
- ✅ 2021: districts add up to the country, rows add up: 12: 25 districts; 12A: 25 districts; 12B: 25 districts; 13: 25 districts; 13A: 25 districts; 13B: 25 districts
- ✅ 2022: districts add up to the country, rows add up: 12: 25 districts; 12A: 25 districts; 12B: 25 districts; 13: 25 districts; 13A: 25 districts; 13B: 25 districts
- ✅ 2023: districts add up to the country, rows add up: 12: 25 districts; 12A: 25 districts; 12B: 25 districts; 13: 25 districts; 13A: 25 districts; 13B: 25 districts
- ✅ 2002, p. 8: all districts read: 18 of 18 rows
- ✅ 2002, p. 9: all districts read: 18 of 18 rows
- ❌ 2002: men and women add up: differ: ['LK11', 'LK13']
- ✅ 2002, p. 29: all districts read: 18 of 18 rows
- ✅ 2004, p. 7: all districts read: 26 of 26 rows
- ✅ 2004: rates follow from the counts: differ: none
- ✅ 2012, p. 26: all districts read: 26 of 26 rows
- ✅ 2012, p. 36: all districts read: 25 of 25 rows
- ✅ 2013, p. 26: all districts read: 26 of 26 rows
- ✅ 2013, p. 36: all districts read: 25 of 25 rows

## Notes

- Unemployment in the country, percent: 2002 8.8, 2006 6.5, 2008 5.4, 2009 5.8, 2011 4.2, 2014 4.3, 2020 5.5, 2021 5.1, 2022 4.7, 2023 4.7.
- **Two breaks in the series.** Ages change from 10 and over to 15 and over in 2014. The north joins in 2004 and from 2011; 2006 has 17 districts, 2008 and 2009 add the east.
- **Small districts jump from year to year by chance.** The reports print a warning about it. Where they print a star instead of a number, there is no value here: 72 cells.
- Years 2012 and 2013 give only rates in text tables; 2002 and 2004 give the labour force. 2005, 2007, 2010 and 2015 to 2019 have no report in the archive with these tables. 2024 is in `labour-force-survey`.
