# QA report: `rgd-vital-statistics`

- Observations: 57,939 across 35 places; 31 periods from 1992 to 2022
- Without a value (`not_available`): 10
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ❌ births_by_residence: 28 years, men and women and all places add up to the printed totals: 1993: withheld, Puttalam is printed as 33,243, about twice the years around it; the districts then exceed the national total by 18,694; 1998: 25 districts, gap [10.0, 7.0, 3.0], sexes do not add up in []; 2007: 25 districts, gap [7.0, 2.0, 5.0], sexes do not add up in []
- ❌ deaths_by_residence: 28 years, men and women and all places add up to the printed totals: 1992: withheld, Puttalam is printed as 5,342, against 3,281 to 3,564 in the next three years; the districts then exceed the national total by 2,081; 1996: 25 districts, gap [-149.0, -146.0, -3.0], sexes do not add up in []
- ❌ infant_deaths_registered: 28 years, men and women and all places add up to the printed totals: 1994: withheld, Puttalam is printed as 617; the districts then exceed the national total by 402
- ❌ births_by_mother_age: 26 years, ages and places add up: 1999: 25 rows, column gaps [55782.0, 13.0, 3094.0, 11640.0, 18050.0, 14774.0, 6679.0, 1414.0, 106.0, 12.0], ages do not add up in []; 2006: LK22 has an empty cell; 2006: 26 rows, column gaps [], ages do not add up in ['LK22']
- ✅ birth_weight_mean: 25 districts, national figure inside their range: Sri Lanka in grams: 2007 2,886, 2009 2,885, 2010 2,887, 2011 2,886, 2012 2,884, 2013 2,886, 2014 2,899, 2015 2,901, 2016 2,909, 2021 2,905
- ✅ marriage_age_men: 25 districts, national figure inside their range: Sri Lanka in years: 2001 28.0, 2002 28.0, 2003 28.0, 2004 28.2, 2005 28.2, 2006 28.3, 2014 28.5, 2015 28.5, 2017 28.7, 2018 28.8, 2020 28.6
- ✅ marriage_age_women: 25 districts, national figure inside their range: Sri Lanka in years: 2002 25.0, 2003 25.0, 2004 24.7, 2005 24.7, 2006 24.9, 2014 25.2, 2015 25.1, 2017 25.4, 2018 25.4, 2020 25.4
- ✅ infant_mortality_rate: country, 9 provinces and 25 districts: 35 rows; Sri Lanka 8.3 in 2012, 6.5 in 2022; not read: none
- ✅ neonatal_mortality_rate: country, 9 provinces and 25 districts: 35 rows; Sri Lanka 6.1 in 2012, 4.4 in 2022; not read: none
- ✅ under_five_mortality_rate: country, 9 provinces and 25 districts: 35 rows; Sri Lanka 9.8 in 2012, 7.9 in 2022; not read: none
- ✅ maternal_mortality_ratio: country, 9 provinces and 25 districts: 35 rows; Sri Lanka 25.6 in 2012, 21.8 in 2022; not read: none
- ✅ newborn, infant and under-five rates rise in that order: 280 sets of three; all in order
- ❌ deaths_by_age: 14 years, ages and places add up: 1992: not built (part 0:1: 25 rows of 19, not read ['Matara: 38 numbers']; part 0:2: 23 rows of 18, not read ['Jaffna: 19 numbers', 'Mannar: 36 numbers', 'Batticoloa: 20 numbers']; part 0:3: 25 rows of 18, not read ['Hambantota: 36 numbers']; part 0:4: 25 rows of 18, not read ['Mannar: 36 numbers']; part 0:5: 25 rows of 9, not read []; places 25, ages short in 4 places, 19 ages); 2014: all ages less the parts {'LK61': 20.0}; country less the districts {'10-14': 20.0}; 45 cells where the PDF text drops a repeated digit (1 for a printed 11) were put right, each proved by total = men + women
- ❌ deaths_by_cause, country: 16 years, chapters add up to the total: 2001: total less the chapters [3.0, 2.0, 1.0]; 2004: total less the chapters [16.0, 13.0, 3.0]; 2005: total less the chapters [4.0, 4.0, 0.0]
- ✅ deaths_by_cause, districts: every cause adds up to the country, chapters to the total: 2021: 105 causes, 163,990 deaths, 0 rows wrong, total less the chapters [0.0, 0.0, 0.0, 0.0]; 2022: 107 causes, 180,066 deaths, 0 rows wrong, total less the chapters [0.0, 0.0, 0.0, 0.0]
- ✅ deaths by age and by residence give the same country total: 14 years; no difference
- ✅ births by mother's age and by residence give the same country total: 26 years; no difference
- ❌ births agree with the statistics department's table: ['2021']; 2021: 284,848 there, 284,623 here

## Notes

- **Use the figures by residence** (`births_by_residence`, `deaths_by_residence`) to compare districts. The others count where the event was registered, so Colombo and Kandy look worse than they are.
- **Suicide, assault and disappearance are given for the country only.** The district figures stay in the raw file until a health specialist has advised on wording.
- War years: very low figures for Kilinochchi, Mullaitivu and Jaffna around 1996 and 2007 to 2009 reflect what could be registered, not what happened.
- Causes are as registered. Many deaths outside hospitals have no medical certificate, so some groups (such as senility) are large.
- Many district counts for single causes are below ten. Do not show them one by one.
- Not built: tables by ethnicity (rule 12), by month, by sector and by birth order. All files are held.
- Years without a figure: births by age of mother: 2002 (picture), 2003 (picture); birth_weight_mean: 2008 (withheld: the mean is 270 grams below the years on both sides, and another table of that year gives estate babies 335 grams); marriage_age_men: 1992 (picture), 1993 (picture), 1994 (picture), 1995 (picture), 1996 (picture), 1997 (picture), 1998 (picture), 1999 (picture), 2000 (picture); marriage_age_women: 1992 (picture), 1993 (picture), 1994 (picture), 1995 (picture), 1996 (picture), 1997 (picture), 1998 (picture), 1999 (picture), 2000 (picture), 2001 (picture); deaths by age: 1992 (does not add up), 1993 (picture), 1994 (picture), 1995 (picture), 1996 (picture), 1997 (picture), 1998 (picture), 1999 (picture), 2000 (picture), 2001 (picture), 2002 (picture), 2003 (picture), 2004 (picture), 2005 (picture); deaths by cause: 1992 (another list of causes), 1993 (another list of causes), 1994 (another list of causes), 1995 (another list of causes), 1996 (another list of causes), 2006 (no column for all ages).
