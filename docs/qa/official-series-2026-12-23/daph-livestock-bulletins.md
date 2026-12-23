# QA report: `daph-livestock-bulletins`

- Observations: 2,266 across 26 places; 12 periods from 2013 to 2024
- Without a value (`not_available`): 2
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ 2013: district tables found: 6 tables
- ✅ 2014: district tables found: 6 tables
- ✅ 2015: district tables found: 6 tables
- ✅ 2016: district tables found: 6 tables
- ❌ 2017: district tables found: pages are pictures, not text; the years are covered by the five-year tables of later bulletins where they exist
- ❌ 2019: district tables found: pages are pictures, not text; the years are covered by the five-year tables of later bulletins where they exist
- ✅ 2020: district tables found: 8 tables
- ✅ 2021: district tables found: 8 tables
- ✅ 2022: district tables found: 8 tables
- ❌ 2023: district tables found: pages are pictures, not text; the years are covered by the five-year tables of later bulletins where they exist
- ✅ 2024: district tables found: 8 tables
- ❌ 2025: district tables found: pages are pictures, not text; the years are covered by the five-year tables of later bulletins where they exist

## Notes

- 2013, page 21, all_milk 2013: districts add up to 371,070,636, which is not the printed total. National value withheld.
- Milk 2020, LK33: cow and buffalo milk are both printed as 13,803,509. Both withheld as a likely copying error.
- Livestock and milk: 57 figures differ between editions, 40 by more than 10%. The newest edition is used. Largest: pigs LK33 2020: 398 then 3,728; pigs LK42 2013: 34 then 120; beef LK33 2016: 58,486 then 205,920; beef LK31 2016: 74,123 then 260,975; beef LK32 2016: 73,311 then 258,115.
- 2013 page 20 meat: 24 of 26 rows
- 2014 page 20 meat: 25 of 26 rows
- 2016 page 26 meat: 25 of 26 rows
- 2020 page 23 cow: 25 of 26 rows
- 2020 page 24 buffalo_milk: 25 of 26 rows
- 2021 page 21 cow: 25 of 26 rows
- 2021 page 22 buffalo_milk: 25 of 26 rows
- 2022 page 21 cow: 25 of 26 rows
- 2022 page 22 buffalo_milk: 25 of 26 rows
- 2024 page 14 cow: 25 of 26 rows
- 2024 page 15 buffalo_milk: 25 of 26 rows
- 44 tables add up to their printed national total in every column.
