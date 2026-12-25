# QA report: `soilgrids`

- Observations: 72,090 across 14,418 places; 1 periods from 2020 to 2020
- Without a value (`not_available`): 3,921
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ phh2o: national mean is a possible value: 5.66, expected (4, 9)
- ✅ phh2o: every district has a value: 784 of 14,418 places have none: the model leaves out towns and water
- ✅ soc: national mean is a possible value: 41.58, expected (2, 100)
- ✅ soc: every district has a value: 785 of 14,418 places have none: the model leaves out towns and water
- ✅ clay: national mean is a possible value: 34.37, expected (5, 70)
- ✅ clay: every district has a value: 784 of 14,418 places have none: the model leaves out towns and water
- ✅ sand: national mean is a possible value: 36.06, expected (10, 90)
- ✅ sand: every district has a value: 784 of 14,418 places have none: the model leaves out towns and water
- ✅ nitrogen: national mean is a possible value: 3.08, expected (0.2, 10)
- ✅ nitrogen: every district has a value: 784 of 14,418 places have none: the model leaves out towns and water

## Notes

- phh2o: Sri Lanka 5.7, districts 5.2 to 6.4
- soc: Sri Lanka 41.6, districts 28.3 to 75.8
- clay: Sri Lanka 34.4, districts 28.6 to 39.6
- sand: Sri Lanka 36.1, districts 29.5 to 43.3
- nitrogen: Sri Lanka 3.1, districts 2.2 to 4.0
- soilgrids_phh2o and our Sri Lankan map (soil_ph): rank agreement 0.87 over 25 districts
- soilgrids_clay and our Sri Lankan map (soil_clay): rank agreement 0.39 over 25 districts
- soilgrids_sand and our Sri Lankan map (soil_sand): rank agreement 0.14 over 25 districts
- soilgrids_soc and our Sri Lankan map (soil_organic_carbon): rank agreement 0.25 over 25 districts
- **A world model with few Sri Lankan samples.** For most uses the Sri Lankan soil maps we already hold are the better choice.
- The period 2020 is the release of the model (version 2.0), not a year of measurement.
