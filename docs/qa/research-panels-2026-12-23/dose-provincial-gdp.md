# QA report: Provincial GDP, 2013-2020 (`dose-provincial-gdp`)

- Observations: 360 across 9 geographies; periods: 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020
- Generic observation checks: 0 errors, 0 warnings
- Null values (stored `not_available`): 0
- Verification: all rows `machine_extracted`. Geography: joined by reviewed files in catalog/geographies to spine ids (cod-ab-v03)
- Unmatched source units (not in output): 0

## Checks

- ✅ nine provinces in every year: 2013: 9, 2014: 9, 2015: 9, 2016: 9, 2017: 9, 2018: 9, 2019: 9, 2020: 9
- ✅ GDP / population = GDP per person within 1%: largest gap 0.40%
- ✅ the three sectors never exceed the total: sector sum as a share of the total: 2013 93.2%-93.2%, 2014 93.2%-93.2%, 2015 92.7%-92.8%, 2016 91.7%-91.7%, 2017 90.7%-90.7%, 2018 91.6%-91.6%, 2019 93.0%-93.0%, 2020 94.3%-94.3%

## Notes

- Provincial sum, LKR billion: 2013: 9,593, 2014: 10,361, 2015: 10,947, 2016: 11,992, 2017: 13,329, 2018: 14,290, 2019: 15,008, 2020: 14,980
- The sectors do not add up to the total. The gap is almost the same share in every province, which fits taxes less subsidies being spread evenly (our reading, not stated by DOSE).
- Not compared with the Central Bank's own tables, which we do not hold.

## Unmatched source units

- none

## Held but not ingested

- US dollar, 2015-price, PPP, population, temperature and rainfall columns (derived by DOSE); spatial_data.zip (174 MB of boundaries) was not downloaded.
