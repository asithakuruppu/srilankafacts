# QA report: `child-protection-complaints`

- Observations: 1,612 across 26 places; 62 periods from 2010 to 2026-10
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ 2010: districts add up to the printed total: 25 districts, 1 without a district, total 3,892, gap 0
- ✅ 2011: districts add up to the printed total: 25 districts, 0 without a district, total 6,076, gap 0
- ✅ 2012: districts add up to the printed total: 25 districts, 0 without a district, total 7,418, gap 0
- ✅ 2013: districts add up to the printed total: 25 districts, 0 without a district, total 10,273, gap 0
- ✅ 2014: districts add up to the printed total: 25 districts, 0 without a district, total 10,315, gap 0
- ✅ 2015: districts add up to the printed total: 25 districts, 0 without a district, total 10,732, gap 0
- ✅ 2016: districts add up to the printed total: 25 districts, 0 without a district, total 9,361, gap 0
- ✅ 2020: districts add up to the printed total: 25 districts, 0 without a district, total 8,165, gap 0
- ✅ 2017: districts add up to the printed total: 25 districts, 0 without a district, total 9,014, gap 0
- ✅ 2018: districts add up to the printed total: 25 districts, 0 without a district, total 9,512, gap 0
- ✅ 2019: districts add up to the printed total: 25 districts, 0 without a district, total 8,558, gap 0
- ✅ 2021: districts add up to the printed total: 25 districts, 0 without a district, total 11,187, gap 0
- ✅ 2022: districts add up to the printed total: 25 districts, 112 without a district, total 10,497, gap 0
- ✅ 2023: districts add up to the printed total: 25 districts, 434 without a district, total 9,436, gap 0
- ✅ 2024: districts add up to the printed total: 25 districts, 655 without a district, total 8,192, gap 0
- ✅ 2025: districts add up to the printed total: 25 districts, 204 without a district, total 10,825, gap 0
- ✅ 2026: districts add up to the printed total: 25 districts, 133 without a district, total 9,051, gap 0
- ❌ types add up to the same total as districts, 2010 to 2022: 2019: types give 8,559, 8,558 is printed

## Notes

- **Complaints, not how much abuse happens.** Agree the wording before showing any of this.
- 2010 to 2016 and 2022 are pictures. An AI read them by eye, and on-device text recognition read them again: 405 of 415 figures agree. The rest were missed or misread by the recognition, and the totals add up only with the figures used.
- 2010 has a second row spelt 'Mathara' with 1 case. It is not added to Matara, only counted in the total. 'All Island' (112 in 2022), 'Unknown' and 'Not Verified' complaints have no district.
- Types are national and kept as printed in `complaints-by-type.parquet`, 2010 to 2022. The list of types changed in 2012 and in 2023. From 2023 one complaint can count under several types, so types and districts no longer add up to one total; those years are not in the file.
- 2026 covers January to October, so it has months but no year figure.
- 2023 LK33: the months add up to 393, but 18 is printed. The printed national total agrees with the months, so their sum is used.
