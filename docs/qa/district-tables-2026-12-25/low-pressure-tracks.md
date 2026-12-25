# QA report: `low-pressure-tracks`


## Checks

- ✅ the file covers 1940 to 2025: 1940 to 2025

## Notes

- 1,255 systems passed within 300 km of the centre of the island, 1940 to 2025; hourly positions within 500 km in `tracks.parquet` (99,079 rows of 2,758,542).
- Systems by decade: 1940s 118, 1950s 105, 1960s 151, 1970s 152, 1980s 153, 1990s 171, 2000s 169, 2010s 150, 2020s 86. Before satellites (about 1979) the record is weaker, so an apparent trend may not be real.
- Found by a program in weather-model history. Most are weak lows, not storms. For cyclones use the official storm tracks we hold.
- Categories are numbers in the source; their meaning is not in the file, so check the paper before using them.
