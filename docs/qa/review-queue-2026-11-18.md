# Review queue after the autonomous build-out, 2026-11-18

On 2026-11-17 the lead asked for every coding stage of the roadmap to be built, following the agents' recommended decisions, with all review and manual checking moved to the end. This is that end: one list of what now waits for a person. Nothing here is published; everything runs in the local preview.

**Update 2026-11-19:** the lead accepted the agent's recommendations on the four launch items (LA-006, D-054): typology names no longer use ethnic group or religion; the 2012 comparison stays private and is left out of public builds; share-alike layers stay under their own licences; a public release is built for the site. A free deploy is prepared (D-053, `docs/ops/deploy.md`); deploying is the lead's step.

**Status check 2026-12-05:** rows that later PRs (#92 to #114) changed are marked "Update" with the PR or decision; struck-through rows are done. Decisions recorded after this queue was written are in §1b. **Update 2026-12-05:** the lead accepted every decision in §1 and §1b on the recommended terms (LA-008); none is Proposed now. **Update 2026-12-06:** the lead accepted the agent's recommendations for §2 to §6 (LA-009); each item below says what was done. What is left: the person-only checks, the Sinhala and Tamil translations, sending letters, and the deploy (type and axis names approved, LA-010).

**How to use it:** work top to bottom. Each item says what to look at and the agent's recommendation. Record outcomes in `docs/decisions/lead-approvals-log.md` (approvals) or the decision log (status changes).

## 1. Decisions acted on, awaiting confirmation

| Decision | What it did | Recommendation | Main thing to check |
|---|---|---|---|
| D-043 | Release boundaries simplified as a coverage: 0 overlaps at every level except the provisional unit | Accept | `admin4.geojson` grew from 11.8 to 16.1 MB |
| D-044 | Open spatial layers rolled up to every place as modelled estimates (other session) | Accept, after the licence review in §3 | Indicator list and licences |
| D-045 | Landscape space v0.1 recipe | Accept for preview | Machine-drafted axis names |
| D-046 | Elections lens at ED level; LA and MOH wait for an official GN list | Accept | Whether turnout maps are acceptable under D-039 |
| D-047 | Typology, trajectory (private), composite weights, text search, two-map explorer | Accept with renamed types | Update 2026-11-19: names renamed so none uses ethnic group or religion (D-054 amends D-047, LA-006); D-047 itself is still Proposed |
| D-048 | H3 r9 grid, equal-share weights, `/area` and point resolver | Accept; plan population weights (G07 steps 1–4) | Equal shares misplace people inside mixed GNs. Update 2026-11-21: WorldPop weights built locally (D-056, #106), covers and bridges (#109); the web still uses equal shares |
| D-049 | Landscape lens on real layers; named features drawn locally only | Accept for preview; keep features out of releases | Feature names come from open registries |
| D-050 | Stage 3 indicators (OPHI, WFP, HeiGIT), release calendar, opt-in draft translations | Accept | Survey and modelled values sit next to census ones; labels must keep them apart |
| D-051 | Local MCP server, private eval set, embed map, SQL in the browser | Accept | Three new dependencies; site grows by about 46 MB |
| D-052 | Events layer (2025 floods, fires, storms); no live feeds, no Movement | Accept | Flood shares are lower bounds |
| D-042 | Map-first atlas home (recorded Accepted on 2026-11-17 on the lead's instruction) | Keep | Confirm in the approvals log |

## 1b. Decisions recorded after this queue (2026-11-19 to 2026-11-22)

| Decision | Status | What it did | Main thing to check |
|---|---|---|---|
| D-053, D-054 | Accepted 2026-11-19 (LA-006) | Free static hosting; the four launch decisions | The deploy itself is the lead's step (`docs/ops/deploy.md`) |
| D-055 | Accepted 2026-11-21 | LA and MOH pages render only from a publishable composition (#103) | — |
| D-056 | Accepted 2026-12-05 (LA-008) | WorldPop population weights at H3 r9/r10, local only (#106) | Whether `/area` adopts them after the bundle-size check |
| D-057 | Accepted 2026-11-21 | gig-data LA and MOH memberships in the non-commercial preview, flagged (#108) | Coverage gaps: 423 GNs in no LA, 986 in no MOH area |
| D-058 | Accepted 2026-11-21 (LA-007) | Building form, GHSL height, CTrees biomass; `form` and `context` spaces (#105) | — |
| D-059 | Accepted 2026-12-05 (LA-008) | OpenStreetMap basemap from the public tile server (#111) | Tile-server usage policy if the site gets traffic |
| D-060 | Accepted 2026-12-05 (LA-008) | `/resolution` "Finest view" page and resolution manifest (#113) | Native raster tiles deferred |
| D-061 to D-064 | Accepted 2026-11-22 | Vital statistics under D-030 terms; CROPIX internal only; exam results as aggregates only; Aswesuma counts only (#114) | Two letters drafted, not sent (§6) |

## 2. Wording and labels written by machine

- Typology type names (5), landscape and profile axis names: `docs/qa/typology-v1.0.md`, `docs/qa/landscape-2026-11-17.md`, `docs/qa/profile-space-v0.3.md`.
- Sinhala and Tamil interface drafts (25 strings each): `docs/translation/request-si.csv`, `request-ta.csv`. They show only when a visitor opts in, under a banner. Needs a translator per D-012.
- All panel, legend and page wording added in Phases 1 to 8 (neutral-tone check, especially Elections and the typology).
- **Update 2026-12-06 (LA-009):** agent neutral-tone pass. The five type names and the landscape axes use only age, sex, size, housing and land inputs ✅. One DS profile axis label named a religion and an ethnic group, so labels now leave identity inputs unnamed, as D-054 does for type names (takes effect at the next `slf profile build`). All of this is still machine-drafted and waits for the lead's reading (AGENTS rule 7).
- **Update 2026-12-06 (LA-010):** the lead approved the five type names and the profile and landscape axis labels as they stand (22 texts, `catalog/labels/approved-labels.yaml`). The site now marks those labels approved. Any label whose text changes in a rebuild shows as a draft again. The Sinhala and Tamil drafts still need a translator.

## 3. Rights and licences

| Item | Status | Recommendation |
|---|---|---|
| Census 2024 (DCS) | D-030 non-commercial; no reply from DCS | Unchanged; blocks the CC BY evaluation set |
| Census history (2012 mirror) | Private under D-038 | **Decided 2026-12-06 (LA-009):** not extended; stays private until DCS answers the 2012 letter |
| Copernicus DEM | **Done 2026-12-06:** licence PDF read in full; general users non-commercial only, reselling banned, roll-ups allowed for public non-commercial display with the credit | `commercial_reuse: no` recorded with evidence |
| healthsites.io (ODbL), HeiGIT (CC BY-SA), UNOSAT (CC BY-SA) | Share-alike | **Decided** (D-054, LA-006): allowed, each under its own licence |
| Overture places (CDLA) and buildings (ODbL) | Counts only | **Decided 2026-12-06:** keep counts only |
| nuuuwan gig-data (LA and MOH) | No licence; memberships published in the non-commercial preview, flagged (D-057) | Ask for an official GN list per LA and MOH area. **Drafted 2026-12-06**, not sent ([draft](../outreach/2026-12-06-la-moh-official-gn-lists.md)) |
| DCS vital statistics | D-061: D-030 terms (non-commercial, attribution, notice) | Unchanged until DCS replies |
| CROPIX (Department of Agriculture) | No terms found; internal crosswalk only (D-062) | Send the drafted terms request |
| data.gov.lk topics | Held pending permission (#93, #94) | **Decided 2026-12-06:** ask. Drafted, not sent ([draft](../outreach/2026-12-06-data-gov-lk-reuse-terms.md)) |
| A02 evaluation set | Kept local | Publish only when DCS terms allow |

## 4. Data checks only a person can do

- Q01: make the lead sheet a full pass (still provisional, LA-002). The machine re-trace of `v2026.11.17-preview.3` passed: 207 values and 1,471 topic values, 0 failures; Final Report 61/61 (`docs/qa/accuracy-audit-v2026.11.17-preview.3.md`).
- Spot-check five flood shares against Disaster Management Centre reports, and 2025 rainfall against the Department of Meteorology (`docs/methods/events.md`, `docs/methods/subnational.md`).
- Name 5 places to judge similar-place lists (open under LA-003).
- 42 DCS crosswalk items and Kalmunai (DCS 5224) (unchanged).
- ~~Some Sinhala and Tamil district names in the spine look cut short; check against the source.~~ **Done 2026-12-06:** the cut is in COD-AB itself, a 50-byte field: all 25 Sinhala district names, 15 Tamil ones and 863 Sinhala GN names are at the limit; Tamil GN names are empty ([QA](si-ta-names-cod-ab-2026-12-06.md)). Fix later through `overrides/` from an official list.

## 5. Product and design review

- The whole atlas on a real phone and in Safari and Firefox (only headless Chromium was used).
- Performance: on a throttled phone profile the atlas settles in 17.7 s and a GN selection takes about 44 s (`docs/qa/performance-2026-11-18.md`). **Decided 2026-12-06:** budget D-065 ([performance-budget.md](../design/performance-budget.md)); PMTiles (G04) is the next agent task.
- Accessibility: contrast, keyboard use of the map and area tool, screen readers (`docs/qa/accessibility-2026-11-18.md`).
- Screenshots of every new view: `docs/qa/screenshots/*-2026-11-18-*.png`.

## 6. Outward-facing steps left to the lead (agents may not do these)

- Hosting: prepared on free plans (D-053). The lead creates the Cloudflare account and runs the steps in `docs/ops/deploy.md`.
- A "report a problem" channel: **chosen 2026-12-06**, a GitHub issue form (`.github/ISSUE_TEMPLATE/report-a-problem.yml`). The lead sets `NEXT_PUBLIC_REPORT_URL` at deploy (`docs/ops/deploy.md`).
- ~~A scheduled alert workflow for new source editions (D-050).~~ **Decided 2026-12-06:** none (CI cost); run `slf freshness --probe` by hand each month (`docs/ops/freshness.md`).
- Translators, a GIS reviewer, letters to DCS (2012 GN file, reuse terms) and for official LA and MOH GN lists (now drafted), and the data.gov.lk terms request (drafted).
- Two drafts of 2026-11-22, not sent: Department of Agriculture on CROPIX reuse terms (D-062) and the Welfare Benefits Board on Aswesuma counts (D-064) (`docs/outreach/log.md`).

## 7. Not built, and why

| Roadmap item | Why not |
|---|---|
| ~~LA and MOH profiles~~ | Update 2026-11-21: built behind a rights gate (D-055, #103) and shown in the non-commercial preview from gig-data, flagged (D-057, #108); an official GN list is still missing |
| `/si` and `/ta` routes, translated indicator names | No reviewed translation (D-012) |
| HIES poverty, LFS labour, school census, health bulletin, dengue, paddy, CBSL strip | Update 2026-11-21: HIES 2019, LFS 2024 and paddy (2 seasons) now ingested privately, rights unclear and not releasable ([method](../methods/stat-tables.md)); school census, health bulletin, dengue by MOH and CBSL still blocked ([why](stat-tables-2026-11-21/blocked.md)) |
| ~~DesInventar and HeiGIT travel-time indicators~~ | Crosswalks and district indicators built 2026-11-21, not yet in a release (`docs/methods/hazard-access.md`); 17 DS divisions to review, GN names unmapped |
| Population-weighted grid, resolution 10 | Built locally 2026-11-21 (D-056, `docs/qa/g07-popweighted-grid-2026-11-21.md`); not in the web or the live release until the lead approves the weight source |
| ~~Building shapes, canopy, biomass, `form` and `context` spaces~~ | Update 2026-11-21: built privately (D-058, #105; canopy height #97) |
| Chart embeds, hosted MCP endpoint, newsletter | Hosting and outward actions |
| Live feeds, Movement (trains, aircraft) | No scheduler by policy; no timetable data |
| Dynamic API (S01), paid pilot (S02), partnerships | Triggered by real demand, or the lead's work |
