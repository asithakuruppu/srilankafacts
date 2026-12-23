# QA report: `colombo-flood-buildings-2025`

- Observations: 1,286 across 643 places; 1 periods from 2025-11-30 to 2025-11-30
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ marks are only 0 or 1: [np.int64(0), np.int64(1)]
- ✅ under 1% of examined buildings outside every division: 124

## Notes

- 656,656 buildings in the file; 6,548 mostly hidden (by cloud or missing image) and left out; 12,345 of 650,108 marked as affected; 124 outside every GN division.
- An AI prediction from one image. The authors say it needs checking on the ground. Being marked does not mean damaged, and not being marked does not mean dry.
- GN divisions and larger only, never a building. 9 places with fewer than 10 examined buildings are left out.
- No district or national figure: the image covers only part of them. A DS division may also be covered only in part, so read the two counts together.
