# QA report: `forest-tree-crops-1992`

- Observations: 558 across 26 places; 2 periods from 1983 to 1992
- Without a value (`not_available`): 107
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ natural_forest_1992 1992 {'type': 'montane'}: table 3: 5 districts, printed total 3,108, districts 3,108
- ✅ natural_forest_1992 1992 {'type': 'sub_montane'}: table 3: 8 districts, printed total 68,839, districts 68,839
- ✅ natural_forest_1992 1992 {'type': 'lowland_rain'}: table 3: 13 districts, printed total 141,550, districts 141,550
- ✅ natural_forest_1992 1992 {'type': 'moist_monsoon'}: table 3: 18 districts, printed total 243,877, districts 243,877
- ✅ natural_forest_1992 1992 {'type': 'dry_monsoon'}: table 3: 25 districts, printed total 1,094,289, districts 1,094,289
- ✅ natural_forest_1992 1992 {'type': 'riverine_dry'}: table 3: 25 districts, printed total 22,412, districts 22,412
- ✅ natural_forest_1992 1992 {'type': 'mangrove'}: table 3: 25 districts, printed total 8,688, districts 8,688
- ✅ natural_forest_1992 1992 {'type': 'sparse'}: table 3: 25 districts, printed total 463,848, districts 463,848
- ✅ natural_forest_1992 1992 {'type': 'all'}: table 3: 25 districts, printed total 2,046,611, districts 2,046,611
- ✅ closed_forest_area 1983: table 6: 25 districts, printed total 1,757,995, districts 1,757,986
- ✅ closed_forest_area 1992: table 6: 25 districts, printed total 1,582,756, districts 1,582,758
- ✅ home_garden_area 1983, first study: table 7: printed total 701,570, rows 701,570, of which Galle and Matara together 85,620
- ✅ home_garden_area 1992, first study: table 7: printed total 818,394, rows 818,394, of which Galle and Matara together 99,000
- ✅ home_garden_area 1992 {'study': 'forestry_master_plan_1995'}: table 12: 25 districts, printed total 858,500, districts 858,500
- ✅ forest_plantation_1992 1992 {'kind': 'conifers'}: table 9: 15 districts, printed total 16,766, districts 16,766
- ✅ forest_plantation_1992 1992 {'kind': 'eucalyptus'}: table 9: 16 districts, printed total 16,202, districts 16,202
- ✅ forest_plantation_1992 1992 {'kind': 'teak'}: table 9: 15 districts, printed total 35,270, districts 35,270
- ✅ forest_plantation_1992 1992 {'kind': 'mahogany'}: table 9: 6 districts, printed total 4,055, districts 4,055
- ✅ forest_plantation_1992 1992 {'kind': 'all'}: table 9: 24 districts, printed total 72,293, districts 72,293
- ✅ tree_crop_area_1992 1992 {'crop': 'rubber'}: table 13: 23 districts, printed total 196,500, districts 196,500
- ✅ tree_crop_area_1992 1992 {'crop': 'coconut'}: table 13: 25 districts, printed total 300,700, districts 300,700
- ✅ tree_crop_area_1992 1992 {'crop': 'tea'}: table 13: 25 districts, printed total 189,800, districts 189,800

## Notes

- Closed forest fell from 1,757,995 ha in 1983 to 1,582,756 ha in 1992 in the printed totals.
- **Treat district changes with care.** Some districts gain over 30% in nine years, which natural forest does not do: LK41 +59%, LK44 +54%, LK13 +47%. Different methods in the two years are the likely reason; I could not confirm it.
- Home gardens: the first study gives one figure for Galle and Matara together. It is in the country total and in no district.
- Where the districts do not add up to the printed total, the total is withheld and the districts are kept.
- An empty cell in the source is kept as no value, not as zero.
