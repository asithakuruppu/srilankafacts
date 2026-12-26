# Incomes, jobs, industry and schools over time, weekly diseases and others (sixth scan, 2026-12-26)

Sources this project does not use yet, found after the [fifth scan](new-source-candidates-2026-12-24b.md) was ingested. **Update, same day:** 17 of the 21 were taken in; see the [method note](../../methods/archive-tables.md). Not taken: HIV clinic counts (14), Kayankerni water quality (19, download gone), Yala land cover (20, the files hold no maps) and the elephant paper (21).

**Legend:** ✅ read or tested by me today · 🟡 stated by the source or a search result, not checked · ❌ not found or failed · ❓ assumption or open question.

## Short answer

Best finds, in order:

1. **The statistics department's survey archive** ([Lanka Datta](https://nada.statistics.gov.lk)). Earlier scans dismissed it because its raw survey records are sold. But its pages also list 2,513 supporting files, of which 1,978 have a direct link, and every one I requested downloaded without an account ✅. They hold district tables on income, poverty, jobs, industry and schools, some from around 1990. We hold income poverty for 2019 only and the labour survey for 2024 only.
2. **Weekly counts of up to 12 diseases by district**, from the end of 2006 to 2020. We hold only dengue and leptospirosis.
3. **People killed or injured by wild elephants, by district** (compensation cases). Earlier scans found nothing by district.
4. **Cinnamon, pepper and other spice crops by district**, 2010 and 2014. Earlier scans found none beyond the 2002 estates.
5. **Legal aid use** at about 85 local centres, 2024.

**Rights:** I found no open licence for the government sources. Treat them as private data until the lead decides (rule 4).

## 1. District tables in the survey archive

Links open the page that lists each survey's files.

| # | Survey | What it adds | Years with district tables | Caution |
|---|---|---|---|---|
| 1 | Household income and expenditure: [1990/91](https://nada.statistics.gov.lk/index.php/catalog/31/related-materials), [1995/96](https://nada.statistics.gov.lk/index.php/catalog/33/related-materials), [2009/10](https://nada.statistics.gov.lk/index.php/catalog/36/related-materials) | Household income, spending, inequality. The 2009/10 report has over 50 pages of district tables, including poverty, housing, phones, travel to school and illness ✅ | 1990/91, 1995/96, 2009/10 ✅ | Rupees of different years: adjust for prices before comparing. 1990/91 and 1995/96 cover 17 districts, without the north and east ✅. The 1990/91 text is badly scanned ✅ |
| 2 | Labour force: [2002](https://nada.statistics.gov.lk/index.php/catalog/17/related-materials), [2004](https://nada.statistics.gov.lk/index.php/catalog/19/related-materials), [2006](https://nada.statistics.gov.lk/index.php/catalog/336/related-materials), [2012](https://nada.statistics.gov.lk/index.php/catalog/27/related-materials) and others | Unemployment, participation, type of work | 2002, 2004 and 2006 opened ✅; annual reports for 2008, 2009, 2011 to 2014, 2020, 2021 and 2023 listed 🟡 | Early years leave out the north and east ✅. The working-age definition may have changed ❓ |
| 3 | Annual Survey of Industries: [2006](https://nada.statistics.gov.lk/index.php/catalog/193/related-materials), [2007](https://nada.statistics.gov.lk/index.php/catalog/194/related-materials), [2008](https://nada.statistics.gov.lk/index.php/catalog/195/related-materials) | Factories, workers, wages, output and value added ✅ | 2006 to 2008 ✅ | **Do not show as a trend.** Colombo's value added falls from Rs. 432 billion to Rs. 223 billion in one year ✅, which looks like a change in the survey ❓ |
| 4 | School census: [2006](https://nada.statistics.gov.lk/index.php/catalog/208/related-materials), [2007](https://nada.statistics.gov.lk/index.php/catalog/209/related-materials), [2008](https://nada.statistics.gov.lk/index.php/catalog/210/related-materials) | Schools, pupils and teachers by many features, plus **private schools** and pirivenas (Buddhist monastic schools) ✅ | 2006 to 2008; some rates 1991 to 2007 ✅ | Provisional ✅. Some enrolment rates are above 150%, so the population figures behind them were poor ✅ |
| 5 | [Demographic and Health Survey 2006/07](https://nada.statistics.gov.lk/index.php/catalog/45/related-materials) | One bulletin per district: water, toilets, household goods, child and maternal health. A baseline for the 2016 survey we hold | 19 districts listed; Colombo opened ✅ | Provisional. No Northern Province; the list shows Ratnapura twice and no Gampaha ✅ |
| 6 | [Agriculture household survey 1988/89](https://nada.statistics.gov.lk/index.php/catalog/39/related-materials) | Farm households and labour | Up to 18 district names per table ✅ | Old scan; numbers need checking by eye |
| 7 | [Child Activity Survey 2009](https://nada.statistics.gov.lk/index.php/catalog/245/related-materials) | Schooling and child work | About 20 districts ✅ | Some groups are tiny. **I recommend national figures only for child labour** until a specialist advises |
| 8 | [Marriages 1993](https://nada.statistics.gov.lk/index.php/catalog/375/related-materials) and other years | Marriages by type and district | 1993 files listed 🟡 | Titles are listed for 1992 to 2003, but most have no file ✅ |

The archive also has births and deaths tables for 1992 to 2003. These look like the Registrar General's tables we already hold, and the two I opened are pictures ✅. They might fill single gaps.

**Correction to the fifth scan:** it said the industry survey table by district opened as a questionnaire. The real tables are there (row 3).

## 2. Other official figures by place

| # | Source | What it adds | Level and period | Caution |
|---|---|---|---|---|
| 9 | [Weekly notified diseases](https://github.com/SMART-Research/DISC) (DISC, University of Sri Jayewardenepura authors), copied from the Epidemiology Unit's weekly reports | Dysentery, typhoid, typhus, hepatitis, food poisoning, encephalitis and rabies; later also chickenpox, meningitis and leishmaniasis ✅ | 25 districts plus Kalmunai; 730 weeks, December 2006 to December 2020 ✅ | Software licence (GPL-3) ✅; the official reports have their own unknown terms ❓. **2016 dates are probably one week early** (see tests) |
| 10 | Wildlife Department reports [2024](https://www.parliament.lk/uploads/documents/paperspresented/1760331579006998.pdf) and [2023](https://www.parliament.lk/uploads/documents/paperspresented/1734493119099693.pdf) | Compensation cases for deaths, injuries and property damage ✅ | 19 districts in 2024, 20 in 2023 ✅ | Counts compensation, not all incidents. Includes two crocodile deaths. Many amounts are garbled when read as text; use the counts ✅ |
| 11 | Export Agriculture reports [2014](https://www.parliament.lk/uploads/documents/paperspresented/performance-report-department-of-export-agriculture-2014.pdf) and [2010](https://www.parliament.lk/uploads/documents/paperspresented/administration_report_department_of_export_agriculture_2010.pdf) | Hectares of 13 crops, including cinnamon, pepper, cloves, cardamom and coffee ✅ | 14 districts plus "other", 2010 and 2014 ✅ | Estimates, marked provisional, built partly on the 2002 census ✅ |
| 12 | [Legal Aid Commission 2024](https://www.parliament.lk/uploads/businessdocs/english/24033_english_2026-07-24.pdf) | People given legal advice, first-time and repeat ✅ | About 85 centres, 2024 ✅ | Centres, not districts. Place them on the map; do not divide by district population |
| 13 | Pensions Department [2024](https://www.parliament.lk/uploads/businessdocs/english/22387_english_2025-09-09.pdf) and [2023](https://www.parliament.lk/uploads/documents/paperspresented/1728987258061066.pdf) | Government pensioners and **the amount paid** ✅ | 25 districts and abroad, each December ✅ | We already hold pensioner counts from the district handbooks; the payments are new |
| 14 | [HIV and STD programme 2023](https://aidscontrol.gov.lk/images/publications/annual_reports/2023/NSACP_Annual_report_2023__Final_draft-2662024.pdf) | Clinic counts, 2021 to 2023 ✅ | Clinic ✅ | **Recommend not using by place.** Many cells hold only a few people |

## 3. Openly licensed sources

| # | Source | What it adds | Level and period | Licence | Caution |
|---|---|---|---|---|---|
| 15 | [Causes of forest loss](https://doi.org/10.5281/zenodo.19485190), World Resources Institute and Google | Main cause of tree loss: farming, logging, fire, settlement and others ✅ | 1 km, 2001 to 2025 ✅ | CC BY 4.0 ✅ | Worldwide model; explains the forest-loss map we hold |
| 16 | [Aqueduct 4.0](https://www.wri.org/data/aqueduct-global-maps-40-data) | Water stress, drought and flood risk 🟡 | River basin 🟡; 262 MB ✅ | CC BY 4.0 🟡 | Coarse for a small island ❓ |
| 17 | [Chinese-financed projects](https://github.com/aiddata/gcdf-geospatial-data), AidData | Shapes of roads, ports and other projects 🟡 | Project, 2000 to 2021 ✅ | ODC-By; shapes from OpenStreetMap are ODbL, which requires sharing alike ✅ | I did not finish the 496 MB download, so the number in Sri Lanka was unknown (**found on ingest: 143**). Needs neutral wording |
| 18 | [Karainagar groundwater](https://doi.org/10.5285/ba22d53b-4eee-48a1-b6f3-653d252c0358) | Water level, salinity and acidity in 36 wells 🟡 | One island off Jaffna, 2019 to 2024 🟡 | UK Open Government Licence ✅ | Extends the Jaffna groundwater we hold |
| 19 | [Kayankerni water quality](https://doi.org/10.14466/cefasdatahub.200) | Monthly river and sea water quality 🟡 | One marine sanctuary, 2024 to 2025 🟡 | UK Open Government Licence ✅ | One place, one year |
| 20 | [Yala land cover](https://doi.org/10.6084/m9.figshare.28942187) | Land-cover change from satellite 🟡 | One national park, 2000 to 2022 🟡 | CC BY 4.0 ✅ | We hold island-wide land cover already |
| 21 | [Factors driving human–elephant conflict](https://doi.org/10.1007/s10531-024-02903-z) (paper) | Causes of elephant deaths, 2015 to 2023 🟡 | Not checked ❓ | CC BY 4.0 ✅ | The publisher's page refused my program ❌ |

## 4. Looked for and not found

- **Liquor licences by district** ❌: no table in the Excise Department's 2024 report.
- **Post offices** ❌: the 2024 report has a chart by postal division, not a table by district.
- **Forest offences or forest cover by district** ❌ in the 2024 and 2025 Forest Department reports.
- **Jobs in export processing zones by zone** ❌ in the Board of Investment's 2024 report. 47 of its 138 pages have no readable text.
- **Water connections by district** ❌ in the 2023 Water Board and 2024 ministry reports. 59 of 126 Water Board pages have no readable text.
- **Farm tanks and farmer groups by district** ❌ in the 2024 Agrarian Development report.
- **Samurdhi loans by district** ❌. The 2024 report has district tables only on small programme budgets and community groups.
- **Tuberculosis and leprosy by district** ❌. News reports give a few districts; the leprosy site did not answer.
- **Cancer by district** ❌ and **2024 child nutrition by district** ❌: reports exist 🟡, but I found no table.
- **Mapped landslides from Cyclone Ditwah** ❌. A paper uses 142 locations from the national building research office 🟡, with no public file found.
- **Could not open:** Family Health Bureau reports 2004 to 2014 on the Kelaniya University site (no answer), vocational training bulletins (404), the Epidemiology Unit (500) and Harvard Dataverse (refused).

## 5. Suggested order

1. **Weekly diseases (9).** Ready-made files, already tested. Fix the 2016 dates first.
2. **Income, poverty and labour surveys (1, 2).** The largest gain for showing change over time.
3. **School census (4)** and **health survey 2006/07 (5)** as baselines for data we hold.
4. **Elephant compensation (10), spice crops (11), legal aid (12) and pensions (13).** Small and quick.
5. **Industry (3)** as separate years, and **causes of forest loss (15)**.

## Tests, method and limits

| Check | Result ✅ |
|---|---|
| Weekly dengue against the separate panel we hold, 2010 to 2020 (24 districts; Ampara left out because its area differs) | Outside 2016, 11,539 of 11,605 district-weeks are identical (99.4%) |
| The same check for 2016 | Only 120 of 1,221 match. Shifting one week brings it to 1,197. The new file is probably the one that is wrong: it uses the week starting 19 December 2015 twice ✅, which would push 2016 a week early ❓ |
| Other diseases in that file | Not checked against another source |
| Industry 2006, 2007 and 2008 | Districts add up to the printed establishments and workers, within 2 people |
| Schools 2006 | 25 districts add up to 9,714 schools; private schools add up in all ten columns |
| Pensioners 2023 and 2024 | Districts plus abroad add up: 704,795 and 725,282 |
| Elephant compensation 2024 | Deaths add up to 157 |
| Legal aid 2024 | Printed total 127,028 (34,296 first visits and 92,732 repeats); centres not added up |
| Spice crops 2014 | Cinnamon (31,867 ha) and pepper (32,291 ha) add up; the other crops were not added up |

- These sums test the tables' arithmetic, not whether the figures are true. Survey percentages cannot be checked this way.
- **Method:** about 30 web searches; all 401 entries in the survey archive listed, and the file lists of 331 of them read (yearly employment and paddy surveys skipped); about 60 PDFs searched by program for pages naming 14 or more districts. That method misses pictures, badly scanned pages and tables with fewer districts.
- **Overlap** was checked by searching `docs/` and `catalog/`.
- "No licence found" means I did not see one on the pages I opened, not that none exists.
