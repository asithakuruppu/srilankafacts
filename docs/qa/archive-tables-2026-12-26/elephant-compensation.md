# QA report: `elephant-compensation`

- Observations: 126 across 23 places; 2 periods from 2023 to 2024
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ 2023 death: districts add up: 185 printed, districts 185
- ✅ 2023 injury: districts add up: 239 printed, districts 239
- ✅ 2023 property: districts add up: 3,429 printed, districts 3,429
- ✅ 2024 death: districts add up: 157 printed, districts 157
- ✅ 2024 injury: districts add up: 202 printed, districts 202
- ✅ 2024 property: districts add up: 3,756 printed, districts 3,756

## Notes

- 2023: 20 districts, 185 deaths, 239 injuries, 3,429 property cases.
- 2024: 20 districts, 157 deaths, 202 injuries, 3,756 property cases.
- **Payments, not incidents.** A case is counted when compensation was paid; some damage is never claimed. Two of the 2024 deaths were caused by crocodiles (Colombo and Kalutara).
- Rupee amounts are not built: in the 2024 text layer they are garbled.
- A district not in the table probably had no case paid. It has no value here, not zero.
- The 2024 rows of Colombo, Galle and Ratnapura have empty cells; their counts were placed by eye from the page.
