# Datasets from research papers (scan of 2026-12-23)

Datasets that researchers deposited alongside papers about Sri Lanka, plus global research datasets that cover it. It adds to the [November shortlist](new-source-candidates-2026-11-22.md), the [spatial catalogue](../spatial/discovery-catalogue.md) and the [literature scan](../literature-scan-2026-12-10.md). Nothing was ingested during the scan itself.

**Update, later on 2026-12-23:** items 1 to 4 are now private builds ([research panels](../../methods/research-panels.md)). Most of sections 2 and 3 are too ([research layers](../../methods/research-layers.md), which also lists what could not be fetched).

**Legend:** ✅ read or tested by me today · 🟡 stated by the source or a search result, not checked · ❌ not found or failed · ❓ assumption or open question.

## Short answer

Best finds, in order:

1. **Dengue by district, every week, 2010 to 2026.** We hold 20 weeks of 2026.
2. **Paddy by district and season, 1979 to 2026.** We hold two seasons.
3. **Dengue and leptospirosis by district, every month, 2007 to 2025**, already keyed to our p-codes. We hold no leptospirosis.
4. **GDP by province, 2013 to 2020**, total and by sector.
5. **Births by district, 1900 to 1954**, once access terms are confirmed.

**A researcher's CC BY licence does not settle the rights.** Items 1 to 3 repackage counts from the Epidemiology Unit and the Department of Census and Statistics (DCS), whose own terms remain unclear in our catalogue. Treat them as private or preview data until the lead decides (rule 4). They are also second-hand: provenance must reach the original bulletin, not stop at the deposit (rule 2).

## 1. Recommended

| # | Dataset | What it adds | Level and period | Deposit licence | Caution |
|---|---|---|---|---|---|
| 1 | [Weekly dengue and weather](https://doi.org/10.5281/zenodo.25038294) (Zenodo, v1.0) | 22,025 district-weeks, with method flags, and URL and sha256 for 918 source PDFs ✅ | District, weekly, 2010 to Nov 2026 ✅ | CC BY 4.0 ✅ | 6,394 rows are **rescaled** weekly counts and 128 are interpolated ✅, so some cases are fractions. Population is partly extrapolated ✅ |
| 2 | [District paddy statistics](https://doi.org/10.5281/zenodo.23039720) (Zenodo) | Extent, yield and some production from DCS; plus 405 published yield **standard errors**, 2015 to 2025 ✅ | District by season, 1979 to 2026 ✅ | CC BY 4.0 ✅ | Production is blank in 1,445 of 2,618 rows ✅. See the test below |
| 3 | [ENSO, dengue and leptospirosis](https://doi.org/10.5281/zenodo.22556273) (Zenodo) | First leptospirosis series; dengue, rainfall, NDVI ✅ | District, monthly, 2007 to 2025; 5,604 rows ✅ | CC BY 4.0 ✅ | No blanks in the case columns ✅, and 96 fewer rows than 25 full series, so missing months may be shown as zero or dropped ❓ |
| 4 | [DOSE v2.18](https://doi.org/10.5281/zenodo.24525752) (Zenodo; [paper](https://doi.org/10.1038/s41597-023-02323-8)) | Reported GDP, total and for agriculture, manufacturing and services | 9 provinces, 2013 to 2020; 72 rows ✅ | CC BY 4.0 ✅ | GADM area codes, so it needs a crosswalk (rule 5). Newer CBSL years are not in it ✅ |
| 5 | [Demography of Sri Lanka, 1900 to 1954](https://doi.org/10.5255/UKDA-SN-3454-1) (UK Data Service, Langford) | Births by sex and ethnic group; some deaths and causes; census age tables | 21 districts of the time, yearly 🟡 | ❓ One search summary says CC BY-SA 4.0; the official page was not read | Old spreadsheet files, one only partly recovered 🟡. Old districts need a crosswalk. Ethnicity: neutral handling (rule 12) |
| 6 | [Presidential results, 1982 to 2015](https://doi.org/10.7910/DVN/INHEGD) (Harvard Dataverse) | Eight results PDFs: 1982, 1988, 1994, 1999, 2005 (two), 2010, 2015 ✅ listed | One 2005 file is by district; other levels ❓ | CC0 ✅ | Not opened ❌. We hold 2024 only. Check against Election Commission copies |
| 7 | [Copernicus EMSR851](https://rapidmapping.emergency.copernicus.eu/EMSR851) (not a paper) | Flood extent (delineation) and building or road damage (grading) for Cyclone Ditwah | 21 mapped areas ✅ | Terms not read ❓ | A fourth flood source beside the three held. Only selected areas, not the island |
| 8 | [MOH, PHI and PHM areas of Puttalam](https://doi.org/10.17632/frj7sv7f85.1) (Mendeley Data) | Health area boundaries, shapefile and KML | One district, 10 March 2025 ✅ | CC BY 4.0 ✅ | We have no rights-cleared MOH list; this is one district. The page does not say who drew the lines ❓ |

### What I tested

- **Dengue (1) against our 2026 bulletin values:** all 500 comparable district-weeks match, on either the revised or the first-reported count ✅. Both come from the same bulletins, so this checks the transcription, not the true number of cases. Years before 2026 were not checked.
- **Paddy (2) against our Maha 2010/11 and Yala 2012 values:** 133 of 150 match within 0.5% for sown extent, harvested extent and yield ✅ (production not compared).
  - 14 differ, all Maha, in Hambantota, Moneragala, Ratnapura, Anuradhapura and Kurunegala. These adjoin the Uda Walawe and Mahaweli "H" schemes. Our table lists those schemes separately; the panel probably adds them to the districts ❓. Hambantota sown extent is 26,733 ha in ours and 36,084 ha in the panel. Decide on one definition before any series is shown.
  - 3 are Jaffna Yala, which we hold as zero and the panel leaves out.
  - The panel labels Maha by its **harvest year**: its "2011" is our `2010/11-maha`.
  - Spellings vary, and 74 district-season keys (Kilinochchi, Mahaweli "H") appear twice with different values ✅.

## 2. Useful map layers

Licence is as stated on the deposit ✅. Sri Lankan coverage was tested only where shown.

| Dataset | What it adds | Licence | Note |
|---|---|---|---|
| [Global coconut palm map 2020](https://doi.org/10.5281/zenodo.8128183) | Coconut land at 20 m, density at 1 km | CC BY 4.0 | Closed-canopy palms only, so likely low for home gardens ❓. Sri Lanka tile not checked ❓ |
| [Global Dam Tracker](https://doi.org/10.5281/zenodo.7616852) | Dam points, catchments and attributes | CC BY 4.0 | 75 Sri Lankan records ✅. Large dams, not village tanks |
| [Human-regulated water bodies](https://doi.org/10.5281/zenodo.14990098) | 0.96 million reservoirs worldwide, from 0.001 km² | CC BY 4.0 | May catch small tanks; Sri Lankan count not checked ❓ |
| [FIRED Sri Lanka v2](https://doi.org/10.25810/we06-1110.v2) | Burned-area **events** as polygons, Nov 2000 to Jul 2024 | CC BY 4.0 | Complements the fire points we hold |
| [Soil depth map](https://doi.org/10.17632/z4p8d2j2rt) | Soil depth, with a variance map | CC BY 4.0 | Companion to the soil maps we hold ❓ |
| [Mineral industries of the Indo-Pacific](https://doi.org/10.5066/P13YRCDU) (USGS) | Mines, plants and deposits | CC0 | Names Sri Lanka 🟡; rows not checked |
| [Rainfall from mobile-phone links](https://doi.org/10.4121/ed60bd81-cf48-4bbc-9934-ed730c5dbd5e) | 15-minute rainfall, about 2 km cells | CC BY 4.0 | Sep 2019 to Dec 2020 only. Good for storm studies, not climate |
| [Wetlands](https://doi.org/10.5281/zenodo.10068479) and [tidal flats](https://doi.org/10.5281/zenodo.8278382), 30 m | Yearly change, 2000 to 2022 | CC BY 4.0 | Global files: wetlands about 58 GB, tidal flats 4.3 GB |
| [Rainfall erosivity](https://doi.org/10.5281/zenodo.8036998) (GloREDa) | Monthly erosive force of rain, 1 km | CC BY 4.0 | Interpolated from 3,939 stations worldwide |

**Modelled, keep out of facts:** [GDP per person](https://doi.org/10.5281/zenodo.18429133) downscaled to small areas (1990 to 2024), [net migration](https://doi.org/10.5281/zenodo.7997134) (2000 to 2019), [GSM-GDP](https://doi.org/10.5281/zenodo.25039427) (2001 to 2025), [1 km rice yield](https://doi.org/10.5281/zenodo.17076060) (2012 to 2023) and [PM2.5 for Western Province](https://doi.org/10.5281/zenodo.21836775) (2025, from five ground stations). All CC BY 4.0. If ever used, label them as model output with their information floor (rule 7).

## 3. Worth a closer look

- [Irrigation vulnerability and drought by DS division](https://doi.org/10.7910/DVN/CTWKBY), CC0. Cites DS-level poverty (2002) and irrigated paddy (2005/06). Not opened ❌; old DS boundaries.
- [Suicide counts and rates, 1880 to 2015](https://doi.org/10.5523/bris.33zi7nudqqnlg2j5vyzflql8n6) (Bristol). Level and licence not confirmed ❌. Needs a sensitivity decision first.
- [Trade](https://doi.org/10.21950/OIUJSD) and [population](https://doi.org/10.21950/3ESG3U) of Ceylon, long national series (Federico and Tena), CC BY 4.0.
- [BRIGHT household survey 2024/25](https://doi.org/10.7910/DVN/FH0DSN), 6,850 households in every district 🟡. Custom terms, not read. Household records: aggregates only.
- [Water chemistry in kidney-disease areas](https://doi.org/10.6084/m9.figshare.5441875), [Jaffna groundwater](https://doi.org/10.6084/m9.figshare.12370550) and [metals in 67 village reservoirs](https://doi.org/10.6084/m9.figshare.29602458), CC BY 4.0. Small samples: they describe the sample points, not the districts.

## 4. Locked: ask the authors

- [Drought index (SPI-6) for 331 DS divisions, 1981 to 2024](https://doi.org/10.5281/zenodo.22181572). **The best DS-level find**, but the files are restricted ✅. Based on 62 weather stations.
- [Paddy land mapped from MODIS over several decades](https://doi.org/10.5281/zenodo.22665676). Restricted ✅.
- [Colombo heat, electricity use and building heights](https://doi.org/10.5281/zenodo.7245096). Embargoed ✅.

## 5. Checked and not recommended

- [Natural disasters 2015 to 2025](https://doi.org/10.6084/m9.figshare.31249120): free-text places, inconsistent years. DesInventar, already held, is better.
- [Yearly dengue by district](https://doi.org/10.6084/m9.figshare.33137750): superseded by item 1.
- [2022 protests](https://doi.org/10.17632/tjxvxtg2nz): the public files are three summary PDFs; no spatial file is listed ✅.
- [12.5 m elevation model](https://doi.org/10.17632/hzf2fpndpt): I expect it to be resampled 30 m data ❓, so no gain over the elevation we hold.
- Patient, survey-respondent and social-media records: personal or individual-level (rule 11). Kaggle copies: not opened, and the original source usually has to be found anyway.

## 6. Still not found

No open polygon inventory of the 2025 Ditwah landslides ❌ (a news report says the Arthur C. Clarke Institute mapped about 4,800 and plans to share them 🟡). No open village-tank inventory ❌ (a UCL paper describes a ministry database of 23,163 tanks 🟡). No national groundwater data with coordinates ❌. No Sri Lankan tea or rubber map confirmed ❌.

## 7. Suggested next steps

1. Snapshot 1 to 4 as private data and follow each back to its original bulletin. For dengue, use the 918 listed PDFs as the source and the panel as a cross-check.
2. Settle the Uda Walawe and Mahaweli "H" question before building a paddy series.
3. **Lead:** register with the UK Data Service if needed, and confirm the terms of item 5.
4. **Lead:** decide whether to ask the SPI-6 authors for access (letter not drafted).

## 8. Method and limits

- **DataCite** (which indexes Zenodo, Figshare, Mendeley Data, Dataverse, Dryad, PANGAEA and others): datasets with "Sri Lanka", "Sri Lankan", "Ceylon", "Colombo", "Kandy", "Jaffna", "Mahaweli" or "Kelani" in the title, plus "Sri Lanka" in the description. 6,303 records; 806 titles remained after removing duplicates, species records and obvious noise by keyword.
- The description search was **cut off** at about 4,000 of 7,737 records, and the keyword filter may have dropped something useful.
- About 80 records were looked up in detail. 35 topics were searched on Zenodo for global datasets, and OpenAlex for data papers. Papers with data only in a supplement or "on request" were mostly not covered.
- Harvard Dataverse refused automated reading, so its entries rest on DataCite metadata ❌. The Bristol page also failed ❌.
- Files were read in memory for testing and not kept. Papers themselves were not read in full.
