# QA report: `forest-loss-drivers`

- Observations: 100,926 across 14,418 places; 1 periods from 2025 to 2025
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ only the seven causes and 'none' appear: 0 ha of other codes

## Notes

- Share of the cells that have a cause: permanent_agriculture 87.4%, settlements_infrastructure 6.2%, logging 2.8%, other_natural 1.6%, hard_commodities 1.0%, shifting_cultivation 0.8%, wildfire 0.2%.
- **A world model on 1 km cells.** GN divisions are often smaller than a cell: use districts or divisions. In a small area with little loss the cause may be wrong.
- It says what caused most of the loss in a cell, not how much forest was lost. For amounts use the yearly tree cover loss we hold.
- `period` is the last year; the map covers 2001 to 2025. File notes: {'AREA_OR_POINT': 'Area'}.
