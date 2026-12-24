# Method: public employees, health survey, child protection, prisons, rice map

Built 2026-12-24 from [the fourth December source note](../research/sources/new-source-candidates-2026-12-24.md).
Code: `pipeline/slf/recorded_tables_files.py` (downloads) and `recorded_tables.py` (build).
Rights: [memo](../research/rights/recorded-tables.md). Results: [QA reports](../qa/recorded-tables-2026-12-24/).
All output is private, `machine_extracted` and `downloads_only`. Nothing here is on the website.

## Commands (in `pipeline/`)

1. `uv run slf recorded-tables snapshot`: 44 files, about 790 MB, skipping those already held. The statistics department's server is slow and breaks off; the download carries on from where it stopped and refuses a PDF without an end mark.
2. For the PDFs with text: `swift scripts/pdf_words.swift <pdf> data/build/recorded-tables/words/<dataset>/<pdf name>.tsv` (macOS).
3. `uv run slf recorded-tables build`, or `--only <dataset>`. Known gaps are printed; only a format error stops it.

**Typed figures.** Some tables exist only as pictures. An AI read them by eye into three CSV files in `data/build/recorded-tables/transcriptions/` (second copy in `data/derived/recorded-tables/`). They are kept off Git because this repository is public and the sources state no licence to copy. Without them, steps 1 to 3 cannot rebuild the employment and child protection data.

## What to know before using each one

| Dataset | Read this first |
|---|---|
| `public-employment-census` | Eight censuses, 1980 to 2016. **Permanent home is not proof of daily travel**; only the 2006 `commuting` figures are about where people travel from. Coverage changes between years |
| `dhs-2016` | **A sample survey.** Show `dhs_sample_size` with every figure. Figures from fewer than 50 people are marked `preferred = false` |
| `child-protection-complaints` | **Complaints, not how much abuse happens.** Not to be displayed until the lead has agreed the wording |
| `prison-statistics` | **Admissions, not people and not crime.** The volumes do not say which district is meant (home, court or prison). Not to be displayed until the lead has agreed the wording |
| `computer-literacy` | Provinces only |
| `rice-map-2021` | Model output. Ranks districts much as the paddy statistics do, but shows 68% of the area sown in the larger season |
| `ditwah-landslide-cells` | The source gives **no method**. Covers part of the island; places outside have no value |

## Home, stay and work

| Year | What is compared | Result |
|---|---|---|
| 1994 | Permanent home and work, all public employees | 28.4% have their home in another district |
| 1998 | The same | 28.2% |
| 2016 | The same, leaving out the 5.9% who gave no home | 26.4% |
| 2006 | Where the employee **stays to travel to work**, and work; state and provincial staff only | 10.9% travel in from another district (state 15.7%, provincial 5.5%) |

The 2006 table is the only measured travel-to-work data we hold. It leaves out the semi-government sector and everyone in private work. Do not read the fall from 28% to 11% as change over time: the question is a different one.

Two tables are kept whole beside the observations: `home-to-work.parquet` (2016) and `stay-to-work.parquet` (2006).

## Checks

- **Every row and column** of the 2006 travel table adds up to the printed totals, and the columns match the separate table by place of work. This also catches a number put in the wrong column.
- The 2016 home table is short by 626 people, exactly the number working abroad.
- 1980, 1990, 1994, 1998, 2002 and 2006: every district table adds up.
- **1985 does not, in the report itself.** Its districts give 414,975 public employees; it prints 406,359. The country figure is withheld and the districts are kept.
- Health survey: in all 27 comparisons the districts, weighted by sample size, average to the printed national figure (within 0.1). Column headings were compared with page images.
- Child protection: 2010 to 2016 and 2022 were read twice, by eye and by text recognition. 405 of 415 figures agree; the totals add up only with the ones used.
- Prisons: every volume and year adds up. One change between volumes: for 2022, the newest moves 1,672 convicted admissions from Gampaha to Kalutara.
- These tests cover arithmetic, not whether the figures are true. **No person has checked them.**

## Not built, on purpose

- **30 m rice maps (1995 to 2024):** Sri Lanka is empty in the 2024 file, while Tamil Nadu is mapped. A sample over Polonnaruwa was also empty for 1995 and 2015. Zero there means "not covered". 2005 was not tested.
- **Yearly building heights** (Google): covers Sri Lanka, but one of its many tiles is up to 10 GB for one year. Too large for the drive.
- **Satellite embeddings** (AlphaEarth): size not measured; no use agreed yet.
- **Power plants** (GEM): needs a request form, which only the lead can send.
- **FAO farm household survey:** one round, by province, low value.
- **Employment census:** 1951 (only school and local government staff by district), divisions in 2002 and 2006, further home and stay tables of 1994 to 2006, and the 2024 preliminary report. All files held.
- **Health survey:** domestic violence, HIV and disability tables (sensitive), and about 50 others.
- **Prisons:** tables by ethnicity, religion, prison and death sentence.
