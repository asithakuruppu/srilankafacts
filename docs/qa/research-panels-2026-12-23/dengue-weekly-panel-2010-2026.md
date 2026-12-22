# QA report: Weekly dengue cases by district, 2010-2026 (`dengue-weekly-panel-2010-2026`)

- Observations: 42786 across 25 geographies; periods: 881 from 2010-W01 to 2026-W47
- Generic observation checks: 0 errors, 0 warnings
- Null values (stored `not_available`): 52
- Verification: all rows `machine_extracted`. Geography: joined by reviewed files in catalog/geographies to spine ids (cod-ab-v03)
- Unmatched source units (not in output): 0

## Checks

- ✅ one row per district and week: 22,025 rows

## Notes

- Methods named by the depositor: WER_cumulative_diff 13,101, interpolated 128, WER_weekly_scaled_to_annual_cumulative 6,269, NDCU_weekly_revised 2,350, WER_weekly_scaled_to_NDCU 125, missing_in_source 52
- 7,532 harmonised values are rescaled, spread or interpolated and carry data_nature modelled_estimate; they can be fractions of a case.
- 52 harmonised values are missing in the source, stored not_available: Monaragala 2020 (52 weeks)
- 1,264 first-reported values are blank in the source and have no row.
- Reports before 2025 use Saturday-Friday weeks and later ones ISO weeks, so week n does not cover the same days in both. Use time_start and time_end.
- Against official tables we hold: 494 of 500 values agree within 0.5%. Differ (6): dengue_cases_weekly_harmonised LK12 2026-W46: panel 309, official 311; dengue_cases_weekly_harmonised LK22 2026-W46: panel 71, official 70; dengue_cases_weekly_harmonised LK81 2026-W46: panel 41, official 40; dengue_cases_weekly_harmonised LK91 2026-W46: panel 37, official 40; dengue_cases_weekly_harmonised LK92 2026-W46: panel 83, official 81; dengue_cases_weekly_harmonised LK52 2026-W46: panel 94, official 93. Not in the panel (20): dengue_cases_weekly_harmonised, places the panel does not cover (LK): 20

## Unmatched source units

- none

## Held but not ingested

- Weather, NDVI, climate indices, population and incidence columns: covariates the depositor derived from other sources, not counts from the surveillance reports.
