# Literature scan, 2026-12-10

A targeted web search, **not** a systematic review. It starts from four papers the lead sent and looks for recent work that bears on Sri Lanka Facts.

**How far each source was read** is marked on every entry: **[S]** key sections of the full text · **[A]** abstract and publication details only · **[M]** publication details only · **[R]** search-result snippet only (a lead to check, not evidence). No full text was read except where marked [S]. Findings are the authors' claims (🟡), not checked by us. "Preprint" means not shown as peer reviewed.

## Summary of findings

1. **Gridded population is weak in rural areas.** Against resettlement records from 307 dam projects, WorldPop was 53% low and GHS-POP 84% low (data to 2010).
2. **Sri Lanka GN-level poverty has been modelled recently.** A 2026 preprint estimates all 13,985 GNs from phone and satellite data against a 2012 census asset index. It says this does not establish accuracy for consumption poverty.
3. **Satellite embeddings carry physical signal better than socioeconomic signal.** One preprint reports AlphaEarth alone at R² 0.30 across regions and 0.16 across city tiers (Chinese cities only).
4. **Language models do worse on numeric geographic questions.** Giving them tools helps a lot in one small, unreviewed test (3.1% to 99.3% on 82 queries in one US town).
5. **Showing uncertainty can lower trust** (161 participants), more so when much of the map is highly uncertain.
6. **Cartograms trade accuracy against recognisability.** No type is best at size, shape and neighbours together.

## What we can learn

My recommendations. None is tested on our data.

| # | Suggestion | Why | Effort |
|---|---|---|---|
| 1 | Check what our WorldPop-weighted grid (D-056) claims in rural areas. Say that within-GN placement is modelled and may be poor there | Finding 1 | Small |
| 2 | Add numeric and multi-step questions to the AI evaluation set, and score the MCP server with and without tools | Finding 4; the set already has lookup, comparison, aggregation, definition and unanswerable questions | Small to medium |
| 3 | Treat AlphaEarth as a test for the `landscape` space only. Do not use it for anything about people | Finding 3; already a licence-gated experiment (D-015, vector-space model) | None now |
| 4 | Do not publish modelled poverty. If wanted later, read the Sri Lanka preprint in full and review rights and privacy of the phone data first | Finding 2; golden rules 4 and 11 | Later |
| 5 | Keep source and verification labels plain; try them on a few users before adding visual uncertainty effects | Finding 5 | Small, with soft launch |
| 6 | Any cartogram is a second view, linked to the true map, with values on hover | Finding 6 | Only if wanted |
| 7 | If we build a suitability or priority score, publish the weights and show how results change when they change | GIS multi-criteria literature (Greene 2011 and older sensitivity work) | Only if built |
| 8 | Record software versions and keep releases rebuildable (we do); consider a short methods paper later | Muenchow 2019 found many studies do not report software | Later |

## The papers you sent

| Paper | Read | What it is |
|---|---|---|
| Cheng et al. 2024, [Topology-constrained distance cartograms](https://doi.org/10.1111/tgis.13168), *Transactions in GIS* | [A] | Method that stops places swapping sides when a map is bent to show distances |
| Nusrat & Kobourov 2016, [The State of the Art in Cartograms](https://arxiv.org/abs/1605.08485), *Computer Graphics Forum* | [S] preprint | Survey of area cartograms, tasks and evaluations |
| Greene et al. 2011, [GIS-based multiple-criteria decision analysis](https://doi.org/10.1111/j.1749-8198.2011.00431.x), *Geography Compass* | [A] | Primer on choosing multi-criteria methods. Old; a starting point, not state of the art |
| Muenchow et al. 2019, [Reviewing qualitative GIS research](https://doi.org/10.1111/gec3.12441), *Geography Compass* | [A] | Review of 380 articles; argues for open-source tools and reproducibility |

## Resources

### Population, small areas and poverty

| Resource | Read |
|---|---|
| Láng-Ritter et al. 2025, [Gridded population datasets underrepresent rural population](https://doi.org/10.1038/s41467-025-56906-7), *Nature Communications* | [A] |
| Algama et al. 2026, [Poverty maps from mobile phone and satellite data, Sri Lanka](https://arxiv.org/abs/2609.23805), preprint | [A] |
| Tan et al. 2026, [Poverty mapping: data, models and applications](https://arxiv.org/abs/2607.29457), preprint review | [A] |
| Wu et al. 2026, [Areal disaggregation: a small area estimation perspective](https://arxiv.org/abs/2603.04246), preprint (Kenya) | [A] |
| Engstrom et al. 2020, [Small-area population density in Sri Lanka](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7406065/), *PLOS ONE* | [R] |
| Engstrom, Hersh & Newhouse, [Poverty from space](https://documents1.worldbank.org/curated/en/099017012082314500/pdf/IDU095334dfb00b65041500950f04a9651ccad3a.pdf), World Bank | [R] |

### Boundaries and harmonisation

| Resource | Read |
|---|---|
| Logan et al., [Estimates of neighbourhood change with constant tract boundaries](https://www.census.gov/library/working-papers/2022/adrm/CES-WP-22-16.html), US Census Bureau working paper 2022 | [R] |
| Mendonça & Kon 2026, [Harmonising census tracts without interpolation](https://journals-sol.sbc.org.br/index.php/jisa/article/download/6795/3960/39190) (file too large to read) | [R] |
| Reid et al. 2025, [Consistent annual area indexes, Australia](https://vuir.vu.edu.au/49596/1/Reid%20-%20Annals%20of%20Epi%20Accepted%202025.pdf), *Annals of Epidemiology* | [R] |

### Embeddings and geospatial AI

| Resource | Read |
|---|---|
| Brown et al. 2025, [AlphaEarth Foundations](https://arxiv.org/abs/2507.22291), preprint | [A] |
| Hou et al. 2026, [AEF-Econ: socioeconomic embeddings from AlphaEarth](https://arxiv.org/abs/2606.20697), preprint | [A] |
| Gong et al. 2026, [Earth embeddings reveal diverse urban signals](https://arxiv.org/abs/2604.03456), preprint | [A] |
| Nazir et al. 2026, [AlphaEarth for climate-sensitive diseases](https://arxiv.org/abs/2605.10949), preprint | [A] |
| Hao et al. 2025/26, [Geospatial representation learning: a survey](https://arxiv.org/abs/2505.09651), preprint | [A] |

### Language models, question answering and tools

| Resource | Read |
|---|---|
| Saeedan et al. 2026, [GS-QA: a benchmark for geospatial question answering](https://arxiv.org/abs/2605.22811), preprint | [A] |
| Choudhary et al. 2026, [LimoBench: how street smart are large language models?](https://arxiv.org/abs/2611.31682), preprint under review | [A] |
| Radhakrishnan et al. 2024, [Knowing when to ask: bridging LLMs and data (Data Commons)](https://arxiv.org/abs/2409.13741), preprint | [A] |

### Maps, uncertainty and areal units

| Resource | Read |
|---|---|
| Srivastava et al. 2026, [Uncertainty visualisation and trust in thematic maps](https://arxiv.org/abs/2602.00248), preprint | [A] |
| Mason et al. 2026, [Colour blinded by the noise](https://arxiv.org/abs/2608.17976), preprint | [A] |
| Cai & Hao 2025, [Handling the modifiable areal unit problem](https://drops.dagstuhl.de/storage/00lipics/lipics-vol346-giscience2025/LIPIcs.GIScience.2025.14/LIPIcs.GIScience.2025.14.pdf), GIScience 2025 | [R] |

### Reproducibility, classification and decision analysis

| Resource | Read |
|---|---|
| Zhou & Zou 2026, [STEP towards responsible GIScience](https://doi.org/10.1080/19475683.2026.2738435), *Annals of GIS* | [M] |
| [Overcoming barriers to reproducibility in geoscientific data analysis](https://egusphere.copernicus.org/preprints/2025/egusphere-2025-5210/), preprint | [R] |
| Singleton & Longley 2024, [London Output Area Classification](https://discovery.ucl.ac.uk/10191326/) (blocked) | [R] |
| Feizizadeh & Blaschke 2014, [Uncertainty and sensitivity in GIS multi-criteria mapping](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4786847/) | [R] |

## Gaps

- All Wiley pages refused automated reading. A library copy would be needed for the full text of three of the four papers.
- Little found, in these searches, on: crosswalk uncertainty, provenance in public data platforms, user studies of place profiles, and gazetteers or multilingual place names (not searched).
- No published reply from the gridded-population producers was checked.
- Many entries are weeks or months old and not peer reviewed.
