# QA report: `satpm-pm25-annual`

- Observations: 389,286 across 14,418 places; 27 periods from 1998 to 2024
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ the map is the right way up: a mean for every district: 25 districts

## Notes

- Island mean 11.7 in 1998 and 18.0 in 2024; the highest year is 2018.
- Mean for Colombo is 18.6 in 2024; the separate Western Province model says 23.8 for 2025. Models differ this much, so use it for patterns, not limits.
- 2024: lowest district LK31 at 15.3, highest LK41 at 21.4.
- Area mean, not weighted by where people live. The World Health Organization guideline is 5 a year 🟡.
