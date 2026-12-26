# QA report: `karainagar-groundwater`


## Checks

- ✅ every reading belongs to a known well: 36 wells
- ✅ acidity is possible: 6.2 to 9.0

## Notes

- 36 wells in `points.parquet` (0 outside the divisions), 6,067 readings from 2019-11-06 to 2024-05-18 in `readings.parquet`, 1,796 days of rain in `rain.parquet`.
- Median conductivity by well runs from 1.0 to 11.2 mS/cm. Higher means saltier.
- **Household wells.** Do not show their exact position: use the division or a rounded place (rule 11). The use and owner type in the source are left out of the table.
- One island of a few square kilometres. It says nothing about the rest of Jaffna.
