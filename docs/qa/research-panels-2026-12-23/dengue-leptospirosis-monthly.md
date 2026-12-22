# QA report: Monthly dengue and leptospirosis by district, 2007-2025 (`dengue-leptospirosis-monthly`)

- Observations: 11208 across 25 geographies; periods: 228 from 2007-01 to 2025-12
- Generic observation checks: 0 errors, 0 warnings
- Null values (stored `not_available`): 1200
- Verification: all rows `machine_extracted`. Geography: joined by reviewed files in catalog/geographies to spine ids (cod-ab-v03)
- Unmatched source units (not in output): 0

## Checks

- ✅ the file's own p-codes equal the match file: 5,604 rows
- ✅ copied years are exactly the known ones: groups with identical district totals: [(2015, 2019, 2021)]

## Notes

- WITHHELD 2019, 2021: every district has the same annual totals in 2015, 2019 and 2021 for both diseases, with small shifts between months. The three are one year's data. 2015 is kept because it fits the weekly panel best (table below).
- District-years with no rows in the file: LK23 2022-2023; LK71 2022-2023; LK82 2022-2025
- Leptospirosis zeros by year (a zero may be a missing report): 2007: 101, 2008: 70, 2009: 83, 2010: 70, 2011: 46, 2012: 100, 2013: 40, 2014: 62, 2015: 57, 2016: 43, 2017: 51, 2018: 27, 2019: 56, 2020: 35, 2021: 57, 2022: 20, 2023: 15, 2024: 9, 2025: 4
- Dengue 2010: monthly file 25,773, weekly panel 34,185 (75%); correlation over 300 district-months 0.96
- Dengue 2011: monthly file 21,079, weekly panel 27,970 (75%); correlation over 300 district-months 0.98
- Dengue 2012: monthly file 23,792, weekly panel 44,475 (53%); correlation over 300 district-months 0.70
- Dengue 2013: monthly file 22,213, weekly panel 31,790 (70%); correlation over 300 district-months 0.96
- Dengue 2014: monthly file 34,775, weekly panel 47,166 (74%); correlation over 300 district-months 0.94
- Dengue 2015: monthly file 23,010, weekly panel 29,570 (78%); correlation over 300 district-months 0.93
- Dengue 2016: monthly file 32,695, weekly panel 54,364 (60%); correlation over 300 district-months 0.92
- Dengue 2017: monthly file 174,563, weekly panel 186,473 (94%); correlation over 300 district-months 0.98
- Dengue 2018: monthly file 51,938, weekly panel 57,544 (90%); correlation over 300 district-months 0.96
- Dengue 2019: monthly file 23,010, weekly panel 101,446 (23%); correlation over 300 district-months 0.65
- Dengue 2020: monthly file 35,397, weekly panel 32,600 (109%); correlation over 300 district-months 0.96
- Dengue 2021: monthly file 23,010, weekly panel 25,087 (92%); correlation over 300 district-months 0.52
- Dengue 2022: monthly file 29,042, weekly panel 65,204 (45%); correlation over 264 district-months 0.40
- Dengue 2023: monthly file 67,395, weekly panel 80,497 (84%); correlation over 264 district-months 0.90
- Dengue 2024: monthly file 52,185, weekly panel 54,412 (96%); correlation over 288 district-months 0.97
- Dengue 2025: monthly file 49,023, weekly panel 50,168 (98%); correlation over 288 district-months 0.97

## Unmatched source units

- none

## Held but not ingested

- Climate and vegetation columns and covariate_matrix_Full.csv: covariates, not counts.
