# QA report: `rice-yield-1km`


## Checks

- ✅ compared with official yields: satellites kept: none

## Notes

- modis: 299 district-years against the DCS yields in the paddy panel; median ratio 1.10, correlation 0.05
- WITHHELD: modis, 12 years. A satellite is kept only if its median is within 25% of the official yield and its correlation is at least 0.3.
- viirs: 300 district-years against the DCS yields in the paddy panel; median ratio 1.07, correlation -0.07
- WITHHELD: viirs, 12 years. A satellite is kept only if its median is within 25% of the official yield and its correlation is at least 0.3.
- gcomc: 150 district-years against the DCS yields in the paddy panel; median ratio 2.11, correlation 0.03
- WITHHELD: gcomc, 6 years. A satellite is kept only if its median is within 25% of the official yield and its correlation is at least 0.3.
- Only the country, provinces and districts are built. The files give no coordinate system; longitude and latitude are assumed from the bounds.
