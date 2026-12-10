# Lead approvals log

Every approval the lead gives on a corrections entry, a QA sheet or a data judgement is recorded here, so it can be found and reversed later. Formal decisions stay in [decision-log.md](decision-log.md); this log is for sign-offs that act on specific data or outputs.

**Entry format:** ID (LA-NNN) · date · what was approved · scope · evidence the approval rests on · what the lead said (paraphrase or quote) · how to reverse.

---

## LA-001: Approve corrections entry C-001 wording

- **Date:** 2026-11-12
- **Approved by:** Shamil Asitha Kuruppu (lead)
- **What:** The wording of `C-001` in [corrections/log.yaml](../corrections/log.yaml). The entry records that DCS GN 2206125 Kandalama and DCS GN 2206265 Kiralessa were swapped between COD-AB units LK2206125 and LK2206300 in v2026.11.1 to v2026.11.5, and that the fix is in v2026.11.6-preview.1. It affects 28 values across all 14 census indicators.
- **Scope:** `scope: private_preview`. The entry is not yet public (no public release exists).
- **Evidence:** [docs/research/geography/null-name-gns.md](../research/geography/null-name-gns.md), [catalog/geographies/manual-matches.csv](../../catalog/geographies/manual-matches.csv)
- **Lead's words:** "Approve the C-001 wording."
- **Change made:** `approved_by` set from `null` to `"Shamil Asitha Kuruppu (lead), 2026-11-12"`. A public release now accepts this entry.
- **How to reverse:** set `approved_by` back to `null` in `docs/corrections/log.yaml`. A public release would then refuse to build until it is approved again.

---

## LA-002: Q01 accuracy check of 20 values, provisional

- **Date:** 2026-11-12
- **Approved by:** Shamil Asitha Kuruppu (lead)
- **What:** The 20 values in the Q01 lead sheet for release `v2026.11.7-preview.1` are approved, "for now".
- **Scope:** Private preview only. Q01 is not passed for a public release on this basis alone.
- **Evidence:** [docs/qa/accuracy-audit-v2026.11.7-preview.1.md](../qa/accuracy-audit-v2026.11.7-preview.1.md), [docs/qa/q01-lead-sheet-v2026.11.7-preview.1.csv](../qa/q01-lead-sheet-v2026.11.7-preview.1.csv). The machine re-trace found 0 errors in 207 values; the 20 were checked by the lead against source documents.
- **Lead's words:** "20 Q01 approved for now."
- **Caveat:** "For now" means the approval may be revisited. The lead has not recorded which source pages or cells were checked.
- **How to reverse:** mark the 20 rows as not approved in the Q01 sheet, and note the reversal here as a new entry (LA-NNN) that references LA-002. Do not edit this entry in place.

---

## LA-003: Profile space similar-place lists look correct

- **Date:** 2026-11-12
- **Approved by:** Shamil Asitha Kuruppu (lead)
- **What:** The lead's judgement that the profile space's similar-place lists look correct, under D-031 (similar places for DS divisions, and GN divisions as position and unusualness only).
- **Scope:** Judgement on the output of `profile` in preview `v2026.11.8-preview.1`. Not a formal approval of the profile space as a whole.
- **Evidence:** [docs/methods/profile-space.md](../methods/profile-space.md), [docs/qa/profile-space-v0.2.md](../qa/profile-space-v0.2.md)
- **Lead's words:** "profile spaces looks correct."
- **Not covered by this entry:** the other two items in the next-actions list. The 5 named places used to judge the lists, and the written axis labels, are still open. Record them as separate LA entries when the lead provides them.
- **How to reverse:** add an LA entry that withdraws this judgement. The profile preview can be rebuilt without the change.

---

## LA-004: Household indicators on place pages: total plus 37 shares; counts in downloads only

- **Date:** 2026-11-13
- **Approved by:** Shamil Asitha Kuruppu (lead)
- **What:** Of the 75 household and amenity indicators (D-032 step a), place files, per-level API files and the website carry `households_total` and the 37 shares. The 37 category counts are marked `distribution: downloads_only` in `catalog/indicators/`: they stay in `observations.parquet` and `.csv` and are listed in `api/v1/indicators.json`, but are not in place files or per-level files.
- **Scope:** How releases distribute these indicators. No values change.
- **Evidence:** [docs/methods/census-2024-households.md](../methods/census-2024-households.md) §5 (trial release sizes); the agent's recommendation in PR 28.
- **Lead's words:** "Total plus 37 shares."
- **How to reverse:** remove `distribution: downloads_only` from the 37 count files (the default is `api`) and rebuild the release.

## LA-005: LA-004 also applies to age, sector and local authority type

- **Date:** 2026-11-14
- **Approved by:** Shamil Asitha Kuruppu (lead)
- **What:** The 51 indicators of D-032 step b follow LA-004. The 26 shares go to place files, per-level API files and the website. The 25 counts (`population_age_*`, `population_sector_*`, `population_local_authority_*`, without `_share`) are `distribution: downloads_only`.
- **Scope:** How releases distribute these indicators. No values change.
- **Evidence:** [docs/qa/census-2024-age-sector-local-authority.md](../qa/census-2024-age-sector-local-authority.md) (trial release sizes); the agent's recommendation in PR 29.
- **Lead's words:** "Yes, keep LA-004."
- **How to reverse:** remove `distribution: downloads_only` from the 25 count files and rebuild the release.

## LA-006: Follow the agent's recommendations on the four launch decisions; prepare a free deploy

- **Date:** 2026-11-19
- **Approved by:** Shamil Asitha Kuruppu (lead)
- **What:** The four items of the 2026-11-18 review queue are decided as the agent recommended (D-054): neutral typology names, the 2012 comparison stays private, share-alike layers allowed under their own licences, a public release built for the site. The deploy is prepared on free plans only (D-053).
- **Scope:** Decisions D-053 and D-054. It does not cover deploying: creating accounts, uploading and publishing are the lead's steps (docs/ops/deploy.md).
- **Evidence:** docs/qa/review-queue-2026-11-18.md §1 and §3; this PR's report.
- **Lead's words:** "follow your recommendations on the four decisions and prepare the deploy. check free usa limitations. dont make it cost me anything"
- **How to reverse:** an LA entry withdrawing it; the D-054 code paths are flags (`--public`) and naming rules that can be changed back.

## LA-007: Approve the `form` and `context` space recipes v0.1

- **Date:** 2026-11-21
- **Approved by:** Shamil Asitha Kuruppu (lead)
- **What:** Both place-level recipes of D-058 are approved: `form` (intensity and character blocks) and `context` (vegetation, and land and services blocks).
- **Scope:** The recipes only. Nothing is published: `form` stays internal because it derives from ODbL Overture Buildings, and per-feature (per-building) spaces are not built; permission for them is pending, and if it is not given they are dropped.
- **Evidence:** [docs/qa/form-context-2026-11-21.md](../qa/form-context-2026-11-21.md); PR 105.
- **Lead's words:** "Per-feature form and context - build. permission pending. if not we can remove this. approve both"
- **How to reverse:** an LA entry withdrawing it; set the two space files back to `status: proposed`.

## LA-008: Accept the 13 Proposed decisions as recommended in the review queue

- **Date:** 2026-12-05
- **Approved by:** Shamil Asitha Kuruppu (lead)
- **What:** D-043 to D-052, D-056, D-059 and D-060 move from Proposed to Accepted, each on the terms the review queue recommended: D-045 and D-049 for the preview only (named features stay out of releases); D-047 with the renamed type names (D-054); D-044 with the licence items of review queue §3 still open; D-056 without web adoption until the bundle-size check. The space recipes these decisions define (`landscape` under D-045; `typology`, `trajectory`, `composite` and `text` under D-047) are set to `status: active`.
- **Scope:** Decision status only. Nothing is published or deployed by this entry; D-030, D-038 and D-054 still decide what may be public, and the trajectory space stays private. Machine-drafted axis and type names are not approved by this entry (review queue §2). The per-feature `form-feature` and `context-feature` spaces stay proposed (LA-007).
- **Evidence:** [docs/qa/review-queue-2026-11-18.md](../qa/review-queue-2026-11-18.md) §1 and §1b; PR 127.
- **Lead's words:** "13 decisions are still Proposed: D-043 to D-052, D-056, D-059 and D-060 do the recommended ones"
- **How to reverse:** an LA entry withdrawing it; set the decision statuses and the five space files back to `proposed`.

## LA-009: Act on the agent's recommendations for the rest of the review queue

- **Date:** 2026-12-06
- **Approved by:** Shamil Asitha Kuruppu (lead)
- **What:** Each open item in review queue §2 to §6 is settled as the agent recommended. Rights (§3): Census 2024, DCS vital statistics and the A02 set stay unchanged until DCS replies. The 2012 history stays private under D-038/D-054, so D-030 is not extended. Share-alike layers stay under their own licences, as already decided in D-054. Overture stays counts only. Copernicus DEM: the licence PDF was read in full (non-commercial for general users; `catalog/sources/copernicus.yaml`). Letters for official LA and MOH GN lists and for data.gov.lk terms are drafted, not sent. Performance (§5): D-065 adopts the Q02 budget, with tiles (G04) next. §6: the "report a problem" channel is a GitHub issue form. There is no scheduled freshness workflow; `slf freshness --probe` is run by hand each month. §4: the cut-short Sinhala and Tamil names come from COD-AB itself ([QA](../qa/si-ta-names-cod-ab-2026-12-06.md)). §2: profile axis labels stop naming ethnic groups and religions, following the D-054 rule for type names.
- **Scope:** Not covered: approval of any machine-drafted wording. The type and axis names stay labelled as machine drafts (AGENTS rule 7). Checks only a person can do (Q01, flood and rainfall spot checks, the 42 crosswalk items, similar-place judgement, device and accessibility passes), sending letters, and deploying all stay with the lead.
- **Evidence:** [docs/qa/review-queue-2026-11-18.md](../qa/review-queue-2026-11-18.md); this PR's report.
- **Lead's words:** "go with your recommendations on the review queue items"
- **How to reverse:** an LA entry withdrawing it; D-065 back to Proposed; drop the issue form and the axis-label rule.

## LA-010: Approve the type names and axis labels as they stand

- **Date:** 2026-12-06
- **Approved by:** Shamil Asitha Kuruppu (lead)
- **What:** The five typology type names (`typology` v1.0) and the retained axis labels of `profile` v0.3 (GN 3, DS 5) and `landscape` v0.1 (GN 5, DS 4), 22 texts in all, are approved as they stand, after the agent's neutral-tone pass (review queue §2). The exact texts are in `catalog/labels/approved-labels.yaml`. `profile` DS axis 4 is approved in its D-054 wording ("higher share aged 0-14; also ethnic group and religion shares (not named, D-054)"). The built files still carry the older wording, so that axis stays a draft until the next `slf profile build`. The composite space reuses the profile labels.
- **Scope:** Only these texts. Generated labels are marked `human_approved` only when space, version, level, number and text all match (`slf/label_approvals.py`). A label that changes in a rebuild, a new space version, the `form` and `context` space labels, and the Sinhala and Tamil interface drafts all stay machine drafts.
- **Evidence:** [docs/qa/typology-v1.0.md](../qa/typology-v1.0.md), [docs/qa/profile-space-v0.3.md](../qa/profile-space-v0.3.md), [docs/qa/landscape-2026-11-17.md](../qa/landscape-2026-11-17.md); review queue §2; this PR. Checked against the current build files: 21 of 22 match, and the 22nd is DS axis 4 as explained above.
- **Lead's words:** "approve the type and axis names as they stand"
- **How to reverse:** an LA entry withdrawing it; delete the rows from `catalog/labels/approved-labels.yaml`.

## LA-011: Solar Atlas terms accepted for the preview; EOG account; no GHI layer for now

- **Date:** 2026-12-05
- **Approved by:** Shamil Asitha Kuruppu (lead)
- **What:** The three questions from PR 129 are decided as the agent recommended. (1) The Global Solar Atlas terms, CC BY 4.0 with the mandatory WIPO mediation and UNCITRAL arbitration clause, are accepted for the non-commercial preview; they are reviewed again before any paid product. (2) The lead will create a free EOG account so that the annual VIIRS night lights (VNL v2.2, CC BY 4.0) can be downloaded; until then `eog-vnl-annual-v22` stays `proposed` and nothing is held. (3) The world GHI layer (2.5 GB) is not fetched for now; PV power potential covers its use.
- **Scope:** These three items only. Creating the EOG account, and its password, are the lead's steps; agents do not create accounts or sign in. Nothing is published by this entry.
- **Evidence:** PR 129 report; [docs/qa/solar-wsf-2026-12-05.md](../qa/solar-wsf-2026-12-05.md); `catalog/sources/global-solar-atlas.yaml`, `catalog/sources/eog.yaml`.
- **Lead's words:** "Go with your recommendations; do the next item"
- **How to reverse:** an LA entry withdrawing it; the Solar Atlas indicators can be dropped from the atlas export by removing their lens group.
