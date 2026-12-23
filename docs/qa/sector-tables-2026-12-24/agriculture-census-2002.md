# QA report: `agriculture-census-2002`

- Observations: 1,006 across 26 places; 1 periods from 2002 to 2002
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ estates.html, 'Temporary Crops': districts add up to the printed total: 25 districts; wrong: none
- ✅ estates.html, 'Total Extent Tea Rubber Coconut': districts add up to the printed total: 20 districts; wrong: none
- ✅ estates.html, 'Cardamom': districts add up to the printed total: 20 districts; wrong: none
- ✅ estates.html, 'Number of Cattle': districts add up to the printed total: 20 districts; wrong: none
- ✅ estates.html, 'Number of Buffaloes': districts add up to the printed total: 20 districts; wrong: none
- ✅ home-gardens.html, 'King Coconut': districts add up to the printed total: 25 districts; wrong: none
- ✅ home-gardens.html, 'Neat Cattle': districts add up to the printed total: 25 districts; wrong: none
- ✅ home-gardens.html, 'Homegardens': districts add up to the printed total: 25 districts; wrong: none
- ✅ every district name is known: unknown: none

## Notes

- Estates are holdings of 20 acres or more. Areas stay in acres, as printed. The home-garden page gives plants and animals in holdings below 40 perches only.
- **The middle is missing:** the links to the main smallholding tables are broken, so these figures must not be added up to a district total.
- A district with no row reported none of that kind, or was not listed. The source does not say which.
- Held but not built: tea by age, rubber by clone and coconut by pattern of planting.
- Totals that the districts do not add up to are withheld.
