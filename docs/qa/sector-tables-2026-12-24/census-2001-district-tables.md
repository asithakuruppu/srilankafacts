# QA report: `census-2001-district-tables`

- Observations: 4,218 across 26 places; 1 periods from 2001 to 2001
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ agricultural-occupations: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ construction-materials: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ cooking-fuel: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ dependency-ratios: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ disability-prevalence: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ district-age-distribution: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ economically-not-active: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ educational-attainment: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ educational-enrollment: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ electricity-access: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ employment-by-industry: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ employment-sectors: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ employment-status: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ ethnicity: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ fertility-rates: 18 districts: 18 districts; not adding up: none
- ✅ household-structure: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ housing-tenure: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ housing-types: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ housing-units: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ informal-housing: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ laborforce-participation: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ literacy-rates: 18 districts: 18 districts; not adding up: none
- ✅ marital-status: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ migration-patterns: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ non-agricultural-employment: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ occupations: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ population-overview: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ religion: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ room-count: 18 districts: 18 districts; not adding up: none
- ✅ school-attendance: 18 districts: 18 districts; not adding up: none
- ✅ school-not-attending: 18 districts: 18 districts; not adding up: none
- ✅ sectoral-distribution: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ speaking-capacity: 18 districts: 18 districts; not adding up: none
- ✅ toilets: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ unemployment-education: 18 districts: 18 districts; not adding up: none
- ✅ water-access: 18 districts, adding up to the printed total: 18 districts; not adding up: none
- ✅ every figure read from the official PDF equals the community copy: 0 differ
- ✅ 2001 population agrees with Statistical Abstract 2024, table 2.1: 26 places; differing: none

## Notes

- **18 districts only.** Jaffna, Mannar, Vavuniya, Mullaitivu, Kilinochchi, Batticaloa and Trincomalee were not fully counted. The printed total is for the 18 districts and is **not** stored as Sri Lanka.
- Only the population table covers all 25 districts; for the seven it prints estimates, marked `official_estimate` here.
- The migration table prints a few people for the seven districts (1,721 in Jaffna). These are left out.
- The official PDFs were read. The community copy gave the column names and a second reading of the 18 districts. **The copy has northern districts mixed up** (it gives Kilinochchi's figures to Mannar), so do not use it for them.
- A printed percentage is left out where the same column is given as a count.
- Held but not built: age-structure, disability-demographics, disability-sector, hand-disability-causes, hearing-disability-causes, leg-disability-causes, mental-disability-causes, population-growth (repeats figures already held), vision-disability-causes.
- Tables that could not be read: none.
