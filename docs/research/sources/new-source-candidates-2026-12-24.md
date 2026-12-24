# Where public employees live and work, child nutrition, child protection and others (fourth scan, 2026-12-24)

Sources this project does not use yet, found after the [third scan](new-source-candidates-2026-12-23c.md) was ingested. **Update, same day:** seven of the twelve are now ingested as private data, see [the method note](../../methods/recorded-tables.md). Three points below were wrong or incomplete and are corrected there and marked here.

**Legend:** ✅ read or tested by me today · 🟡 stated by the source or a search result, not checked · ❌ not found or failed · ❓ assumption or open question.

## Short answer

Best finds, in order:

1. **Public employment censuses.** The 2016 report has a full table of the district where public employees live against the district where they work. Our earlier notes found no measured home-to-work data for Sri Lanka.
2. **Demographic and Health Survey 2016.** Child stunting, wasting and underweight by district. The third scan listed child nutrition as not found.
3. **Child protection complaints by district**, in yearly files from 2010.
4. **Prison admissions by district**, in yearly volumes covering up to 2023. The second scan listed this as not found.
5. **Rice map at 10 m**, with single and double cropping. Openly licensed.

**Rights:** I found no open licence for the first four. Two of the sites say "All rights reserved" ✅. Treat them as private data until the lead decides (rule 4).

## 1. Official figures by district

| # | Source | What it adds | Level and period | Caution |
|---|---|---|---|---|
| 1 | [Census of Public and Semi Government Sector Employment](https://www.statistics.gov.lk/PublicEmployment/StaticalInformation/CensusReports), DCS. Main file: [2016 final report](https://www.statistics.gov.lk/Resource/en/PublicEmployment/census_reports/FinalReport2016.pdf) | Employees by district of work, district of residence, and **both together** (tables 21 to 23); main mode of travel, national (table 24) ✅ | 25 districts, 2016 ✅ | Public employees only, 1.1 million people ✅. "Permanent residence" is **not** proof of daily travel: some people board near work ❓. 5.9% gave no district ✅ |
| 1b | Same series: 1951, 1980, 1985, 1990, 1994, 1998, 2002 and 2006 final reports, and a [2024 preliminary report](https://www.statistics.gov.lk/Resource/en/PublicEmployment/census_reports/EmpCen2024_Preliminary_Report.pdf) | Change over 65 years | District content of the older reports not checked ❓ | All eight older files download ✅. **Corrected:** I wrote that six did not open. My downloads had been cut off; the complete files open, and all from 1980 on have district tables ✅. The 2006 report also shows where employees **stay to travel to work** against where they work ✅. The 2024 district tables cover **regional administration staff**, not all employees ✅ |
| 2 | [Demographic and Health Survey 2016](https://www.aidsdatahub.org/sites/default/files/resource/srilanka-dhs-2016.pdf), DCS and Ministry of Health (copy on AIDS Data Hub) | Stunting, wasting, underweight; birth weight, antenatal care, vaccination, contraception, tobacco and more ✅ | District, 2016 ✅. Charts compare districts with 2006, without the Northern Province ✅ | A sample survey: small districts rest on few children (**corrected:** Mullaitivu 36, Mannar 41; Vavuniya has 64) ✅, so show uncertainty. The illness tables (16.2 to 16.6) give the **ages of people who are ill**, not how common the illness is ✅ |
| 3 | [Child protection complaints](https://childprotection.gov.lk/index.php/en/resource-centre/statistics-3), National Child Protection Authority | Complaints received; type of complaint, national ✅ | District in 2017, 2020, 2023, 2024 and 2025 ✅; monthly in the last three. Files listed for 2010 to 2025, and to October 2026 ✅ | **Complaints, not how much abuse happens.** The 2010, 2014 and 2022 files are pictures and need text recognition ✅. The district total for 2025 (10,825) differs from the category total (10,455) ✅ |
| 4 | [Prison statistics](http://prisons.gov.lk/web/en/statistics-information-en/), Department of Prisons | Convicted and unconvicted admissions by district and by prison ✅ (contents list) | District, yearly to 2023 ✅. Volumes listed under 2013 to 2024; each covers the years before it ✅ | I read the contents list, not the district values. Tables on ethnicity and religion need care (rule 12). A [2026 newspaper report](https://www.sundaytimes.lk/260712/news/fine-defaulters-fuel-prison-bulge-648876.html) says these volumes have stopped 🟡 |
| 5 | [Computer literacy bulletin 2024](https://www.statistics.gov.lk/Resource/en/ComputerLiteracy/Bulletins/AnnualBuletinComputerLiteracy-2024.pdf), DCS | Computer ownership and literacy ✅ | **Province** only, 2022 to 2024 ✅ | No district table in this file ✅ |

### What the 2016 table shows

- **26% of public employees who gave a home district work in a different one** (275,910 of 1,043,437) ✅.
- **In Colombo it is 58%:** 123,688 of 213,549 have their permanent home elsewhere, most often Gampaha (37,686) and Kalutara (23,486) ✅.

These are my calculations from table 23.

## 2. Openly licensed or global sources

| # | Source | What it adds | Level and period | Licence | Caution |
|---|---|---|---|---|---|
| 6 | [Open-SARice-10](https://doi.org/10.5281/zenodo.20923150) | Rice land, cropped once or twice a year ✅ | 10 m, 2021 ✅ | CC BY 4.0 ✅ | My rough count is 529,000 ha: 415,000 twice, 114,000 once ✅. Compare with DCS before use |
| 7 | [Rice in South and Southeast Asia](https://doi.org/10.5281/zenodo.21349862) | Rice land and cropping, for change over time 🟡 | 30 m; 1995, 2005, 2015, 2024 ✅ | CC BY 4.0 ✅ | Files of about 0.5 GB each ✅. **Checked later: Sri Lanka is not covered** ❌. The authors report 84% to 88% accuracy ✅ |
| 8 | [Ditwah landslide layer](https://ihp-wins.unesco.org/dataset/cyclone-ditwah-and-floods-in-sri-lanka-november-2025), UNESCO | Cells marked as landslide ✅ | About 11 m; central highlands and south, not the whole island ✅ | CC BY-SA ✅ | About 22 km² marked ✅. **No method is given** on the page ✅. Official counts differ: 1,991 events 🟡 or more than 1,800 🟡 |
| 9 | [Open Buildings 2.5D Temporal](https://sites.research.google/gr/open-buildings/temporal/), Google | Buildings and their height, **every year** 🟡 | About 4 m, 2016 to 2023 🟡 | CC BY 4.0 or ODbL ✅ | Covers Sri Lanka ✅, but a single tile is up to 10 GB for one year. Model output |
| 10 | [Satellite embeddings](https://registry.opendata.aws/aef-source/) (AlphaEarth), Google | A ready-made vector for every 10 m of land | Yearly; folders for 2017 to 2025 exist ✅ | CC BY 4.0 🟡 | Already an idea in our architecture documents. New here: a public copy needing no account 🟡. Hard to explain to readers (rule 13) |
| 11 | [Global Integrated Power Tracker](https://globalenergymonitor.org/projects/global-integrated-power-tracker/download-data/) | Newer power plants; our list stops at 2017 | Points 🟡 | CC BY 4.0 🟡 | Download needs a form, so **the lead would have to request it** |
| 12 | [FAO household survey](https://data.humdata.org/dataset/fao-diem-monitoring-system-household-surveys-aggregated-data) (DIEM) | Food security of farm households ✅ | Named by province, one survey round; 25 rows ✅ | CC BY 4.0 plus FAO terms ✅ | Low priority |

## 3. Recommend not using

- **Leopard identity records** (GitHub): could reveal where a threatened animal lives.
- **Aswesuma household lists:** named people (rule 11; already recorded).
- **HeiGIT's newer road surface data** and the **GAR15 exposure data:** non-commercial terms ✅.
- **BRIGHT household survey 2025** (IFPRI): custom terms, and the page refused my request ❌.

## 4. Looked for and not found

- **Court backlog by court:** the Ministry of Justice files that search results list are gone (404) ❌.
- **Export crops by district:** not in the 2024 reports of the Export Agriculture or Cinnamon departments (searched the text) ❌. An older compilation at the agrarian research institute has them 🟡, but its server did not answer ❌.
- **Vocational training by district:** the bulletin exists 🟡; both links failed (404) ❌.
- **Water connections by district:** the 2023 Water Board report is organised by its own regions; I found no district table ❌.
- **Tuberculosis, HIV and nutrition month figures by district:** the health sites refused or did not answer automated requests, or the reports I opened had none ❌.
- **Road deaths by police division** and **elephant deaths by district** ❌. News reports give elephant deaths by wildlife zone 🟡.
- **Forest cover by district from the Forest Department** ❌ and **welfare families by district for 2025** ❌.
- **1981 census tables** as files ❌. The government data archive lists the raw records 🟡.
- **Still blocked or down:** crop maps (MapSPAM, 403), the EU urban centre database (service notice), the Epidemiology Unit (403). The coral atlas opens ✅, but I did not find out whether its data can be downloaded without an account ❓.

## 5. Suggested order

1. **2016 home-to-work table**, then the older employment censuses for change since 1951.
2. **Health survey 2016**, nutrition tables first, shown with sample sizes.
3. **Rice map 2021**, which can be checked against our paddy statistics.
4. **Child protection and prison figures**, only after the lead agrees the wording. Both measure what authorities recorded, not what happened.

## Tests, method and limits

- **Home-to-work table:** all 25 district rows add up to their printed totals. The home-district columns fall short by 626 people in all, exactly the number the report lists as working in other countries ✅.
- **Child protection:** districts plus the "unknown" or "not verified" row add up to the printed total in 2024 (8,192) and 2025 (10,825); in 2017 the 25 districts alone do (9,014) ✅.
- **Health survey:** read from the report's text. I have not matched every number in the nutrition table to its district name.
- These sums test the tables' arithmetic, not whether the figures are true.
- **Method:** about 25 web searches, plus listings from HDX, data.gov.lk (145 datasets, mostly 2006 to 2018), DataCite (400 of 1,913 matches), Zenodo (25 most recent of 476) and one GitHub account. Overlap was checked by searching `docs/` and `catalog/`.
- "No licence found" means I did not see one on the pages I opened, not that none exists.
