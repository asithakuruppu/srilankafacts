# QA report: `dcs-statistical-abstract-2024`

- Observations: 4,041 across 247 places; 13 periods from 2012 to 2023-yala
- Without a value (`not_available`): 52
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ 14.11 schools: 25 districts: 1 of 6 years do not add up
- ✅ 14.11 pupils: 25 districts: 0 of 6 years do not add up
- ✅ 14.11 teachers: 25 districts: 0 of 6 years do not add up
- ✅ 14.2: 25 districts and the country: 26 rows; ['Total: 6 numbers', 'Total: 6 numbers', 'Total: 6 numbers']
- ✅ 14.2: the rate for both sexes lies between male and female: all rows
- ✅ 5.34: fishing districts add up to the total: 15 places; largest gap 0
- ✅ 5.17: 26 rows on each of 8 pages: 208 rows; none odd
- ✅ 6.7: 25 districts read: 26 rows; none odd
- ✅ 7.20: 25 districts: 4 of 18 columns do not add up
- ✅ 8.5: 25 districts, prices in a believable range: 25 rows; 41 blanks
- ✅ 15.1: 24 councils read: 24 rows; none odd
- ✅ 16.5: 22 districts and 160 polling divisions, every name as expected: 182 lines; no mismatch
- ✅ 16.5: electoral districts add up to the total: 17,063,343 electors in 2023

## Notes

- 14.11 schools, 2021: districts add up to 10,133, the printed total is 10,146. National value withheld.
- 5.17 turmeric, 2021/22-maha: districts add up to 2,763 ha, the printed total is 5,202. National value withheld.
- 6.7 residential, new_buildings: districts add up to 13,163, the printed total is 131,162. National value withheld.
- 6.7 residential, new_building_floor_space: districts add up to 30,346,500, the printed total is 30,346,536. National value withheld.
- 6.7 non_residential, new_building_floor_space: districts add up to 12,111,803, the printed total is 12,111,741. National value withheld.
- 6.7 additions, new_buildings: districts add up to 837, the printed total is 845. National value withheld.
- 6.7 additions, new_building_floor_space: districts add up to 2,413,254, the printed total is 2,653,435. National value withheld.
- 6.7: Galle and Matara print identical figures in 2 of 6 columns, which may be a copying error in the source.
- 7.20: the types do not add up to the printed total in 17 of 26 rows, by up to 10. The total is not used.
- 7.20 technical_college: districts add up to 37, the printed total is 27. National value withheld.
- 7.20 technical_college: districts add up to 37, the printed total is 27. National value withheld.
- 7.20: the source prints the same figure for 2022 and 2023 in every cell, so the two years are one count, not a trend.
- 15.1: sum of councils minus printed total: area -1, voters +0, members +0, clerical +0, technical +0, other +0, all staff +0.
- 16.5: polling divisions of Badulla minus the district, 2019 to 2023: +0, +0, +0, -30, +0.
- Held but not built: 14.4 to 14.7 (schools by type and grade), 15.3 and 15.4 (provincial and national council totals).
