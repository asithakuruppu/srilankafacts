# Performance budget v1 (D-065)

Status: **Accepted 2026-12-06** (LA-009) · Source: the budget proposed in [Q02 2026-11-12 §6](../qa/performance-2026-11-12.md), which is based on those measurements, not on user data ❓.

Measure on Lighthouse mobile (throttled phone profile) against a production build.

| Measure | Budget | Atlas today ([Q02 2026-11-18](../qa/performance-2026-11-18.md)) |
|---|---|---|
| Largest Contentful Paint | ≤ 2.5 s | not measured with Lighthouse |
| Cumulative Layout Shift | ≤ 0.1 | not measured with Lighthouse |
| Total Blocking Time | ≤ 300 ms | not measured with Lighthouse |
| Compressed JS on first load, map excluded | ≤ 160 KB | not measured separately |
| Map code | loaded only when the map is visible | – |
| Data per view | ≤ 150 KB | ❌ country view 3.2 MB; GN view 8.5 MB |
| Other pages | (same budget) | about 2 s to the load event and about 300 KB transferred in total (JS and data not measured separately) |

**How to meet it:** PMTiles or vector tiles for GN geometry (G04), and GN values split by district. This is the next agent task (D-065). New map layers wait until then.

**How to check:** run a Q02 pass before each public release. Lighthouse CI is not added, because CI runs only by hand.
