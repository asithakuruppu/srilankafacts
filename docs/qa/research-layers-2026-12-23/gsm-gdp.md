# QA report: `gsm-gdp`

- Observations: 225 across 9 places; 25 periods from 2001 to 2025
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ nine provinces in 25 years: 225 values

## Notes

- Against the 63 reported province-years the model was trained on, the median gap is 0.3%.
- Not joined: 7 other region codes (LKA.10_1, LKA.22_1, LKA.4_1, LKA.5_1, LKA.6_1, LKA.7_1, LKA.9_1) that overlap the provinces.
- Predicted values are stored for every year; for 2013-2020 use dose-provincial-gdp.
