# District handbooks and other sources (second scan of 2026-12-23)

Sources this project does not use yet, found after the [first December scan](new-source-candidates-2026-12-23.md) was ingested. **Update:** the main sources were ingested privately later the same day, with older editions; see the [method](../../methods/official-series.md) and [what changed over time](../official-series-changes-2026-12-23.md). The text below is as written before that.

**Legend:** ✅ read or tested by me today · 🟡 stated by the source or a search result, not checked · ❌ not found or failed · ❓ assumption or open question.

## Short answer

**The DCS District Statistical Handbooks are the best find so far.** They give about 150 tables for each of the 25 districts, many of them by DS division, in the 2025 edition. They cover subjects we have nowhere else at that level: licensed vehicles, welfare families, shops, factories, schools, livestock, pensioners and water connections.

They also correct our earlier notes. Vehicles, road accidents and Aswesuma families **are** published below national level.

After the handbooks, in order: the 2025 Statistical Abstract, livestock and milk by district, foreign employment by district, university admissions by district, and electricity by supply area.

**Rights are the limit again.** I found no open licence for any official source here, so they are for private use until the lead decides (rule 4).

## 1. District Statistical Handbooks

[Handbook page](https://www.statistics.gov.lk/ref/HandbookDictionary), Department of Census and Statistics (DCS).

- **Coverage:** the page lists 346 district editions between 2010 and 2025 ✅. The 2025 edition opens for all 25 districts ✅. Its figures are mostly for 2024 ✅.
- **Structure:** a contents page links to 12 chapters, and each chapter links to one small PDF per table ✅. Chapters 7, 9 and 12 have the same table numbers in the five other districts I compared: Colombo, Jaffna, Ampara, Nuwara Eliya and Kurunegala ✅.
- **Readable by script:** every sample table I opened from the 2025 edition has a text layer, in Sinhala and English ✅.

Tables by DS division in the Matale 2025 edition ✅ (titles read; those marked * opened):

| Topic | Tables | What they hold |
|---|---|---|
| Vehicles | 9.2* | Revenue licences issued by vehicle type |
| Welfare | 7.2*, 7.4, 7.6, 7.8* | Public assistance; Samurdhi; Aswesuma families by payment level |
| Business | 5.1*, 5.3, 5.6 | Registered shops by type; factories; rural banks and co-operative shops |
| Schools | 6.2*, 6.4, 6.6, 6.8, 6.13 to 6.17 | Schools, pupils, teachers, language of study, grade 1 entry |
| Farming | 4.1 to 4.3, 4.6, 4.9, 4.11*, 4.12 | Paddy, other crops, livestock, milk and eggs, slaughter |
| Health | 8.1, 8.2*, 8.3.1, 8.4 | Hospitals, public health staff, ayurvedic services |
| Homes and services | 12.10*, 12.11 | Water schemes and connections |
| Other | 2.12, 2.14, 12.3, 12.7*, 12.8 | Electors; births, deaths and marriages; religious places; pensioners; societies |

Useful district tables: crimes 2020 to 2024 (12.1*), road accidents 2020 to 2024 (12.2*), new vehicle registrations (9.4*) and foreign employment by country (10.5*).

### Cautions

- **Small counts about ill people.** Table 7.2 counts assistance recipients by illness, and some cells hold one person ✅. Maternal deaths by health area (8.16) are the same ✅. These cells must be suppressed, or the tables left out (rule 11).
- **Blank and dash cells** may mean zero or not reported ❓.
- **Compiled locally.** Many tables come from district or divisional offices ✅, so quality and definitions may differ between districts ❓.
- **Some tables repeat others.** Population and housing tables come from the census we already hold; 11.7 is DS poverty for 2012/13, not new ✅.
- **Size.** About 3,800 small files for one edition ❓ (150 tables times 25). Fetch slowly.

## 2. Other official sources

| # | Source | What it adds | Level and period | Caution |
|---|---|---|---|---|
| 1 | [Statistical Abstract 2025](https://www.statistics.gov.lk/abstract2025/chapter14) | A year newer than the 2024 edition we ingested. New by district: crop and livestock producer prices (8.15, 8.16) and literacy from the 2024 census (14.2) ✅ | Mostly district, to 2024 | Titles read ✅, tables not opened. The 2024 edition had misprints, so expect more |
| 2 | [Livestock bulletin 2024](https://daph.gov.lk/files/uploads/documents/downloads/stat_bull_2024_compressed.pdf), Department of Animal Production and Health | Cattle, buffalo, goats, pigs; milk, beef and mutton output ✅ | District; several tables cover 2020 to 2024 ✅ | Columns are scrambled in the text, so page images are needed. Earlier bulletins exist 🟡 |
| 3 | [Foreign employment report 2025](https://www.slbfe.lk/wp-content/uploads/2026/07/ASR-2025-WEB-SITE-final.pdf), SLBFE | Registered migrant workers by sex and skill ✅ | District, 2024 and 2025 ✅ | Registrations with the bureau, not everyone who left |
| 4 | [University statistics 2024](https://www.ugc.ac.lk/downloads/statistics/stat_2024/Chapter%202.pdf), UGC | Undergraduate admissions by course ✅ | District, 2023/24 ✅ | Tables are pictures and need text recognition. Admissions follow district quotas 🟡, so they do not measure school quality |
| 5 | [Electricity sales data book 2024](https://ceb.lk/front_img/img_reports/1763693550Sales_and_Generation_Data_Book_2024.pdf), CEB | Units sold, revenue, customer accounts, tariff type ✅ | CEB supply area, 2023 and 2024 ✅ | **Supply areas are not districts** and need their own geography (rule 5). LECO, the other supplier, serves parts of the west coast ❓ |
| 6 | [Drug treatment admissions 2025](https://www.nddcb.gov.lk/Docs/research/Annual_Statistical_Report_on_Treatment_Admissions_for_Drug_Use_Disorders.pdf), NDDCB | 6,030 admissions ✅ | District, 2025 ✅ | **27% have no district** ✅, and services are uneven. Recommend not mapping it |
| 7 | District secretariat reports, such as [Badulla](https://www.parliament.lk/uploads/businessdocs/english/22096_english_2025-07-09.pdf) | GN count, land area, villages, population by sector ✅ | DS division | Quality varies: the [Colombo report](https://www.parliament.lk/uploads/businessdocs/english/23853_english_2026-07-07.pdf) has a blank name and lists Colombo twice ✅. Use the handbooks instead |

## 3. Openly licensed sources

| # | Source | What it adds | Level and period | Licence | Caution |
|---|---|---|---|---|---|
| 8 | [FEWS NET food insecurity phases](https://data.humdata.org/dataset/lka-acute-food-insecurity-classification-historical) | Current and projected phase ✅ | 25 district-named areas; June, October and November 2026 ✅ | CC BY ✅ | Expert judgement. Only phases 1 and 2 appear ✅. New on HDX in November |
| 9 | [FAO livestock grid, 2020](https://data.apps.fao.org/catalog/dataset/3e5c7f9c-fedd-468e-8cb8-ad3443b4f545) | Modelled animal numbers 🟡 | About 10 km | CC BY 4.0 ✅ | Weaker than the official counts above. Low priority |
| 10 | [Global seagrass maps](https://doi.org/10.5281/zenodo.18612240) | Seagrass extent 🟡 | 10 m; 2019/20 and 2023/24 ✅ | CC BY 4.0 ✅ | Sri Lankan coverage not checked ❓ |
| 11 | [PSMSL tide gauge, Colombo](https://psmsl.org/data/obtaining/) | Monthly sea level ✅ | One place, in two gauge records: 2006 to 2016 and 2017 to 2024 ✅ | Citation requested ✅; no licence seen ❓ | Some months have missing days ✅. The two records must not simply be joined |
| 12 | [Lanka Through Time](https://zenodo.org/records/24427115) | Historical events, places and rulers with evidence notes 🟡 | Points and schematic boundaries | CC BY 4.0 ✅ | Its author marks some entries as drafts awaiting review ✅. A pointer, not a source |

## 4. Corrections to earlier notes

- **Road accidents by district** exist (handbook 12.2). The first December scan said they were not found.
- **Vehicles:** licences issued by DS division exist (9.2). The same scan said vehicles in use by district were not found. Licences issued are close to, but not the same as, vehicles in use ❓.
- **Aswesuma families by DS division** exist as counts (7.8). The November note proposed asking the Board for them. The drafted letter may no longer be needed.

## 5. Looked for and not found

- Landslides that happened, as open data ❌. NASA's landslide service returned errors today, so its Sri Lankan coverage is unknown ❓.
- Elephant deaths by district ❌. Press reports give wildlife zones only 🟡.
- Prison admissions by district ❌ (**found 2026-12-24**, see the [fourth scan](new-source-candidates-2026-12-24.md)) in the 2025 performance report (searched its text).
- Water Board connections by district ❌ in the 2023 annual report (searched its text). Handbook tables 12.10 and 12.11 fill this gap.
- Child nutrition by district as a table ❌. Press coverage says a yearly report exists 🟡.
- Phone towers or broadband by district ❌.
- The agriculture census: its preliminary report has moved to 31 March 2027 🟡.
- Epidemiology Unit reports: the site returned errors (500) ❌.

## 6. Suggested order

1. **Handbooks, 2025 edition, DS-level tables**: vehicles, Aswesuma, business places, schools, livestock and water. Leave out illness and maternal death tables. Start with one table across all 25 districts to test how consistent it is.
2. **Statistical Abstract 2025**, reusing the code written for the 2024 edition.
3. **Livestock bulletin** and **foreign employment**.
4. **University admissions.**
5. **Electricity**, only after deciding how to draw supply areas.

## Tests, method and limits

- **Matale handbook:** DS divisions add up to the printed totals in every column of tables 4.11, 6.2, 7.2 and 9.2 ✅. So does Monaragala 7.2 ✅.
- **Foreign employment:** 25 districts add up to all ten printed totals, and every row adds across ✅.
- **Milk 2024:** nine provinces add up to the printed 402,694,728 litres ✅.
- **Drug treatment:** districts plus "not reported" add up to 6,030 ✅.
- **Method:** web searches and direct requests on 23 December 2026. Overlap was checked by searching `docs/` and `catalog/`.
- **Not checked:** handbooks from 2010 to 2024 beyond opening the Matale 2015 contents; whether all chapters match in all districts; the terms of each official site.
- "No licence found" means I did not see one on the pages I opened, not that none exists.
