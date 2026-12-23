# Research projects we can do with the data we hold

2026-12-24 · Proposals, not findings · Private

I went through all 131 datasets in the catalogue, checked published research, and ran a small test on our own data for the strongest ideas. Five projects are worth doing. Four popular ideas are not.

**Legend:** ✅ computed or read by me · 🟡 stated by a source, not checked · ❌ not found or failed · ❓ assumption.

## Recommendation

**Start with project 1, the flood count.** It answers a live public question, combines the most datasets for its size, and its main inputs have the clearest rights. **Then build project 2, which uses nearly everything.**

| # | Project | Question | What the test showed ✅ | Size |
|---|---|---|---|---|
| 1 | **Who was in the flood?** | How many people did Cyclone Ditwah's floods reach, and who were they? | Estimates run from 270,571 to 2.3 million | Medium |
| 2 | **What the land cannot tell you** | How much of a place can be predicted from everything else we know about it, and which places break the pattern? | Firewood use is very predictable from land and buildings; toilets and age are not | Large |
| 3 | **The quiet emptying** | Where did people leave between 2012 and 2024, and what went with them? | 27.5% of GN divisions lost people while the country grew | Medium |
| 4 | **Do tanks save the harvest, or the seed?** | How do tank-fed districts get through dry years? | They plant less; they do not lose less of what they plant | Medium |
| 5 | **The 25-district trap** | Which "facts" about Sri Lanka come from using only 25 districts? | Half of all relationships at least double in strength from GN to DS level | Small |

## What we have to work with

Of the 131 entries, 91 are active and 40 are held or planned. They join up in four ways, and each allows a different kind of research.

| Frame | What is in it | Good for | Limit |
|---|---|---|---|
| **About 14,000 GN divisions, once** | Census 2024, terrain, soil, land cover, 8.9 million buildings, tree height, roads, schools, flood extent | Patterns between places | No time, so no cause and effect |
| **GN divisions by year** | Rainfall 1981 to 2025, tree loss 2001 to 2024, fine particles 1998 to 2024, built-up area, wetlands; population 2012 and 2024 | Slow change | Mostly modelled from satellites |
| **DS divisions by year, 2017 to 2024** | Welfare families, vehicle licences, pupils, livestock | The economic crisis | Patchy, with 571 doubtful year-to-year steps |
| **25 districts by week, month or season** | Dengue since 2010, paddy since 1979, rainfall since 1981, flood exposure | Shocks and seasons | Only 25 places |

**Our advantage is the join, not any one dataset.** In my searches, every GN-level poverty or satellite study of Sri Lanka used the 2012 census. I found none using 2024, and none with GN divisions matched across both censuses.

## The five projects

### 1. Who was in the flood?

**The gap.** Published figures for one flood disagree widely:

| Source | People | Note |
|---|---|---|
| UNOSAT, 26 to 30 November 2025 | 270,571 ✅ | 3,547 km² flooded |
| FAO, ten days from 1 December | 768,967 ✅ | Unusual water only; seasonal water is counted separately (1,072,009) |
| Our rough estimate, UNOSAT flood and Census 2024 | 977,675 ✅ | Assumes people are spread evenly in each GN, so probably too high |
| WorldPop, also reported as UNDP's figure | about 2.3 million 🟡 | About 11,000 km² flooded, attributed to UNDP and the DMC |

- **The population data is not the main cause.** Swapping WorldPop for the census moves our estimate by only 5% ✅. The flood map and the method matter far more.
- **Where people were flooded also differs.** Press reports put over 60% of exposed people in Colombo and Gampaha 🟡. Our estimate gives 20% ✅.
- **Some "exposure" is not the cyclone.** FAO already counted 400,346 people in unusual water in the ten days from 1 November ✅.

**What we would do.** Combine each of the five flood products we hold with each population source, and measure how much of the disagreement comes from each choice. Then describe who lived in the water using the 2024 census: age, housing, water source, distance to a hospital.

**Why it is new.** Comparing every flood map with every population grid has been done, for [South Sudan](https://doi.org/10.1111/jfr3.70168) in 2026 🟡. I found no such study of Ditwah, and none anywhere checked against a full census taken a year before the flood.

**Data:** UNOSAT, EOS-RS, WFP ADAM, Copernicus EMSR851, FAO, Census 2024, WorldPop, Kontur, Overture buildings, travel times, roads.
**Main risk:** the products cover different days and areas. A fair comparison may only be possible where they overlap.

### 2. What the land cannot tell you

**The idea.** Hide one fact about a place and predict it from everything else. The prediction shows how the country fits together. **The misses are the discovery:** places that are not what their land, buildings, roads and neighbours suggest.

**The test.** I predicted census facts for 13,629 GN divisions from 47 land and building measures, always in districts the model had not seen ✅. A score of 1 is perfect, and 0 is no better than guessing the average.

| Well predicted | Score | Poorly predicted | Score |
|---|---|---|---|
| Population density | 0.96 | National water board supply | 0.40 |
| Cooking with firewood | 0.76 | Protected wells | 0.36 |
| Cooking with gas | 0.75 | People aged 60 and over | 0.32 |
| Estate population | 0.55 | Children under 15 | 0.31 |
| | | Own toilet inside the home | 0.29 |

**Easy testing would mislead us.** With places split at random, water board supply scores 0.75 instead of 0.40 ✅, because neighbours leak the answer.

**What we would do.** Repeat this for every census topic. Drop each dataset in turn to see which ones add something and which only repeat others. Publish the method and a "surprise" map, with a plain reason for each surprising place.

**Why it is new.** The closest work is a [2026 study of the same GN divisions](https://arxiv.org/abs/2609.23805), which predicts one wealth index from the 2012 census. Google's [population dynamics model](https://arxiv.org/abs/2411.07207) mixes many data types but covers the United States and is hard to explain. Ours would cover the 2024 census, many topics, and what *cannot* be seen.

**Data:** every GN-level layer we hold.
**Main risk:** a surprising place may be a data error. That is useful for quality checks, but each case must be checked before anyone calls it a finding. Predictions would never replace census values.

### 3. The quiet emptying

**The gap.** Only 45 of 340 DS divisions lost people between the censuses ✅. Among 12,976 GN divisions matched on both number and name, **27.5% did, and 7.0% lost more than a tenth** ✅. Together those GN divisions grew 7.6%. The loss is hidden at every level people normally look at.

**Satellites miss it.** Modelled built-up area rose in 99.5% of these GN divisions from 2010 to 2020, and barely follows population change (correlation 0.11) ✅. Losing people goes with an older population (−0.49) ✅.

**What we would do.** Map the emptying places and group them by type. Test what goes with it: distance to jobs, hospitals and towns, school pupils, work abroad, tree loss, and flood or drought history.

**Why it is new.** I found news coverage of ageing villages but no GN-level comparison of the two censuses.

**Data:** Census 2012 and 2024, travel times, Economic Census jobs, school pupils, foreign employment, built-up area, land cover, tree loss, disaster records.
**Main risk:** some "losses" may be boundary changes. Check outlines before naming any place. The 2012 file is also left out of our public builds today.

### 4. Do tanks save the harvest, or the seed?

**The gap.** Village tanks are often described as a buffer against drought. Evidence I found is from single areas, such as [four systems near Anuradhapura](https://refubium.fu-berlin.de/handle/fub188/21065) 🟡, not the whole country.

**The test.** I compared 2,143 district-seasons since 1981 ✅.

- In drier Maha seasons, districts with more tank water **cut planting more** than others. This holds after allowing for climate (p = 0.007).
- They did **not** lose a smaller share of what they planted (p = 0.18).
- In Yala, neither effect holds after allowing for climate.

This suggests tanks may work as an early signal: farmers see the water level and plant to match. That is a guess ❓, but a testable one.

**What we would do.** Repeat it with tank water that changes each year, separate major, minor and rain-fed paddy, and check with satellite greenness.

**Data:** paddy 1979 to 2026, ten-day rainfall, greenness, water bodies, surface water, soils, farming zones.
**Main risk:** only 25 districts, and tank-rich ones sit together. Our paddy data has unclear rights, so this stays private for now.

### 5. The 25-district trap

**The gap.** Much research on Sri Lanka compares 25 districts. We can check what that does, because we hold the same facts at every level.

**The test.** I compared 1,653 pairs of indicators ✅.

| Level | Typical strength | At least doubled since GN level | Same test, places shuffled |
|---|---|---|---|
| GN (13,967) | 0.12 | | |
| DS (339) | 0.25 | 50% | 15% |
| District (25) | 0.36 | 63% | 39% |

At district level, much of the increase is what chance gives with only 25 places. At DS level most of it is not. Full reversals were rare, so the honest message is "exaggerated", not "wrong".

**What we would do.** Publish a lookup: pick two indicators and see how their link changes with scale. Then recheck a few well-known district-level claims.

**Why it is new.** The problem is [well known](https://doi.org/10.1186/s12942-019-0170-3). I found no full-census test of it for Sri Lanka.

**Data:** all census and land indicators at GN, DS and district level.
**Main risk:** low. It needs only totals we already publish or hold.

## Ideas I tested or considered, and would drop

| Idea | Why not |
|---|---|
| **Dengue after the cyclone** | Flooded districts had *less* dengue growth afterwards (−0.74), more extreme than any ordinary year. But after allowing for how wet each district normally is, it drops to −0.40, inside the ordinary range of −0.51 to +0.51 ✅ |
| **Finding lost tanks from place names** | GN divisions named after tanks have no more mapped water than others in the same DS ✅. Hill names do match hills |
| **Is the new welfare scheme better aimed?** | Aswesuma follows our housing-based hardship score slightly better than Samurdhi (0.57 against 0.52), but the gap is within the margin of error ✅. It cannot show whether the right families were chosen |
| **Another poverty map or dengue forecast** | Both are crowded fields, with recent work on [poverty](https://arxiv.org/abs/2609.23805) and [dengue](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12500091/). We already decided not to publish modelled poverty |

## Worth keeping for later

- **Flood warning time on rivers.** We hold 13 months of gauge readings, starting days before Ditwah. Of 52 station pairs, 9 showed a measurable delay downstream ✅. It needs more seasons.
- **Do councils make a difference?** Compare neighbours across a council boundary. Only 76 rural pairs exist within the same DS ✅, and official council lists are still missing.
- **The daytime map of Sri Lanka.** The top tenth of DS divisions held 47% of non-farm jobs in 2013, with 28.5% of people ✅. We have no commuting flows to check a model against.
- **The crisis, division by division.** I found no such study, but the yearly tables need cleaning first.

## Rules for all five

1. **Write the plan before the full run.** With this many datasets, something will always look significant.
2. **Test on unseen districts,** and shuffle the data to see what chance alone gives.
3. **Describe, do not blame.** One census snapshot cannot prove a cause.
4. **Leave out ethnicity, religion and voting.** None of these questions needs them.
5. **Settle rights first.** Projects 1, 2 and 5 rest mostly on data we can already use non-commercially. Projects 3 and 4 need your decision before anything is published.

## How I checked, and what I did not

- **Tests** marked ✅ in the project sections can be rerun with `uv run python scripts/research_pilots.py` in `pipeline/`. The place-name, welfare, river, council and jobs checks were one-off and are not in that script.
- **These are quick tests.** No one has reviewed them, and the numbers will move in a full study.
- **Literature:** 21 web searches, not a systematic review. "I found none" means only that. I read abstracts for the two arXiv papers and the dengue paper. For the South Sudan, scale-problem and Anuradhapura papers I saw only titles or search extracts.
- **UNDP's own page refused automated reading** ❌. The 2.3 million figure is from [WorldPop's page](https://www.worldpop.org/?p=14496), which I read. The 60% share is from press extracts.
- **Not tested:** the flood products other than UNOSAT and FAO, and any effect of errors in the building or road maps.
