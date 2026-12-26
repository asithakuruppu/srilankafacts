# Method: incomes, jobs, diseases, schools and others from the sixth scan

Built 2026-12-26 from [the sixth December source note](../research/sources/new-source-candidates-2026-12-26.md).
Code: `pipeline/slf/archive_tables_files.py` (downloads), `archive_surveys.py` (household surveys) and `archive_tables.py` (the rest).
Rights: [memo](../research/rights/archive-tables.md). Results: [QA reports](../qa/archive-tables-2026-12-26/).
All output is private, `machine_extracted` and `downloads_only`. Nothing here is on the website.

## Commands (in `pipeline/`)

1. `uv run slf archive-tables snapshot`: about 800 files and 1.2 GB, skipping those already held.
2. PDFs: `swift scripts/pdf_words.swift <pdf> data/build/archive-tables/words/<dataset>/<pdf name>.tsv` (macOS).
3. `uv run slf archive-tables build`, or `--only <dataset>`. Known gaps are printed; only a format error stops it.

## How rows are read

- A row counts only if the district name is followed by exactly the expected number of cells. A row with a missing cell is reported, never shifted. (Exception: participation rates of 2012 and 2013, which have a chart beside them.)
- A damaged or starred cell has no value. It is not guessed.
- Where a table allows it, the figures are tested: districts add up to the country, parts add up to the whole, printed shares fit the counts.

## Before using each dataset

| Dataset | Read this first |
|---|---|
| `notified-diseases-weekly` | See "Weekly diseases" below |
| `hies-district-tables` | Rupees are not adjusted for prices. 1990/91 and 1995/96 leave out the north and east, so the country figure is not the same area as in 2009/10. The poverty line of 2009/10 is not the one used in 2019 |
| `lfs-district-tables` | Ages 10 and over until 2013, 15 and over from 2014. Do not join them into one line. Small districts jump by chance |
| `school-census-2006-2008` | Provisional. Many enrolment rates are above 100, because the population figures behind them were poor. The 2007 scan loses four districts in one table |
| `dhs-2006` | Provisional. 19 districts: no Gampaha bulletin, no Northern Province |
| `industry-survey` | **Not a trend.** Colombo's value added falls from Rs. 432 to 223 billion in one year |
| `elephant-compensation` | Payments made in the year, not all incidents. Two deaths in 2024 were caused by crocodiles |
| `export-crops` | Estimates that start from 2002 and add new planting, so growth is partly built in |
| `pension-payments` | The district handbooks count only about 55% as many pensioners in the typical district (2024). They probably leave out some groups; I did not find which |
| `legal-aid-2024` | By centre, not by district. Not on the map yet |
| `marriages-1993` | By law of marriage and place of registration. Not a count of communities |
| `agriculture-households-1988` | Only rows proved by their own sums: 16 districts, and no country total |
| `child-activity-2009` | Country only, on purpose |
| `forest-loss-drivers` | A world model on 1 km cells. It gives the main cause in a cell, not the forest lost. Marked `preferred = false` |
| `aqueduct-water-risk`, `aiddata-chinese-finance` | Map layers, without figures by place |
| `karainagar-groundwater` | Household wells: never show exact positions |

## Weekly diseases

- **Copied by others.** Researchers copied the official bulletins by program. We did not check the bulletins themselves: that site returned errors.
- **Dates.** Every week of 2016 is dated a week early in the file. Dengue shows this: moved by one week, it fits our other weekly source. File `2015_53` repeats `2015_52` and file `2016_53` has no free week, so neither is used, and the week of 26 December 2015 is missing.
- **Checks.** Dengue equals our weekly panel in 13,273 of 13,388 district-weeks. Leptospirosis is within 10% of our monthly panel in 89% of 325 district-years, and 1.6% higher in all. The other diseases have no second source.
- **Reporting changes.** Fewer cases can mean less testing, above all in 2020.

## Not built, on purpose

- **HIV and STD clinic counts:** many cells hold a few people.
- **Child labour by district:** rests on very few children. It stays in the raw file until a specialist has advised.
- **Yala land cover:** the open files hold only method tables, not the maps.
- **Kayankerni water quality:** the download page is gone (404).
- **Causes of elephant deaths** (paper): the publisher's site refused our program.
- **Rupee amounts of elephant compensation:** garbled in the 2024 file.
- **Household survey reports of 2005 and 2012/13:** held; their only tables by district describe the sample.

These checks test arithmetic, not whether the figures are true. **No person has checked them.**
