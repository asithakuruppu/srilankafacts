# QA report: `notified-diseases-weekly`

- Observations: 192,350 across 25 places; 729 periods from 2006-W52 to 2020-W51
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ 26 health areas in every week: odd: none
- ✅ the repeated week is an exact copy: 2015_52 and 2015_53
- ✅ dengue equals the weekly panel we hold, 2010 to 2020: 13,273 of 13,388 district-weeks identical

## Notes

- 729 weeks from 2006-12-23 to 2020-12-12. Weeks run Saturday to Friday.
- **Two repairs.** The source file dates every week of 2016 one week early; they are moved back. The file `2015_53` is a copy of `2015_52`, and `2016_53` then falls on a week that 2017 already covers, so neither is used. Weeks missing as a result: 2015-12-26.
- Ampara is the sum of the Ampara and Kalmunai health areas, which together make up the district.
- Chickenpox, meningitis and leishmaniasis are reported from 2013 on (part of the year).
- Cases in 2019: dengue 94,780, dysentery 2,100, encephalitis 217, enteric_fever 252, food_poisoning 826, leptospirosis 5,418, typhus_fever 1,500, viral_hepatitis 429, human_rabies 28, chickenpox 7,557, meningitis 1,341, leishmaniasis 3,757.
- Largest weekly figures, worth checking against the bulletins: human_rabies 6 (LK12, 2010-12-25); encephalitis 14 (LK12, 2010-12-11); meningitis 21 (LK72, 2015-03-07); chickenpox 58 (LK61, 2014-12-06); leishmaniasis 61 (LK33, 2018-06-30); typhus_fever 79 (LK82, 2011-12-24); enteric_fever 91 (LK43, 2009-09-05); dysentery 267 (LK43, 2009-06-13); leptospirosis 484 (LK33, 2011-11-05); viral_hepatitis 647 (LK43, 2009-06-06); food_poisoning 742 (LK23, 2009-06-13); dengue 2,631 (LK12, 2017-07-08).
- Only dengue is compared with another copy. The other diseases were copied by the same program from the same page.
