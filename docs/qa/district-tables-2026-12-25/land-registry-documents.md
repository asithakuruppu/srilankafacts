# QA report: `land-registry-documents`


## Checks

- ❌ columns add up to the printed totals: 22 columns differ: 2022-04 received_regular: 49267 printed, 47,562 read; 2022-04 done_regular: 47771 printed, 45,987 read; 2022-04 done_one_day: 7457 printed, 7,240 read; 2023-02 received_regular: 54907 printed, 53,806 read; 2023-02 received_one_day: 8812 printed, 8,693 read; 2023-02 done_regular: 52746 printed, 51,673 read; 2023-09 received_regular: 43374 printed, 42,855 read; 2023-09 received_one_day: 7779 printed, 7,717 read; 2023-10 received_regular: 55541 printed, 55,420 read; 2023-10 done_regular: 55001 printed, 54,880 read; 2024-01 received_regular: 59916 printed, 57,752 read; 2024-01 received_one_day: 10423 printed, 10,044 read

## Notes

- 1,307 registry months in `monthly.parquet`: 1,280 read, 19 blank, 8 columns_unclear. Registry areas are not districts, so there are no observations by place.
- **Not fit for comparing months or places yet.** A blank means the office sent nothing, not that nothing was registered.
- Registries read by month: 2021-11 45, 2022-02 45, 2022-03 45, 2022-04 45, 2022-05 45, 2022-06 45, 2022-07 45, 2022-08 45, 2022-09 45, 2022-10 45, 2022-11 45, 2022-12 45, 2023-01 45, 2023-02 45, 2023-03 45, 2023-04 45, 2023-05 45, 2023-06 45, 2023-07 45, 2023-08 45, 2023-09 44, 2023-10 44, 2023-11 45, 2024-01 46, 2024-02 46, 2024-03 45, 2024-04 46, 2024-05 45, 2024-06 46.
- Months that are pictures, not read: 2021-12, 2022-01.
- The word for the last two columns is 'registered / copies issued', so the figures may mix two services.
