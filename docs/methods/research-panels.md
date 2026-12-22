# Method: research panels (dengue, paddy, leptospirosis, provincial GDP)

Status: **private build, 2026-12-23, not published** · Code: `pipeline/slf/research_panels.py` · QA: [docs/qa/research-panels-2026-12-23/](../qa/research-panels-2026-12-23/) · Rights: [memo](../research/rights/research-panels.md)

Legend: ✅ verified by me · 🟡 claimed by a source · ❌ not found / failed · ❓ assumption.

Four datasets that researchers compiled from official figures and deposited on Zenodo. They fill gaps we
cannot fill from the agencies' sites, but they are second-hand: except for GDP, every row has
`preferred = false`, so a table read from the official source always wins.

| Dataset | Places | Period | Observations |
|---|---|---|---|
| `dengue-weekly-panel-2010-2026` | 25 districts | weeks, 2010 to 2026-W47 | 42,786 ✅ |
| `paddy-district-panel-1979-2026` | 25 districts | seasons, 1978/79 Maha to 2025/26 Maha | 25,224 ✅ |
| `dengue-leptospirosis-monthly` | 25 districts | months, 2007 to 2025 | 11,208, of which 1,200 withheld ✅ |
| `dose-provincial-gdp` | 9 provinces | years, 2013 to 2020 | 360 ✅ |

Places join through `name-matches/research-panels-districts.csv` and, for GDP, `codes/dose-gid1.csv`
(DOSE's own region codes, which are not GADM 4.1 codes).

## Weekly dengue

- Two series: `dengue_cases_weekly_harmonised` (the depositor's corrected count) and
  `dengue_cases_weekly_first_reported` (as first printed).
- 7,532 harmonised values are rescaled to a later total, spread over a gap or interpolated. They carry
  `data_nature = modelled_estimate` and can be fractions of a case. The method is in `extraction_note`.
- Monaragala has no harmonised value in 2020 (52 weeks), so a 2020 national sum is short.
- Week numbers change meaning: Saturday to Friday until 2024, ISO weeks (Monday to Sunday) for NDCU
  rows from 2025. Use `time_start` and `time_end`.
- Against the 2026 NDCU reports we hold: 494 of 500 district-weeks agree. The other six are all week 46,
  where ours is provisional and the panel has the later revision ✅. Years before 2026 were not checked
  against the bulletins ❌.

## Paddy

- Units are hectares, tonnes and kg/ha, so these are separate indicators from the acre and bushel tables
  in `paddy-statistics`. Extents and yields also come split by irrigation (major, minor, rain-fed).
- `Maha 2011` in the file is the 2010/11 season ✅ (matches the DCS table for that season).
- **Series break.** Mahaweli 'H' and Uda Walawe are listed apart from the districts in most seasons to
  2018, but not in Maha 2010/11 or from 2018/19. In Maha 2010/11 the districts alone add up to the DCS
  national total (730,050 against 730,137 ha) ✅, so the schemes sit inside district figures then. Part
  of any jump in Hambantota or Anuradhapura is this change. Each row's note says which case applies.
- Production exists for Yala only; the depositor left every Maha value blank.
- The four spellings of Kilinochchi each carry different columns and never disagree ✅.
- Jaffna before Kilinochchi appears (11 seasons) was a larger district. Those rows are left out and listed.
- A yield printed as 0 means nothing was measured, so it is stored `not_available` (314 values) ❓.
- 405 yields from DCS bulletins (2015-2025) carry a standard error in `se`. Eight differ from the panel
  by more than 2 kg/ha, the largest being Mannar Maha 2017 (4,242 against 2,968). Both are stored.

## Monthly dengue and leptospirosis

- **2019 and 2021 are withheld.** Every district has exactly the same annual total in 2015, 2019 and 2021
  for both diseases (23,010 dengue and 3,294 leptospirosis nationally); only the split between months
  shifts. The weekly panel has 101,446 dengue cases in 2019. 2015 is kept because it fits the weekly
  panel best (correlation 0.93, against 0.65 and 0.52).
- Dengue is below the weekly panel in most other years, by about half in 2012 and 2022. The likely
  cause is missing bulletins ❓, which would lower leptospirosis too. **Treat the leptospirosis counts as
  incomplete**, and do not read a rise over time from them.
- No rows for Monaragala 2022-2025, or for Anuradhapura and Nuwara Eliya 2022-2023. A zero may be a
  missing report ❓.
- Not checked against the bulletins: epid.gov.lk returned HTTP 500 for every file tried on 2026-12-23 ❌.

## Provincial GDP

- Current prices in rupees: total, per person, and per person from agriculture, industry and services.
- The sectors add up to 91-94% of the total, almost the same share in every province. That fits taxes
  less subsidies being spread evenly ❓. Do not present the three as the whole.
- Checks ✅: nine provinces in all eight years; GDP over population matches GDP per person within 0.4%.
- Not compared with Central Bank tables, which we do not hold ❌.

## Run

```bash
uv run slf research-panels snapshot
uv run slf research-panels build
```

Output goes to `data/build/research-panels/`, apart from `stat-tables/`, so the atlas export does not
pick it up. Weather, vegetation, dollar and constant-price columns are not ingested.
