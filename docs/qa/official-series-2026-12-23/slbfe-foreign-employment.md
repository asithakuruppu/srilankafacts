# QA report: `slbfe-foreign-employment`

- Observations: 573 across 365 places; 9 periods from 2017 to 2025
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ 2020: 25 districts add up to the total: 25 districts; no odd rows
- ✅ 2021: 25 districts add up to the total: 25 districts; no odd rows
- ✅ 2022: 25 districts add up to the total: 25 districts; no odd rows
- ✅ 2023: 25 districts add up to the total: 25 districts; no odd rows
- ✅ 2025: 25 districts add up to the total: 25 districts; no odd rows
- ✅ 2023: DS divisions read for every district: 25 districts, 339 divisions
- ✅ 2023: divisions add up to the district within 2%: all

## Notes

- Foreign employment: 23 figures differ between editions, 0 by more than 10%. The newest edition is used.
- DS division tables for 2020 to 2022 are not used. In 2020 Badulla town holds 62% of its district, and in 2022 one division of Galle holds 11,754 of 15,330 registrations: a default entry in the register, not where people live.
- Cells by skill level and sex are often below five people for a DS division, so only the total is built.
