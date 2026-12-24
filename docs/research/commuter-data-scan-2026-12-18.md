# Mappable commuter data for Sri Lanka: targeted scan (2026-12-18)

A web-search scan, not a systematic review. Tags: ✅ verified by me · 🟡 claimed by a source or search snippet, not opened · ❌ not found · ❓ assumption. **I opened no full papers or datasets**, so everything below is 🟡 unless marked.

> **Update 2026-12-24:** the 2016 public employment census has a district table of home against work, for public employees only. The 2006 report goes further: where state and provincial employees **stay to travel to work**, against where they work. Both are held; see [the method note](../methods/recorded-tables.md).

## Short answer

There is **no open, official, national commuter (origin-destination) dataset** for Sri Lanka ❌. The census (2012) did not publish a journey-to-work matrix that I could find ❌. What exists falls into four groups:

| # | Source | What it gives | Spatial unit | Rights / access | Mappable by us? |
|---|---|---|---|---|---|
| 1 | Meta Data for Good: **Commuting Zones** (on HDX, already in `docs/research/spatial/hdx-sri-lanka-datasets-2026-11-17.csv`, CC BY) ✅ listed | Zones of areas linked by commuting, derived from Facebook users | Zones (polygons), not flows | CC BY (per HDX listing) | Yes, as a derived layer. Needs a check that Sri Lanka is covered and what the zone unit is |
| 2 | Meta **Movement Distribution** (HDX, CC BY, Dec 2022 to Dec 2024 for Sri Lanka per a World Bank notebook 🟡) and the older Movement Range Maps (2020 to 2022) | Distribution of how far people move, by tile or area; not commuting specifically | Tiles / admin areas | CC BY | Possibly. Facebook users with location services only, so a biased sample |
| 3 | **Mobile-phone (CDR) research**: University of Moratuwa (Jeewanthi, 2025 PhD, about 400,000 users, one month, Western Province); an earlier thesis on travel-to-work (about 10,000 users, 3 months, checked against a 35,000-household survey); [Future Transportation 2025](https://mdpi.com/2673-7590/5/3/106); [Kreindler & Miyauchi, NBER w28516](https://nber.org/system/files/working_papers/w28516/w28516.pdf) (Colombo commuting matrices between cell-tower pairs, LIRNEasia data) | Home-to-work flows, OD matrices by mode | Cell towers, aggregated to zones | Underlying CDR is private (operator data). Only published figures and maps are reusable, and the rights need checking per paper | Only if a paper publishes a zone-level matrix we can cite. We could not rebuild it |
| 4 | **JICA CoMTrans Urban Transport Master Plan (2014)**, Colombo Metropolitan Region: Home Visit Survey OD, desire-line maps, home-to-work trip attraction forecasts for 2020/2025/2035. [Technical Report 3](https://openjicareport.jica.go.jp/pdf/12176681_04.pdf), [Technical Report 5](https://openjicareport.jica.go.jp/pdf/12176681_05.pdf); also the [2006 study](https://openjicareport.jica.go.jp/pdf/11844164_01.pdf) | Trips by DS division, work-trip attraction | DS division (Western Province) | PDF report; terms of reuse not checked ❓ | Tables could be transcribed with page and table locators, labelled `machine_extracted`. Western Province only, 2014 |

## Smaller leads

- **Transit networks (supply, not commuters).** HOT OSM Sri Lanka railways on HDX (ODbL) ✅ listed. A Lanka Metro Transit GTFS feed is listed on [Transitland](https://www.transit.land/feeds/f-lanka~metro~transit) 🟡; licence unchecked. No official SLTB or Railways GTFS found ❌. The [NTC 2025 statistics PDF](https://ntc.gov.lk/corporate/pdf/2025/stat/Stat2025-EN.pdf) has passenger tables, not yet opened.
- **Public-sector employment censuses (1980, 1994, 2002, 2006)** in the DCS microdata catalogue ([example](https://nada.statistics.gov.lk/index.php/catalog/234/variable/V174)) record time and distance to work and mode, but only for public-sector employees. Not representative of commuters generally.
- **Census 2012 aggregates:** lifetime internal migration by district (DCS 2024 abstract). This is migration, not daily commuting. A census-microdata entry lists "mode of travel to work/school" but I could not confirm which survey it belongs to ❓. The ILO profile says census microdata are not available outside DCS 🟡.
- **Our own travel-time work (D-066, D-067)** gives the cost side of commuting (road and rail travel times on a grid). Pairing it with a demand source would give a gravity-model commuter estimate, but that is a model, not data, and must be labelled as such (golden rule 13).

## Fit with project rules

- Aggregates only, at zone or DS level. Never individual traces (rule 11).
- CDR-derived flows are modelled and sample-biased. Record the sample and information floor (rule 7).
- Meta data is CC BY, so rights are recorded, but its user bias must be shown.
- Rights must be in the `catalog/` entry before any of this ships (rule 4).

## Suggested next steps (nothing done yet)

1. Download the Meta Commuting Zones file from HDX and check Sri Lanka coverage and zone size.
2. Read JICA Technical Report 3 and check whether OD tables are in DS-division form and whether reuse terms allow it.
3. Open the Moratuwa dissertation and the Future Transportation paper for a published zone-level matrix and their data licence.
4. Ask DCS (draft only, for the lead to send) whether a 2012 census commuting or place-of-work table exists.
