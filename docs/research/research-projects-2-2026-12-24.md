# More research projects we can do with the data we hold

2026-12-24 · Second round · Proposals, not findings · Private

This adds seven projects to the [first five](research-projects-2026-12-24.md), so numbering starts at 6. I tested six of them on our own data. I also dropped five ideas, listed below with reasons.

**Legend:** ✅ computed or read by me · 🟡 stated by a source, not checked · ❌ not found or failed · ❓ assumption.

## Recommendation

**Start with project 6, the empty classroom.** It is small, the policy debate is happening now, and I found no published forecast by school. **Project 7, filtered water, is the most original.** Run project 8 together with project 1, because they use the same flood maps.

| # | Project | Question | What the test showed ✅ | Size |
|---|---|---|---|---|
| 6 | **The empty classroom** | Which schools will run short of children, and which of those have no alternative nearby? | Primary schools with under 50 children living nearest rise from 917 to 1,420 | Small |
| 7 | **Where people stopped drinking from the well** | Who now relies on filtered water, and why there? | 451,243 households, and 67% of Anuradhapura district | Medium |
| 8 | **Cut off** | Who lost every road to a hospital in the cyclone, even on dry land? | Roughly 270,000 to 490,000 people, if every flooded road was impassable | Medium |
| 9 | **How urban is Sri Lanka?** | How much does the answer depend on the rule? | From 17% to 79% on the same census | Small |
| 10 | **Fields and fever** | Does rat fever follow the paddy calendar? | Yes in the Yala sowing months; not clearly in the others | Medium |
| 11 | **Keeping the census fresh** | What is the best estimate of a GN division's population between censuses? | A 12-year-old census beats a modern population map | Medium |
| 12 | **What AI gets wrong about Sri Lanka** | How accurate are AI assistants about Sri Lankan places? | Not tested | Small |

## The seven projects

### 6. The empty classroom

**The gap.** The census counted 1,549,971 children aged 5 to 9 but only 1,209,608 aged 0 to 4, which is 22% fewer ✅. Registered births fell from 319,108 in 2019 to 220,761 in 2024 ✅.

Small schools are already a public issue. In 2025, 1,645 government schools had fewer than 50 pupils, [reported from Department of Census and Statistics data](https://www.adaderana.lk/news.php?nid=118038) 🟡. The ministry is [reported to be restructuring](https://www.themorning.lk/articles/d4pBROH7OZz3h4lSRr6X) more than 1,600 of them 🟡.

**The test.** I matched every child to the nearest of 9,000 primary schools ✅.

| Age group | Schools with fewer than 50 children living nearest |
|---|---|
| 10 to 14 | 728 |
| 5 to 9 | 917 |
| 0 to 4 | 1,420 |

These counts are children in one five-year age group, so they are not comparable with the 1,645 above.

**Of those 1,420 schools, 93 have no other primary school within 3 km.** Those are the places where closing or merging would hurt most.

**What the test ruled out.** The fall is close to even across the country. Differences between single schools are mostly chance, so results should be shown by area, not as a ranking of schools.

**What we would do.** Project the intake to 2030, replace straight lines with road travel time, and find the smallest set of schools that keeps every child within reach.

**Data:** census ages, school locations, travel times, births, pupils and teachers by DS division, project 3's emptying places.
**Main risk:** children do not always attend the nearest school, and censuses often miss some small children ❓. Never publish it as a closure list.

### 7. Where people stopped drinking from the well

**The gap.** The 2024 census asked about filtered water from reverse osmosis plants. **It is the main drinking water for 451,243 households (7.5%)** ✅.

- In 1,111 GN divisions, home to 1.38 million people, most households use it ✅.
- It reaches 67% of households in Anuradhapura, and 32% in both Polonnaruwa and Vavuniya ✅.
- The first two districts form the North Central Province, where kidney disease of unknown cause is a long-running problem. A [2024 study](https://pmc.ncbi.nlm.nih.gov/articles/PMC10926649) reports fewer new cases there as filtered water spread 🟡.

**The test.** In drier areas, filtered water falls from 42% of households where almost nobody has piped water to 1% where over three quarters do ✅. Part of that is automatic, because each household names one main source. Rainfall, soil and pipes predict the pattern fairly well in districts the model had not seen (score 0.59, where 1 is perfect) ✅.

**What we would do.** Map who depends on filter plants, who has neither pipes nor filters, and where new pipes would replace the most plants.

**Why it is new.** I found surveys of single districts and counts of plants, but no national map of who drinks this water.

**Data:** census water sources, rainfall, soil, tanks, elevation, access to health care.
**Main risk:** this shows what people drink, not whether water is safe or causes disease. Our groundwater chemistry covers only four small areas, so it cannot settle that.

### 8. Cut off

**The gap.** Flood counts cover people standing in water. They miss people on dry land whose roads are gone.

**The test.** I removed road stretches touching UNOSAT's mapped flood, then looked for a route to any of 831 hospitals ✅.

- **Between 270,000 and 490,000 people had no dry route left.** The low figure checks only the two ends of each road stretch. The high one also checks the middle.
- Another 310,000 to 620,000 faced a trip over 10 minutes longer.
- About 31,000 to 59,000 of those cut off live in GN divisions that were less than 5% flooded.

**What we would do.** Repeat it with each flood map and with landslides, check it against official road closures, and rank the road links that matter most.

**Why it is new.** I found counts of closed roads, but no published estimate of who was cut off.

**Data:** road network, flood and landslide maps, hospitals, census, population cells.
**Main risk:** the wide range shows how much the method matters. The test also assumes every flooded road was impassable, but raised roads and bridges may not have been. And the flood map combines several days.

### 9. How urban is Sri Lanka?

**The test.** Same census, four rules ✅:

| Rule | Urban share |
|---|---|
| Official: people in municipal and urban council areas | 17% |
| Dense centres: joined GN divisions over 1,500 people per km², 50,000 people or more | 30% |
| [2016 research rule](https://ft.lk/article/535134/Can-we-produce-better-estimates-of-urbanisation-in-Sri-Lanka): density, firewood and wells | 57% |
| All urban clusters: joined GN divisions over 300 per km², 5,000 people or more | 79% |

**4.76 million people live at city-like density (1,500 per km² or more) but are not counted as urban** ✅.

**What we would do.** Publish all the rules side by side, with a map of the places that change status and what services they have.

**Why it is new.** The debate is old, and the 2016 article put the figure at 43.8% 🟡. I found no version using the 2024 census. The two figures are not a trend, because I rebuilt the rule from the article.

**Data:** census density, sector, fuel and water, buildings, built-up area.
**Main risk:** low. The last rule is an approximation of the international standard, which uses 1 km squares.

### 10. Fields and fever

**The gap.** Rat fever (leptospirosis) spreads in wet fields. Studies I found link it to rainfall. In 2011, researchers [noted they had not included](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/CEBB1E956CC24993812A7498775B8A42/S0950268811002524a.pdf/the-authors-reply.pdf) changes in paddy area 🟡.

**The test.** I compared 25 districts over 17 years, allowing for rainfall, district trends and national swings ✅.

- **In the Yala sowing months, 10% more paddy goes with about 3% more cases** (range 2% to 5%).
- The other three periods point the same way, but could be chance.
- Dengue should not follow paddy, and in the sowing months it does not. That is a useful check. But it shows an odd negative link in the Yala harvest months, a sign that this kind of test can mislead.

**What we would do.** Set the test in advance, use satellite greenness to time the fieldwork, and see whether warnings could go out by district and month.

**Data:** monthly disease counts, paddy area, ten-day rainfall, greenness, livestock.
**Main risk:** one clear result out of four could be luck. The disease and paddy data have unclear rights.

### 11. Keeping the census fresh

**The test.** I scored two ways to estimate the 2024 population of 12,976 GN divisions, with both scaled to the same total ✅.

| Method | Typical error | Off by more than a fifth |
|---|---|---|
| 2012 census, scaled up evenly | 7.2% | 10% of places |
| WorldPop 2025 map | 17.5% | 44% of places |

This matters because relief agencies use maps like WorldPop to count people in disasters, as in project 1.

**What we would do.** Combine old census counts, births, deaths, buildings and school pupils into yearly estimates with honest error ranges.

**Main risk:** hard to do well. Land and buildings barely predict which places grew (score 0.08 in unseen districts) ✅. The test also leaves out divisions whose boundaries or names changed, which makes the old census look better.

### 12. What AI gets wrong about Sri Lanka

**The idea.** Ask leading AI assistants thousands of questions with known answers from our data, in English, Sinhala and Tamil. Then map where they fail.

**Why it is new.** A similar [United States test](https://arxiv.org/abs/2511.10459) found the best models scored below 15.5% on questions needing numbers. I found nothing at district or village level for a smaller country.

**Data:** our 150-question set, extended to all levels.
**Main risk:** it costs money to run and sends questions to outside services, so it needs your approval first.

## Ideas I tested and would drop

| Idea | Why not |
|---|---|
| **Spotting empty villages from surplus buildings** | Buildings per household do not track population loss (−0.08 within DS divisions) ✅ |
| **How distance shapes food prices** | Weak across 31 foods and 38 markets (typical link 0.14) ✅. Our prices also stop in September 2025, before the cyclone |
| **Catching official numbers copied from year to year** | Good news: only 3.5% of 27,030 yearly pairs are identical ✅ |
| **Redrawing regions from the data** | Data-drawn regions fit better than the nine provinces (44% against 32% of variation) ✅, but the topic is politically loaded |
| **Who uses solar power** | The census records only solar as the *main lighting source*: 7,944 homes on the grid ✅. That misses most rooftop panels ❓ |

## Worth keeping for later

- **The last mile.** Few places hold most of the homes still without basics. Half of the 13,132 households with no toilet live in just 344 of about 14,000 GN divisions ✅. It suits a map more than a research paper.
- **What cushioned the 2021 fertiliser ban?** Yields in the 2021/22 Maha season fell by about 35% in the typical district. Districts with richer soil lost less, a stronger link than in any other season (0.73). But those districts are also wetter. After allowing for rainfall it drops to 0.41, inside the usual range ✅. It needs satellite crop data below district level.

## Rules and rights

The [rules in the first document](research-projects-2026-12-24.md#rules-for-all-five) apply here too. Projects 6 to 9 and 11 rest mostly on census, map and flood data. Confirm each licence before publishing. Project 10 needs your decision on the disease and paddy data.

## How I checked, and what I did not

- **Rerun the tests** with `uv run python scripts/research_pilots_2.py` in `pipeline/`. The food price, repeated number, region, solar, toilet and growth prediction checks were one-off and are not in that script.
- **These are quick tests** that no one has reviewed.
- **I tried about 18 ideas and kept the ones that worked.** That alone makes some results look stronger than they are, so each needs a fresh test.
- **Literature:** seven more web searches, not a systematic review. I read the two school articles, the urban article and the abstract of the AI paper. The filtered water and rat fever papers I saw only as search extracts ❌.
- **School locations** come from Giga, and 123 schools are left out because a nearby GN division has no published count.
