# Method: births, deaths and causes, private jobs, poverty, old forest and others

Built 2026-12-25 from [the fifth December source note](../research/sources/new-source-candidates-2026-12-24b.md).
Code: `pipeline/slf/district_tables_files.py` (downloads), `vital_tables.py` (births and deaths) and `district_tables.py` (the rest).
Rights: [memo](../research/rights/district-tables.md). Results: [QA reports](../qa/district-tables-2026-12-25/).
All output is private, `machine_extracted` and `downloads_only`. Nothing here is on the website.

## Commands (in `pipeline/`)

1. `uv run slf district-tables snapshot`: about 1,200 files, skipping those already held.
2. PDFs: `swift scripts/pdf_words.swift <pdf> data/build/district-tables/words/<dataset>/<pdf name>.tsv` (macOS).
3. Old Excel files: `uv run --no-project --with xlrd python -I scripts/xls_cells.py data/build/district-tables/cells/rgd-vital-statistics <files>`. The reader for this format is used only here, so it is not a dependency of the project.
4. `uv run slf district-tables build`, or `--only <dataset>`. Known gaps are printed; only a format error stops it.

**Typed figures.** Sixteen yearly tables from 1993 to 2003 exist only as pictures. An AI read fourteen by eye and two by text recognition into `data/build/district-tables/transcriptions/vital-statistics.csv` (second copy in `data/derived/district-tables/`). They are kept off Git. Without them, that part cannot be rebuilt.

Three files listed by the Registrar General are exact copies of others under another name, so they are held once.

## Births and deaths: which figure to use

| Question | Use | Years |
|---|---|---|
| Births or deaths in a district | `births_by_residence`, `deaths_by_residence`: where people **lived** | Births 1992 to 2018, 2021. Deaths 1992 to 2015, 2019 to 2022 |
| Rates for babies, small children and mothers | `infant_mortality_rate` and three others | 2012 to 2015, 2019 to 2022 |
| Age at death, cause of death, infant deaths | Counted where the death was **registered**. Do not compare districts: large hospitals draw deaths in | See the QA report |

- **Suicide, assault and disappearance** are built for the country only. District figures stay in the raw files until a health specialist has advised.
- **Codes change meaning.** Code 1-106 is "disappearance" until 2021 and "post Covid" in 2022. Such codes are named by their label. Labels are in `causes.parquet`.
- **Four printed figures are not used.** Puttalam is printed too high for births in 1993, deaths in 1992 and infant deaths in 1994: in each case the districts exceed the printed country total by the same margin. The birth weight table of 2008 is 270 grams below the years on both sides.
- **Dropped digits.** Reading some PDFs as text turns 11 into 1. A digit is put back only where total = men + women proves it. The QA report counts the repairs.

## Before using the others

| Dataset | Read this first |
|---|---|
| `private-employment-survey` | A postal survey. In 14 of 25 districts the three years differ by more than half, and these are marked `preferred = false` |
| `mpi-2019` | A sample survey. **Always show the 95% range** |
| `forest-tree-crops-1992` | Every table adds up, but some districts gain over 40% closed forest in nine years, which is hard to believe |
| `archaeology-monuments` | What has been declared by gazette, not all that exists |
| `expressway-traffic` | Trips, not vehicles. Country level |
| `climate-projections` | Not facts. Country only. Show several scenarios, with ranges |
| `soilgrids` | A world model. It ranks districts like our Sri Lankan soil map for acidity (0.87) but hardly for sand (0.14). Prefer the Sri Lankan map |
| `paddy-yield-errors` | Leaves out errors above 25%, so the weakest figures are missing. "Maha 2015" is taken as 2014/15, because that fits our paddy panel better (7.6% apart, against 12.8%) |
| `land-registry-documents` | A table only. Offices leave blanks and registry areas are not districts |
| `earthquakes-2016`, `colombo-heat-2020`, `low-pressure-tracks`, `inscriptions-index` | Points, cells, tracks and a list, without figures by place |

## Not built, on purpose

- **Central Bank tables** (bank branches, roads, health staff, school sizes): the server refuses our program, and we do not disguise it. Someone can download the eight files by hand from the [statistics page](https://www.cbsl.gov.lk/en/statistics/economic-and-social-statistics).
- **Climate starter kit:** held. Mostly global maps we already have; its cyclone and heat layers are new.
- **Vital statistics by ethnicity** (rule 12), month, sector and birth order: files held.
- **Average age at marriage before 2001 or 2002, and deaths by age before 2006:** mostly pictures, with no totals to check the ages at marriage against.
- **Causes of death 1992 to 1996:** another list of causes, not comparable without a conversion table.
- **Leishmaniasis:** the paper's tables do not list districts.
- **Restricted or embargoed sources** in the note: not requested.

These checks test arithmetic, not whether the figures are true. **No person has checked them.**
