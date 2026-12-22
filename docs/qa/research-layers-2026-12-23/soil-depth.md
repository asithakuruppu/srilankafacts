# QA report: `soil-depth`

- Observations: 43,254 across 14,418 places; 1 periods from 2022 to 2022
- Without a value (`not_available`): 8
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- none beyond the generic checks

## Notes

- kriging: national mean 130
- random_forest: national mean 127
- Kriging standard deviation: national mean 42. The whole map only spans 105 to 169, so differences between places are mostly within the error.
- The random forest file states no coordinate system; longitude and latitude are assumed from its bounds.
- The unit is not stated; centimetres is an assumption. The period 2022 is the publication year.
