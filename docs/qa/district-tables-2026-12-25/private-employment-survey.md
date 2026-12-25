# QA report: `private-employment-survey`

- Observations: 78 across 26 places; 3 periods from 2020 to 2022
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ 2020: 25 districts add up, printed shares agree: 25 districts, 2,227,564 employees, gap -1
- ✅ 2021: 25 districts add up, printed shares agree: 25 districts, 2,177,864 employees, gap -2
- ✅ 2022: 25 districts add up, printed shares agree: 25 districts, 2,264,478 employees, gap -4

## Notes

- **A postal survey with no margin of error by district.** Workplaces with 100 or more workers were all approached, smaller ones only sampled.
- In 14 districts the highest year is more than 1.5 times the lowest, so they are marked `preferred = false`: LK44 (31.5), LK45 (15.4), LK52 (8.3), LK72 (6.2), LK51 (5.0), LK42 (4.4), LK53 (3.3), LK43 (2.6), LK71 (2.4), LK41 (2.0), LK82 (1.8), LK23 (1.6), LK21 (1.6), LK61 (1.5).
- Do not read yearly changes as jobs gained or lost.
