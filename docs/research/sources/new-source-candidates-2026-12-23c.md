# Fisheries, tea, landmines, older censuses and others (third scan of 2026-12-23)

Sources this project does not use yet, found after the [second scan](new-source-candidates-2026-12-23b.md) was ingested. **Ingested on 2026-12-24 as private data**, except the irrigation schemes; see [the method note](../../methods/sector-tables.md).

**Legend:** ✅ read or tested by me today · 🟡 stated by the source or a search result, not checked · ❌ not found or failed · ❓ assumption or open question.

## Short answer

Best finds, in order:

1. **Fisheries bulletin 2024:** fishers, fishing households, boats and catch by district. Fisher numbers go back to 1972.
2. **Tea smallholdings by district:** growers and hectares, 2005 and 2024.
3. **Remaining minefield area by district**, November 2025. We hold nothing on this.
4. **The 2001 and 1971 censuses.** 2001 would add a third point to our 2012 and 2024 comparisons.
5. **Agrarian service areas:** 565 mapped areas, a geography we lack.

**Rights are still the limit.** I found no open licence for any of these five. Treat them as private data until the lead decides (rule 4). The clearly open finds, in section 3, are smaller.

## 1. Official figures by district

| # | Source | What it adds | Level and period | Caution |
|---|---|---|---|---|
| 1 | Annual Fisheries Statistical Bulletin 2024, Ministry of Fisheries ([copy](https://github.com/nuuuwan/lk_fisheries)) | Active fishers, fishing households, boats, ice plants, inland catch, tanks used for fishing ✅ | 15 fisheries districts or 25 districts. Fishers: 10 years between 1972 and 2024 ✅ | The official links I tried (2017, 2022 and 2024 editions) failed (404) ❌, so I read a community copy and could not compare it with the original. Recent fisher numbers are estimates from inspectors' reports ✅. We already hold marine catch |
| 2 | [Tea Small Holdings Development Authority report 2024](https://www.parliament.lk/uploads/businessdocs/english/23804_english_2026-06-25.pdf) | Growers and hectares; made tea and yield ✅ | 14 districts, 2005 and 2024 ✅. Yield pairs some districts ✅ | **Not a clean trend:** 2005 is a census, 2024 an updated land register ✅. The report itself doubts its district production figures, because leaf is sold across districts ✅ |
| 3 | [Mine clearance status report](https://slnmac.gov.lk/wp-content/uploads/2025/12/Mine-Clearance-Progress-and-Contamination-Status-Report1-%E2%80%93-as-of-15-November-2025.pdf), National Mine Action Centre | Area still contaminated; land released so far ✅ | 10 districts with remaining area; 12 with released land; 15 Nov 2025 ✅ | Marked preliminary by the source ✅. **Safety risk:** never present an unlisted place as safe, and link to the Centre |
| 4 | [Rubber Development Department report 2024](https://www.parliament.lk/uploads/documents/paperspresented/1755603636019088.pdf) | Smallholder replanting and new planting ✅ | District, 2024 ✅ | Total rubber area is national only ✅. Its fall from 98,393 to 84,002 ha in 2024 follows a new survey ✅, so it is not a one-year loss |
| 5 | [Agriculture Ministry crop plan 2026](https://agrimin.gov.lk/wp-content/uploads/2026/01/Cpp-Final-Data-2026-pdf.pdf) | About 60 pages of crop tables ✅ | District, Maha 2025/26 and Yala 2026 ✅ | **Targets, not harvests** ✅. Do not show as production |

## 2. Older data, for studying change

| # | Source | What it adds | Level | Caution |
|---|---|---|---|---|
| 6 | 2001 census tables, DCS ([copy](https://github.com/nuuuwan/lk_census_2001)) | 45 topics: housing, cooking fuel, water, toilets, electricity, literacy, work, disability ✅ (titles) | District | The two official table pages I tried opened blank ❌. The copy includes the original PDFs ✅. Our notes say seven northern and eastern districts are estimates in 2001 |
| 7 | 1971 census report, DCS ([copy](https://github.com/nuuuwan/lk_census_1971)) | 102 tables; about 20 by district, including migration between districts, literacy, religion and work ✅ (titles) | Districts of 1971 | **Read from page scans by an AI model** ✅, so check every value used. Old districts need a crosswalk (rule 5) |
| 8 | [2002 agriculture census, estates](https://www.statistics.gov.lk/Agriculture/StaticalInformation/AgriculturalCensus2002/EstateSector), DCS | Land use, tea, rubber, coconut and cattle on estates of 20 acres or more ✅ | District | Acres. [Home gardens](https://www.statistics.gov.lk/Agriculture/StaticalInformation/AgriculturalCensus2002/SmallHolding_LessQuarter) also open ✅; the links to the main smallholding tables are broken ❌ |

DCS also lists a 2001 census CD with GN-level data ✅. I found no download. It would be worth asking for.

## 3. Openly licensed or global sources

| # | Source | What it adds | Level and period | Licence | Caution |
|---|---|---|---|---|---|
| 9 | [Seagrass mapping 2026](https://data.jncc.gov.uk/data/ec03c9e2-08b0-4865-982c-28fb3703fea1/ocpp-sri-lanka-seagrass-mapping-2026.pdf), JNCC (UK) | A Sri Lanka map: 540 km² ✅ | Coast | Report is OGL v3.0 ✅ | Overall accuracy 69.6% ✅. Our global map gives 480 km². I found the report, not the map file ❓ |
| 10 | [Disaster displacement](https://data.humdata.org/dataset/idmc-idp-data-lka), IDMC | People displaced, by event ✅ | Event, 2008 to 2025; 640 rows ✅ | CC BY-IGO ✅ | National events; place only in some names ✅. More rows in recent years may reflect better recording ❓ |
| 11 | [Oil palm map 2019](https://doi.org/10.5281/zenodo.4473715) | Industrial and smallholder oil palm 🟡 | 10 m | CC BY 4.0 ✅ | Sri Lankan coverage is stated in a search result, not checked ❓ |
| 12 | [Port activity](https://data.humdata.org/dataset/sri-lanka-daily-port-activity-data-and-shipment-estimates), IMF PortWatch | Ship calls and estimated cargo ✅ | 4 ports, daily, 2019 to 18 Dec 2026 ✅ | IMF terms; page blocked me (403) ❌ | Cargo is estimated ✅. Hambantota calls: 273 in 2019, 727 so far in 2026 ✅ |
| 13 | [Colombo flood building damage](https://data.humdata.org/dataset/sri-lanka-floods-building-damage-assessment-in-colombo), Microsoft | Buildings flagged as affected 🟡 | Building, 30 Nov 2025 🟡 | CC BY ✅ | AI prediction. Use area totals only, never single homes (rule 11) |

## 4. Map layers published by government offices

They open without a login, but **open to view is not permission to reuse**.

| # | Layer | What it holds | Caution |
|---|---|---|---|
| 14 | [Agrarian service centre areas](https://services-ap1.arcgis.com/1ZCLYVuEleuUE9sH/arcgis/rest/services/SL_ASC_BND/FeatureServer) | 565 areas with names and numbers, in all 25 districts ✅ | The account looks like the Department of Agrarian Development ❓. Two numbers or names repeat ✅ |
| 15 | [Irrigation schemes](https://services3.arcgis.com/J7ZFXmR8rSmQ3FGf/arcgis/rest/services/Scheme_Data_view/FeatureServer) | 355 tanks, 399 anicuts (diversion weirs), 568 sluices, 139 flood bunds ✅ | The Irrigation Department marks it "for official use" ✅. **Ask first** |
| 16 | [Minor tanks](https://services-ap1.arcgis.com/1ZCLYVuEleuUE9sH/arcgis/rest/services/Minor_Tanks_of_Sri_Lanka/FeatureServer) | 5,996 shapes ✅ | **Not national:** 5,205 are in Kurunegala ✅. Carries OpenStreetMap ids ✅, so ODbL may apply ❓ |

## 5. Recommend not using

- **Protests in 2022** ([Mendeley](https://doi.org/10.17632/tjxvxtg2nz.1), CC BY 4.0 ✅): built from one newspaper's reports plus cross-checks ✅. Coverage bias and political sensitivity (rule 12).
- **Protected areas (UNEP-WCMC):** 679 polygon records ✅, but commercial use needs written permission (already recorded).
- **Company register copy:** 166,411 company names ✅. Many are personal names, and no place was shown.
- **Student-made map layers of dengue patients** on ArcGIS: may be personal health data. I did not open them.

## 6. Looked for and not found

- Cancer, tuberculosis and leprosy by district ❌. Reports probably exist, but the cancer programme page was missing (404) and the Epidemiology Unit site is still down (500). Press reports give only a few districts.
- Child nutrition by district ❌ (**found 2026-12-24**, see the [fourth scan](new-source-candidates-2026-12-24.md)), elephant deaths by district ❌, railway passengers by station ❌ (searched the 2024 report's text).
- Landslides that happened during Cyclone Ditwah ❌. UNDP says about 1,200 🟡.
- 2025 local election results as data ❌.
- Phone or broadband subscribers by district ❌.
- Export crops (cinnamon, pepper) by district ❌ in the 2023 and 2024 reports. Older reports may have them 🟡.
- **Bank branches by district exist** in the Central Bank's 2026 statistics (table 7.8) 🟡, but its site blocks automated requests (403). Someone can download it in a browser.

## 7. Suggested order

1. **Fisheries bulletin**, with the older editions that can still be reached.
2. **Tea smallholdings**, showing 2005 and 2024 as separate measures.
3. **2001 census tables** that match topics we hold for 2012 and 2024.
4. **Mine contamination**, after the lead agrees the safety wording.
5. **Agrarian service areas**, kept private until the owner and terms are known.

## Tests, method and limits

- **Fisheries:** 15 districts add up to the printed total in all ten years for fishers, and in the last four years for households ✅.
- **Tea:** growers and hectares add up for both 2005 and 2024 (418,989 growers and 158,247 ha in 2024) ✅.
- **Mines:** districts add up to 22,140,788 m² remaining and 1,302,836,101 m² released ✅.
- **2002 estates:** tea (293,938 acres) and rubber (163,150 acres) add up ✅.
- These sums test the tables' arithmetic, not whether the figures are true.
- **Method:** web searches, plus listings from HDX (163 datasets), ArcGIS Online (part of 628 matches), DataCite and GitHub, on 23 December 2026. Overlap was checked by searching `docs/` and `catalog/`.
- **Not assessed:** crop maps (MapSPAM), the EU urban centre database and coral maps, because their pages were blocked, down or missing today. Zenodo's own search also refused me, so recent deposits may be missed.
- "No licence found" means I did not see one on the pages I opened, not that none exists.
