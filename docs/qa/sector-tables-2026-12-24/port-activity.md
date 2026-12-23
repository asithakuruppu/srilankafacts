# QA report: `port-activity`


## Checks

- ✅ one row for each port and day, no day missing: 11,636 rows, 0 repeated
- ✅ ship types add up to all calls: 0 days differ

## Notes

- Ship calls a year. Colombo: 2019 4,199, 2020 3,567, 2021 3,597, 2022 3,745, 2023 4,059, 2024 4,088, 2025 4,180, 2026 3,954; Galle: 2019 142, 2020 115, 2021 15, 2022 4, 2023 14, 2024 6, 2025 3, 2026 2; Hambantota: 2019 273, 2020 295, 2021 264, 2022 304, 2023 372, 2024 333, 2025 461, 2026 727; Trincomalee: 2019 177, 2020 147, 2021 146, 2022 127, 2023 95, 2024 121, 2025 117, 2026 209. 2026 runs to 2026-12-18 only.
- Kept as tables by port (`daily.parquet`, `yearly.parquet`), not as values of a district.
- Ship calls come from ships' position signals. Import and export tonnes are model estimates, not customs figures.
- The IMF's own terms apply and could not be opened. Private until they are read.
