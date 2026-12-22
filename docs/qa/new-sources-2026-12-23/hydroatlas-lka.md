# QA report: `hydroatlas-lka`


## Checks

- ✅ basin: ids are unique: 499 rows, 295 columns
- ✅ river: ids are unique: 5,685 rows, 296 columns
- ✅ lake-pol: ids are unique: 838 rows, 306 columns
- ✅ lake-pnt: ids are unique: 838 rows, 306 columns

## Notes

- Values belong to sub-basins, river reaches and lakes, not to districts. No place value is built.
- Column names follow the technical document held with the snapshot; units and scale factors are there.
- Global model inputs, so they describe broad patterns. The shapes stay in the raw snapshot.
