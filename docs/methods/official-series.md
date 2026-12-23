# Method: official yearly series and change over time

Built 2026-12-23 from [the second December source note](../research/sources/new-source-candidates-2026-12-23b.md).
Code: `pipeline/slf/official_series_files.py` (downloads), `handbooks.py` (table reader), `official_series.py` (build), `official_series_changes.py` (change).
Rights: [memo](../research/rights/official-series.md). Results: [QA reports](../qa/official-series-2026-12-23/), [what changed](../research/official-series-changes-2026-12-23.md).
All output is private and `machine_extracted`. Nothing here is on the website.

## Commands (in `pipeline/`)

1. `uv run slf official-series snapshot`: about 2,000 files, skipping those already held.
2. For each PDF: `swift scripts/pdf_words.swift <pdf> data/build/official-series/words/<dataset>/<pdf name>.tsv` (macOS). For the electricity books, `swift scripts/pdf_pages.swift` into `data/build/official-series/pages/ceb-electricity-sales/sales-<year>/`.
3. `uv run slf official-series build`, or `--only <dataset>`. Known gaps are printed; only a format error stops it.
4. `uv run slf official-series changes`: compares the first and last usable years.

## District handbooks

- An edition gives figures for the year before it (the 2025 edition is 2024).
- Names are matched only through `catalog/geographies/name-matches/dcs-handbooks-ds.csv`, within the district. Text that is not a known name stops the table.
- A table is refused if names and rows of numbers differ in count, or if it leaves out divisions and has no printed total that proves the rest. It is never partly guessed.
- Every column is added up against the printed total. Where they differ, the total is withheld and the division values stay as printed.
- Pupils and teachers must agree with the printed pupil-teacher ratio, school types with all schools, and payment bands with all families. Rows that disagree are withheld.
- Ten divisions in Nuwara Eliya, five in Galle and two in Ratnapura come from later splits. A table that lists the old division uses its 2012 id (`LK-ADM3-V2012-…`).
- **Not built: crimes and road accidents.** The area covered changes between editions without notice, and some editions print national totals in a district table.

## Other sources

| Dataset | Rule |
|---|---|
| Livestock bulletins | Five-year tables fill years whose own bulletin is a picture. Hambantota's 2020 milk is withheld (cow and buffalo figures are identical) |
| Foreign employment | Districts 2017 to 2025. Divisions only for 2023, because in 2020 and 2022 many registrations fall on one default division |
| University admissions | Editions 2014, 2020, 2022, 2023 and 2024 were read by eye into `overrides/`, and each adds up to its printed total. Year `2023` means 2023/24 |
| Electricity | By CEB area, with own ids. A new area's first figures cover part of a year and are withheld. LECO customers are not included |
| Statistical Abstracts | Tables read for fewer than 20 districts are left out. 2021 floor space is withheld (unit not stated) |
| Food insecurity | Current situation only, no projections. Expert judgement |
| Seagrass | Each 10 m cell goes to the nearest district coast within 30 km, unless India is nearer. This is our allocation, not a sea boundary |

## Several editions of one year

The newest edition wins. The QA report counts how many figures were revised and lists the largest.

## Change over time

- Only places with a value at both ends are compared. Split divisions are added back together first, and left out if a part is missing.
- A step of five times or more between two years is listed in `doubtful_steps.csv`. A place with such a step is left out of the totals. This is a warning sign, not proof of an error, and it can also drop a real change.
- Samurdhi and Aswesuma are different schemes and are never joined into one series.
