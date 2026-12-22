# QA report: Paddy by district and season, 1979-2026 (`paddy-district-panel-1979-2026`)

- Observations: 25224 across 25 geographies; periods: 95 from 1978/79-maha to 2025/26-maha
- Generic observation checks: 0 errors, 0 warnings
- Null values (stored `not_available`): 314
- Verification: all rows `machine_extracted`. Geography: joined by reviewed files in catalog/geographies to spine ids (cod-ab-v03)
- Unmatched source units (not in output): 6

## Checks

- ✅ spellings of one district never disagree on a cell: no conflicts

## Notes

- SERIES BREAK. Schemes are listed apart from districts in some seasons and not in others, so district series jump for Hambantota, Kurunegala, Anuradhapura, Moneragala and Ratnapura. Seasons with separate scheme rows, Maha: 1979-2010, 2012-2018. Seasons with separate scheme rows, Yala: 1979-2018.
- Blank cells with no row, by spelling of the district: harvested_extent_ha (Maha) 7, harvested_extent_ha (Yala) 121, production_t (Maha) 1188, production_t (Yala) 142, sown_extent_ha (Maha) 7, sown_extent_ha (Yala) 120, yield_kg_ha (Maha) 9, yield_kg_ha (Yala) 121
- Panel and bulletin yields agree within 2 kg/ha in 397 of 405 cases. Both are stored. Apart: Mannar Maha 2017: panel 4,242, bulletin 2,968; Vavuniya Yala 2017: panel 4,361, bulletin 3,871; Kilinochchi Yala 2017: panel 4,006, bulletin 4,289; Trincomalee Yala 2017: panel 4,843, bulletin 4,691; Vavuniya Yala 2018: panel 4,029, bulletin 3,994; Colombo Maha 2023: panel 2,855, bulletin 2,875; Hambantota Maha 2023: panel 5,468, bulletin 5,754; Mannar Maha 2023: panel 3,497, bulletin 2,972
- Yield printed as 0, stored not_available: 314, of which 293 are irrigation splits. Whole districts: JAFFNA Yala 1988; JAFFNA Yala 1990; JAFFNA Yala 1992; JAFFNA Yala 1994; MANNAR Yala 1990; MANNAR Yala 1992; MANNAR Yala 1993; VAVUNIYA Yala 1990; VAVUNIYA Yala 1992; VAVUNIYA Yala 1993; MULLATIVU Yala 1990; MULLATIVU Yala 1992; MULLATIVU Yala 1993; KILINOCHCHI Yala 1990; KILINOCHCHI Yala 1992; BATTICALOA Yala 1990; AMPARA Yala 1990; TRINCOMALEE Maha 1986; TRINCOMALEE Yala 1990; TRINCOMALEE Yala 1993; TRINCOMALEE Yala 1994
- Harvested above sown, stored as printed (2): AMPARA Yala 1987 (45,869 harvested, 45,785 sown); PUTTALAM Maha 1984 (19,763 harvested, 10,559 sown)
- Season dates (Maha Sep-Mar, Yala Apr-Aug) are the conventional windows, an assumption.
- Against official tables we hold: 155 of 171 values agree within 0.5%. Differ (16): paddy_sown_extent_ha LK33 2010/11-maha: panel 36,084, official 26,733; paddy_harvested_extent_ha LK33 2010/11-maha: panel 35,460, official 26,109; paddy_yield_kg_per_ha LK33 2010/11-maha: panel 5,779, official 5,132; paddy_sown_extent_ha LK61 2010/11-maha: panel 81,263, official 79,071; paddy_harvested_extent_ha LK61 2010/11-maha: panel 80,206, official 78,014; paddy_sown_extent_ha LK71 2010/11-maha: panel 113,113, official 89,772; paddy_harvested_extent_ha LK71 2010/11-maha: panel 105,587, official 82,247; paddy_yield_kg_per_ha LK71 2010/11-maha: panel 4,463, official 4,313; paddy_sown_extent_ha LK82 2010/11-maha: panel 30,587, official 28,761; paddy_harvested_extent_ha LK82 2010/11-maha: panel 30,544, official 28,719; paddy_yield_kg_per_ha LK82 2010/11-maha: panel 4,077, official 3,947; paddy_sown_extent_ha LK91 2010/11-maha: panel 16,595, official 13,699; paddy_harvested_extent_ha LK91 2010/11-maha: panel 16,461, official 13,564; paddy_yield_kg_per_ha LK91 2010/11-maha: panel 3,519, official 3,048; paddy_production_tonnes LK11 2012-yala: panel 2,300, official 2,314; paddy_production_tonnes LK23 2012-yala: panel 2,000, official 1,980. Not in the panel (29): paddy_production_tonnes 2010/11-maha: 25; paddy_sown_extent_ha 2012-yala: 1; paddy_harvested_extent_ha 2012-yala: 1; paddy_yield_kg_per_ha 2012-yala: 1; paddy_production_tonnes 2012-yala: 1

## Unmatched source units

- 'HIGHLAND PADDY': 1 rows, 1979-1979; not a district, no spine place
- "MAHAWELI  'H'": 38 rows, 1981-2018; a paddy scheme area, no spine place
- "MAHAWELI 'H'": 37 rows, 1981-2018; a paddy scheme area, no spine place
- "MAHAWELI'H'": 38 rows, 1981-2018; a paddy scheme area, no spine place
- 'UDAWALAWE': 79 rows, 1979-2018; a paddy scheme area, no spine place
- 'JAFFNA' before Kilinochchi appears (Maha 1985, Yala 1984): 11 seasons, 45 cells; the older, larger district, not today's LK41

## Held but not ingested

- panel_vs_dcs_qc.csv and the gross-to-net files: the depositor's own checks and factors.
