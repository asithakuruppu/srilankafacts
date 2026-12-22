# Economic Census 2013/14: jobs by DS division

Dataset `dcs-economic-census-2013`. Private build only; rights are unclear.

## What it is

DCS, *Non-Agricultural Economic Activities in Sri Lanka, Economic Census 2013/2014, Listing
Phase*, annex A1 (i)–(ix): establishments and persons engaged for each DS division. Persons engaged
are counted **where the establishment is**. They say nothing about where those people live.

## Build

Run in `pipeline/`:

```bash
uv run slf economic-census snapshot
```

```bash
swift scripts/pdf_pages.swift data/raw/dcs/dcs-economic-census-2013/<time>/EconomicCensus2013-14-NonAgricultural.pdf data/build/economic-census/pdf-pages 44 53 54 55 56 57 58 59 60 61
```

```bash
uv run slf economic-census build
```

First snapshot: 2026-12-22, sha256 `9dbf3d49f7c5…`.

Output: `data/build/economic-census/dcs-economic-census-2013/` (observations and `qa.md`).

## Rules

- Checks: division rows add up to each district row; districts add up to the All Island persons
  figure in Table 4.3.1; the match file and the table list the same divisions. The report prints no
  All Island establishment total in the pages used, so establishments are checked by district only.
- Divisions join through `catalog/geographies/name-matches/dcs-economic-census-2013-ds.csv`:
  exact names, then spelling variants paired within a district, one row to one division. The
  variants were paired by an agent and await the lead's review.
- Divisions since split keep their 2012 ids (`LK-ADM3-V2012-…`, 8 rows), as in
  [boundary change 2012–2024](boundary-change-2012-2024.md). That the 2013 divisions are the 2012
  ones is an assumption, supported by the 331 rows pairing one-to-one.
- The 8 historical ids are defined only by the succession relations, not as rows in the geography
  spine, so a map layer would need their 2012 boundaries first.
- "Kalmunai Muslim" has no spine id (D-022); "Kalmunai Tamil" is taken to be DCS 5221.
- Values are `machine_extracted`; none was compared with a page image.
