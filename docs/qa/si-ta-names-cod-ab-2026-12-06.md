# QA: cut-short Sinhala and Tamil names come from COD-AB itself (2026-12-06)

Review queue §4 asked whether district names such as "නුවරඑළිය දිස්ත්‍ර" and "நுவரேலியா மாவட்டம" are cut short in our spine or in the source.

**Answer: in the source.** The spine reproduces COD-AB as published.

## Method
The held snapshot `raw/ocha-hdx/cod-ab-lka/20261107T163844Z/lka_admin_boundaries.gdb.zip` was read with `pyogrio` (read-only), layers `lka_admin1` to `lka_admin4`. Fields `admN_name1` (Sinhala) and `admN_name2` (Tamil). Each name's UTF-8 length was measured in bytes.

## Results ✅
| Level | Sinhala: max bytes | Sinhala: names ≥ 48 bytes | Tamil: max bytes | Tamil: names ≥ 48 bytes | Units |
|---|---|---|---|---|---|
| Province | 38 | 0 | 47 | 0 | 9 |
| District | 49 | 25 | 49 | 15 | 25 |
| DS division | 50 | 22 | 50 | 24 | 339 |
| GN division | 50 | 863 | 0 (field empty) | 0 | 14,043 |

- No name is longer than 50 bytes, which matches a 50-byte text field. Sinhala and Tamil letters take 3 bytes each in UTF-8, so the full district names ("… දිස්ත්‍රික්කය", "… மாவட்டம்") do not fit.
- 0 of 25 Sinhala district names end in the full word "දිස්ත්‍රික්කය"; 13 of 25 Tamil district names end in the full "மாவட்டம்".
- Source row for Nuwara Eliya: `adm2_name1` = "නුවරඑළිය දිස්ත්‍ර", `adm2_name2` = "நுவரேலியா மாவட்டம".
- Tamil GN names are empty in COD-AB.

## Limits
- "≥ 48 bytes" is a proxy for "probably cut short". Names exactly at the limit may be complete. It was not checked name by name. 
- No official Sinhala or Tamil list was compared.

## Recommendation
1. Keep raw unchanged (AGENTS rule 3). Do not show Sinhala or Tamil names of 48 bytes or more as if they were complete. Either flag them or fall back to the English name until fixed.
2. Fix through `overrides/`, using an official list (DCS or Survey Department names) as evidence. This is data work for a later task.
3. Tell OCHA/HDX about the truncation. Sending is the lead's step (AGENTS rule 9).
