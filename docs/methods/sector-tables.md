# Method: fisheries, tea, mines, older censuses and others

Built 2026-12-24 from [the third December source note](../research/sources/new-source-candidates-2026-12-23c.md).
Code: `pipeline/slf/sector_tables_files.py` (downloads) and `sector_tables.py` (build).
Rights: [memo](../research/rights/sector-tables.md). Results: [QA reports](../qa/sector-tables-2026-12-24/).
All output is private, `machine_extracted` and `downloads_only`. Nothing here is on the website.

## Commands (in `pipeline/`)

1. `uv run slf sector-tables snapshot`: about 130 files and 300 MB, skipping those already held.
2. For each PDF except those of the 1971 census: `swift scripts/pdf_words.swift <pdf> data/build/sector-tables/words/<dataset>/<pdf name>.tsv` (macOS).
3. `uv run slf sector-tables build`, or `--only <dataset>`. Known gaps are printed; only a format error stops it.

## Rules used in every table

- An empty cell is placed by its position on the page and kept as not available. A dash is zero, except where a zero is impossible (sea fishers and households).
- Every printed total is recomputed. If the places do not add up to it, the total is withheld and the QA report gives both numbers.
- An unknown place name is reported, never guessed.

## What to know before using each one

| Dataset | Read this first |
|---|---|
| `fisheries-statistics` | Nine editions; the newest figure wins. Sea tables use the 15 **fishing districts** (`LK-FD-…`), never joined to districts of the same name. Read from a community copy, because the ministry's links did not answer |
| `tea-smallholdings` | 2005 is a census, 2024 an updated land register. **Not a trend** |
| `mine-contamination` | **A place without a row is not listed, not safe.** Preliminary at the source. Not to be displayed until the lead has agreed the safety wording |
| `rubber-planting` | Smallholders' planting in 2024 only |
| `crop-plan-2026` | **Targets, not harvests** |
| `census-2001-district-tables` | **18 districts.** Seven northern and eastern districts were not fully counted. The printed total is for the 18 and is not stored as Sri Lanka |
| `census-1971-district-tables` | The 22 districts of 1971, with their own ids (`LK-D71-…`). Read from scans by an AI |
| `agriculture-census-2002` | Estates and very small holdings only. The main smallholding tables are not online, so nothing here is a district total. Acres |
| `disaster-displacement` | National. Movements, not people. Small events are recorded more fully in recent years |
| `port-activity` | Tables by port, not values of a place. Tonnes are model estimates |
| `seagrass-mapping-2026` | One national figure |
| `colombo-flood-buildings-2025` | An AI prediction from one image. Area totals only, never a building; places with fewer than 10 examined buildings are left out |
| `oil-palm-2019` | **Do not use by district.** About half the mapped area lies in the coconut districts |
| `agrarian-service-areas` | Shapes and a table of overlaps with GN divisions. Owner unknown; not an official crosswalk |

## Census of 2001

The official PDFs were downloaded from the statistics department and read directly. A community copy supplied the column names and a second reading. For the 18 districts the two agree on every figure compared (35 tables; the disability table has no district names in the copy). For the northern districts the copy is mixed up: it gives Kilinochchi's figures to Mannar. Do not use the copy for them.

Counts and percentages are separate indicators (`census01_…` and `census01_…_share`). A printed percentage is left out where the count is given. They are not joined to the 2012 and 2024 indicators, because the categories differ and have not been compared.

## Census of 1971

An AI model read the tables from page scans, in the community copy. An AI agent then compared the eight tables built here with the page images by eye and found no difference. **No person has checked them.** Two figures are wrong in the printed report itself and are withheld: Trincomalee's urban population and the number who had left Kalutara.

## An error found in a table already held

Statistical Abstract **2024**, table 5.34, swaps the 2020 sea-fish catch of Jaffna and Kilinochchi. The ministry's bulletins and the 2025 Abstract both give Jaffna 32,450 and Kilinochchi 6,910 tonnes. Of 171 district figures found in both sources, 165 are equal.

## Not built, on purpose

- **Irrigation schemes:** the Irrigation Department marks the layer "for official use". Not fetched; ask first.
- **Minor tanks:** held, not built. 5,205 of 5,996 shapes are in Kurunegala, so it is not a national count.
- **2001 tables with no districts:** age by sex, and causes of disability (eight files held).
- **2001 population growth:** repeats figures already held for the history.
- **1971 moves between each pair of districts:** the copy holds 10 of 22 columns.
- **Fisheries:** tanks, ice plants, and catch by kind of fish and district (printed sideways). Files held.
- **Crop plan:** about 70 pages of targets for vegetables, fruit and field crops. File held.
