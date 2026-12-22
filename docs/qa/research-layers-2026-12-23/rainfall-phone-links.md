# QA report: `rainfall-phone-links`

- Observations: 315 across 35 places; 9 periods from 2019-10 to 2020-12
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ compared with held rainfall: 225 district-months

## Notes

- Against the satellite and gauge rainfall we hold (WFP, CHIRPS): 225 district-months, median ratio 0.72, correlation 0.86.
- Months left out because more than 5% of the maps are missing: 201909 (62%), 202001 (44%), 202002 (54%), 202005 (76%), 202006 (62%), 202010 (9%), 202011 (59%)
- Missing maps in the months kept are not filled, so those totals can be up to 5% low.
- The files are stored upside down: turned over, they match held rainfall by district; as stored, they do not. Totals still run low, so use them for timing and pattern, not amounts.
- The authors mask cells far from any phone link; their mask was not applied, so remote areas are extrapolated. Only the country, provinces and districts are built.
