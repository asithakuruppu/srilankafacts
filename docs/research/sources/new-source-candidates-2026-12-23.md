# More sources not yet covered (scan of 2026-12-23)

Official, UN and global sources that this project does not use and has not assessed. It adds to the [November shortlist](new-source-candidates-2026-11-22.md) and the [research-paper scan](research-paper-datasets-2026-12-23.md). 

**Update, 2026-12-23:** the datasets here have since been ingested as private builds, except UCDP, the CBSL land index and IOM. See the [method](../../methods/new-sources.md), [rights memo](../rights/new-sources.md) and [QA reports](../../qa/new-sources-2026-12-23/).

**Legend:** ✅ read or tested by me today · 🟡 stated by the source or a search result, not checked · ❌ not found or failed · ❓ assumption or open question.

## Short answer

Best finds, in order:

1. **River levels and rainfall at gauges, live.** The Irrigation Department's own map layer is openly readable, but it held only about one week of readings. History is lost unless someone captures it.
2. **Crime by police division, 2022 and 2023.** The November note said no current series existed. That was wrong.
3. **The rest of the DCS Statistical Abstract 2024.** We use parts of one chapter. Others have district tables on schools, fisheries, crops, buildings, libraries and prices.
4. **Tourist rooms by district, 2024.** All 25 districts, in one table.
5. **Flood exposure by district every ten days**, from FAO, already carrying our p-codes and under CC BY.

**The usual split applies.** The official Sri Lankan sources (1 to 4) state no open licence that I found, so they are private or preview data until the lead decides (rule 4). The clearly open ones are global or modelled.

## 1. Official Sri Lankan sources

None of these has a confirmed licence ❓.

| # | Source | What it adds | Level and period | Caution |
|---|---|---|---|---|
| 1 | [Irrigation Department gauge layer](https://services3.arcgis.com/J7ZFXmR8rSmQ3FGf/arcgis/rest/services/gauges_2_view/FeatureServer/0) (from its [dashboard](https://www.arcgis.com/apps/dashboards/2cffe83c9ff5497d97375498bdf3ff38)) | Water level, rainfall, and alert, minor and major flood thresholds, with coordinates ✅ | Gauge points; about 6,440 readings, 16 to 23 Dec 2026 ✅ | Licence and credit fields are blank ✅. A second layer lists 41 stations ✅. Units are in the station layer: metres, except feet at Nagalagam Street ✅ |
| 1b | Hydrological Annuals, such as [2021/22](https://irrigation.gov.lk/web/images/Publications/Hydrologyical_Annual_2021-22.pdf) | Past river level, flow and rainfall 🟡 | Gauges, 2013/14 to 2021/22 🟡 | PDF, not opened today |
| 2 | [Police statistics](https://police.lk/statistics/) | 29 grave crime types by [police division, 2023](https://police.lk/wp-content/uploads/2026/03/Distribution-of-Grave-Crimes-FROM-01.01.2023-TO-31.12.2023.pdf) ✅; a 2022 file is listed ✅ | 45 territorial divisions plus 7 special units | Police divisions are **not** districts and need their own geography (rule 5). Recorded crime is not all crime |
| 3 | [DCS Statistical Abstract 2024](https://www.statistics.gov.lk/abstract2024/chapter2) | See the table below | Mostly district, to 2023 | DCS terms unclear, as for our other DCS data |
| 4 | [SLTDA statistical report 2024](https://www.sltda.gov.lk/storage/common_media/Annual_Statistical_Report_2024.pdf) | Tourist rooms: 53,378 in total ✅ | 25 districts, 2024 ✅ | Registered establishments only ❓. A [2025 edition](https://www.sltda.gov.lk/storage/common_media/Year_in_Review_2025_Final_updated_Report_2026_04_02.pdf) lists the same kind of table 🟡 |
| 5 | [National Transport Statistics 2025](https://ntc.gov.lk/corporate/pdf/2025/stat/Stat2025-EN.pdf) | New vehicle registrations by type; state bus depots and fleet; road length ✅ | Province; bus region; 2024 ✅ | New registrations, not vehicles in use |
| 6 | [CBSL Land Valuation Indicator](https://www.cbsl.gov.lk/en/statistics/economic-indicators/land-valuation-indicator) | Land price index, twice a year from 2017 🟡 | Colombo District; computed from 13 DS divisions 🟡 | CBSL blocked my download (403) ❌. Whether DS values are published is unknown ❓ |

### Statistical Abstract tables worth taking

I opened the seven tables marked ✅, plus 15.3 and 15.4. The others are read from the chapter lists only 🟡.

| Topic | Table | Level | Years |
|---|---|---|---|
| Schools, pupils and teachers | [14.11](https://www.statistics.gov.lk/abstract2024/CHAP14/14.11.pdf) ✅ | District | 2018 to 2023 |
| Marine fish catch | [5.34](https://www.statistics.gov.lk/abstract2024/CHAP5/5.34.pdf) ✅ | Fishing district (Puttalam, Chilaw and Negombo are separate) | 2016 to 2023 |
| Highland crops, extent | [5.17](https://www.statistics.gov.lk/abstract2024/CHAP5/5.17.pdf) ✅ | District and season | Maha 2021/22 to Yala 2023 |
| New buildings and floor space | [6.7](https://www.statistics.gov.lk/abstract2024/CHAP6/6.7.pdf) ✅ | District | 2023 🟡 |
| Libraries by type | [7.20](https://www.statistics.gov.lk/abstract2024/CHAP7/7.20.pdf) ✅ | District | 2022 to 2023 |
| Farm-gate paddy price (Samba) | [8.5](https://www.statistics.gov.lk/abstract2024/CHAP8/8.5.pdf) ✅ | District, many blanks | 2019 to 2023 |
| Municipal councils: area, voters, members, staff | [15.1](https://www.statistics.gov.lk/abstract2024/CHAP15/15.1.pdf) ✅ | Each municipal council | 2023 |
| Literacy | 14.2 ✅ (correction: 14.4 to 14.7 are school tables, not literacy) | District | 2012 |
| Registered electors | 16.5 ✅ | Polling division | 2019 to 2023 |

Two limits: council **revenue** (15.4) is a national total by council type, not per council ✅, and pradeshiya sabha figures (15.3) are by province only ✅.

## 2. Openly licensed global sources

"Listed" means it is in our November HDX inventory but was never assessed.

| # | Source | What it adds | Level and period | Licence | Caution |
|---|---|---|---|---|---|
| 7 | [FAO EVE flood exposure](https://data.humdata.org/dataset/fao-eve-flood-exposure) | Flooded area, cropland, people and livestock ✅ | District with p-codes, every 10 days from Aug 2025; 1,175 rows ✅ | CC BY ✅ | Satellite estimate. Cloud can hide floods: 54% of Matale was cloud in the sample row ✅ |
| 8 | [HydroATLAS Sri Lanka](https://data.humdata.org/dataset/hydroatlas-lka) | Climate, land and human-pressure attributes for sub-basins, rivers and lakes 🟡 | River basin and reach ✅ | CC BY ✅ | Global model inputs. We hold plain HydroSHEDS shapes |
| 9 | NOAA weather stations ([GHCN-Daily](https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily), GSOD) | Daily temperature and rain ✅ | 6 GHCN stations, two with temperature from 1869; 22 GSOD station entries ✅ | US public data 🟡 | Points, with gaps. Never spread them over districts as fact |
| 10 | [World Bank Real Time Prices](https://data.humdata.org/dataset/sri-lanka-real-time-prices) (listed) | Monthly food prices ✅ | 43 markets in 25 districts, 2007 to Aug 2026 ✅ | CC BY ✅ | **Largely estimated by machine learning**: observed coverage is 22% in the sample row ✅ |
| 11 | [HeiGIT road surface](https://data.humdata.org/dataset/sri-lanka-road-surface-data) | Paved or unpaved, by road 🟡 | Road segment, 2024 ✅ | ODbL ✅ | AI-derived. Share-alike terms. The newer Planet version is non-commercial ✅ |
| 12 | [GBIF](https://www.gbif.org/country/LK/summary) | 2.78 million located species records ✅ | Points | Per record: about 2.5 million are CC BY or CC0; 276,803 are non-commercial, exclude ✅ | Shows where observers go, not where species live |
| 13 | [WRI power plants](https://github.com/wri/global-power-plant-database) | 48 plants: fuel, capacity, location ✅ | Points | CC BY 4.0 ✅ | Old; generation estimates stop at 2017 |
| 14 | [WorldPop age and sex, R2025A](https://data.humdata.org/dataset/worldpop-age-and-gender-structures-2015-2030-lka) (listed) | People by age and sex ✅ | 100 m and 1 km, yearly 2015 to 2030 ✅ | CC BY ✅ | Modelled, and later years are projections |
| 15 | [SatPM](https://www.satpm.org/) fine particles (PM2.5) | Island-wide air pollution; we hold Western Province only | About 1 km, 1998 to 2024 🟡 | CC BY 4.0 ✅ (stated on satpm.org) | Modelled |
| 16 | [UCDP conflict events](https://ucdp.uu.se/downloads/) (HDX version listed) | 4,581 events with location precision codes ✅ | Points, 1989 to 2019 ✅ | CC BY 4.0 ✅ | Very sensitive, and many locations are approximate. Recommend not using it without a lead decision (rule 12) |

Smaller items: [IOM displacement data](https://data.humdata.org/dataset/lka-iom-dtm-from-api) has 121 rows for Cyclone Ditwah in December 2025 ✅, but IOM reserves its rights ✅. The UK's [environmental data centre](https://www.data.gov.uk/) lists eastern river networks, Karainagar groundwater (seven wells) and Kayankerni water quality ✅; these cover small areas.

## 3. Useful as pointers, not as sources

- **[nuuuwan](https://github.com/nuuuwan) repositories** scrape official pages daily. `lk_irrigation` says it holds 349,933 river readings from 39 stations 🟡, which is the history the official layer drops. Others cover landslide warnings by DS division, 3-hourly weather, prisons, fisheries and tourism 🟡. The MIT licence covers the author's work, not the agencies' data ❓.
- **[ditwahLandslide](https://CRAN.R-project.org/package=ditwahLandslide)** (GPL) holds landslide warnings from the cyclone ✅. These are warnings, not landslides that happened.
- **[SLOD](https://github.com/silham/slod)** is a new community directory of Sri Lankan datasets ✅. Worth watching.
- **Hugging Face** has about 90 datasets matching Sri Lanka ✅. Those I looked at are mostly re-uploads or model-training sets. Go to the original instead.

## 4. Looked for and not found

- Mapped landslides (areas that actually slid) ❌. Only warnings and news counts.
- Elephant deaths or conflict by district ❌, except inside papers.
- Vehicles **in use** by district ❌. Road accidents by district ❌ (**corrected the same day:** the DCS handbooks have accidents by district and vehicle licences by DS division, see the [second scan](new-source-candidates-2026-12-23b.md)): the police [2025 summary](https://police.lk/wp-content/uploads/2026/03/Summary-Report-on-Road-Traffic-Accidents-New-2-2.pdf) gives national totals on its first page ✅.
- Revenue for each local council ❌.
- Open house or rent prices ❌. Listing sites have them, but we should not scrape those.
- Useful earthquakes: USGS returned none for the box around the island ✅.

## 5. Suggested order

1. **Start capturing the river gauge layer** as private raw snapshots. This is the only time-critical item: readings vanish after about a week.
2. **Statistical Abstract district tables**, starting with schools (14.11).
3. **FAO flood exposure**: open licence, p-codes ready, smallest job.
4. **Tourist rooms by district.**
5. **Crime**, only after deciding how to draw police divisions and how to word it neutrally.

## Tests, method and limits

- **Police table 2023:** I added up the divisions. They give 44,969, equal to the printed total ✅. Crime types also add up to the total in all 52 rows ✅.
- **SLTDA rooms:** the 25 districts add up to the printed 53,378 ✅.
- **Method:** web searches, then direct requests to each source, on 22 and 23 December 2026. Overlap was checked by searching `docs/` and `catalog/`.
- **Not assessed:** Water Board, Electricity Board, ERA5 climate, Sentinel-5P, OpenCelliD, MapSPAM, OpenAQ (needs a key) and CBSL's infrastructure digest (blocked). GBIF and CBSL pages refuse automated page requests, so open those links in a browser. Absence here is not evidence that data does not exist.
- "No licence found" means I did not see one on the pages I opened, not that none exists.
