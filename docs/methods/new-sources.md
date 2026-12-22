# Method: datasets from the December source scan

Built 2026-12-23 from [the source note](../research/sources/new-source-candidates-2026-12-23.md).
Code: `pipeline/slf/new_sources.py` (build) and `new_sources_files.py` (downloads).
Rights: [memo](../research/rights/new-sources.md). Results: [QA reports](../qa/new-sources-2026-12-23/).
All output is private, `machine_extracted` and `downloads_only`. Nothing here is on the website.

## Commands (in `pipeline/`)

1. `uv run slf new-sources gauges`: captures the river readings on show now. **Run it at least weekly**, because the source drops older readings.
2. `uv run slf new-sources snapshot`: fetches the files, about 3 GB, and skips those already held.
3. For each PDF: `swift scripts/pdf_words.swift <pdf> data/build/new-sources/words/<dataset>/<pdf name>.tsv` (macOS).
4. `uv run slf new-sources build`, or `--only <dataset>` for one. It stops with an error if a check fails.

## PDF tables

- Words are read with their position on the page, grouped into lines, and matched to places through `catalog/geographies/name-matches/new-sources.csv`. An unknown name is reported, never guessed.
- `n.a.` and empty cells become `not_available`. A dash is zero.
- Column labels for the crime, vehicle and library tables were checked by eye against page images. Crop columns were checked by position.
- Every printed total is recomputed. **Where the places do not add up to the printed national total, the national value is withheld** and the QA report gives both numbers. District values stay as printed.

## Places that are not districts

| Table | Place | Treatment |
|---|---|---|
| Grave crimes | 45 police divisions, 7 special units | Own ids (`LK-POL-…`). No boundary held; never added to a district |
| Marine fish | 15 fishing districts | Own ids (`LK-FD-…`), even where the name matches a district |
| Electors | 22 electoral districts, 160 polling divisions | Election Commission codes |
| Council staff | 24 municipal councils | Local authority codes |

## Points

River gauges, weather stations and markets are written as a list of points and a table of readings, each with the GN division the point stands in. **They are never presented as a value for that division.**

- **Gauges.** Captures are merged; the newest edit of a reading wins. A community copy of the department's readings supplies the year before our first capture. Nagalagam Street is read in feet and converted to metres. Rainfall is kept but must not be added up, because the source does not say which hours it covers. These are raw readings, not a flood warning.
- **Weather.** Values that failed NOAA's quality checks keep the flag.
- **Market prices.** Collected and estimated prices are in separate columns.

## Maps

- **PM2.5:** area mean of cells about 1 km wide. **Population by age and sex:** each 1 km cell is shared between GN divisions by land area, and published for DS divisions and larger only, because a 1 km cell cannot describe a GN division.
- **Road surface:** road length inside each GN division. **Power plants:** points inside each GN division.
- FAO floods, WorldPop and PM2.5 are model output and are marked `preferred: false`.

## Not built, on purpose

- Conflict events (UCDP): sensitive, with approximate locations; needs a lead decision (rule 12).
- Suicide tables on the police page: sensitive.
- IOM displacement (rights reserved), HeiGIT's Planet version (non-commercial), and land valuation at the Central Bank (the site refused the request, and it was not bypassed).
- Hydrological Annual 2021/22: file held, not read.
- Abstract tables 14.4 to 14.7, 15.3 and 15.4: files held, not read.
- Bus depots by SLTB region: the regions match no geography we hold.
- HydroATLAS values by district: basins cross districts, so only basin, river and lake tables are written.
