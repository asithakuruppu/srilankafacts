# QA report: `census-1971-district-tables`

- Observations: 777 across 23 places; 4 periods from 1946 to 1971
- Without a value (`not_available`): 14
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ table 2-09: 22 districts, all names known: 22 districts
- ✅ table 3-07: 22 districts, all names known: 22 districts
- ✅ table 4-01: 22 districts, all names known: 22 districts
- ✅ table 4-02: 22 districts, all names known: 22 districts
- ✅ table 4-03: 22 districts, all names known: 22 districts
- ✅ table 6-05: 22 districts, all names known: 22 districts
- ✅ table 6-12: 22 districts, all names known: 22 districts
- ✅ table 8-05: 22 districts, all names known: 22 districts
- ✅ table 8-08: 22 districts, all names known: 22 districts
- ✅ population adds up to Sri Lanka in all four censuses: gaps: 0, 0, 0, 0
- ✅ urban population: the council areas add up in each district: wrong in ['LK-D71-TRINCOMALEE']
- ✅ lifetime migrants: born, stayed, left and entered agree in each district: wrong in ['LK-D71-KALUTARA']
- ✅ table 6-05: shares add up to 100 in every row: from 99.6 to 100.2
- ✅ table 6-12: shares add up to 100 in every row: from 99.9 to 100.1
- ✅ literacy: both sexes between women and men: 46 rows

## Notes

- The figures were read from page scans by an AI model (in the community copy). On 2026-12-24 an AI agent compared all eight tables built here with the page images by eye and found no difference. No person has checked them.
- **Districts are those of 1971** and have their own ids (`LK-D71-...`). Gampaha, Mullaitivu and Kilinochchi did not exist. Never join them to today's districts of the same name.
- Before 1963, Ampara was part of Batticaloa, Polonnaruwa of Anuradhapura, and Monaragala of Badulla (the report's own note). Their earlier cells are blank.
- Trincomalee's urban population is printed as 1,960, but its council areas add up to 71,960. The printed value is withheld.
- Kalutara's lifetime leavers are printed as 137.5 thousand, but those born there less those who stayed is 127.5 thousand. The printed value is withheld.
- Statistical Abstract 2024 rounds Matale 1971 to 314.4 thousand; this report prints 314,841.
- Table 4.1 prints no national line. Table 4.2 (moves between each pair of districts) is held but not built: the copy has 10 of 22 columns.
