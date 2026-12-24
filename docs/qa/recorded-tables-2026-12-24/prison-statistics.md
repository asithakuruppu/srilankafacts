# QA report: `prison-statistics`

- Observations: 1,326 across 26 places; 23 periods from 2001 to 2023
- Without a value (`not_available`): 0
- Generic observation checks: 0 errors
- All rows `machine_extracted`

## Checks

- ✅ volume 2013, remand_admissions: p. 36, 2010 to 2012; adds up
- ✅ volume 2013, convicted_admissions: p. 46, 2010 to 2012; adds up
- ✅ volume 2013, drug_offender_admissions: p. 89, 2001 to 2012; adds up
- ✅ volume 2014, remand_admissions: p. 36, 2011 to 2013; adds up
- ✅ volume 2014, convicted_admissions: p. 46, 2011 to 2013; adds up
- ✅ volume 2014, drug_offender_admissions: p. 89, 2001 to 2012; adds up
- ✅ volume 2015, remand_admissions: p. 34, 2012 to 2014; adds up
- ✅ volume 2015, convicted_admissions: p. 45, 2012 to 2014; adds up
- ✅ volume 2015, drug_offender_admissions: p. 88, 2003 to 2014; adds up
- ✅ volume 2016, remand_admissions: p. 36, 2013 to 2015; adds up
- ✅ volume 2016, convicted_admissions: p. 46, 2013 to 2015; adds up
- ✅ volume 2016, drug_offender_admissions: p. 95, 2004 to 2015; adds up
- ✅ volume 2017, remand_admissions: p. 38, 2014 to 2016; adds up
- ✅ volume 2017, convicted_admissions: p. 48, 2014 to 2016; adds up
- ✅ volume 2017, drug_offender_admissions: p. 97, 2005 to 2016; adds up
- ✅ volume 2018, remand_admissions: p. 38, 2015 to 2017; adds up
- ✅ volume 2018, convicted_admissions: p. 48, 2015 to 2017; adds up
- ✅ volume 2018, drug_offender_admissions: p. 97, 2006 to 2017; adds up
- ✅ volume 2019, remand_admissions: p. 38, 2016 to 2018; adds up
- ✅ volume 2019, convicted_admissions: p. 48, 2016 to 2018; adds up
- ✅ volume 2019, drug_offender_admissions: p. 101, 2007 to 2018; adds up
- ✅ volume 2020, remand_admissions: p. 38, 2017 to 2019; adds up
- ✅ volume 2020, convicted_admissions: p. 48, 2017 to 2019; adds up
- ✅ volume 2020, drug_offender_admissions: p. 101, 2008 to 2019; adds up
- ✅ volume 2021, remand_admissions: p. 38, 2018 to 2020; adds up
- ✅ volume 2021, convicted_admissions: p. 48, 2018 to 2020; adds up
- ✅ volume 2021, drug_offender_admissions: p. 101, 2009 to 2020; adds up
- ✅ volume 2022, remand_admissions: p. 39, 2019 to 2021; adds up
- ✅ volume 2022, convicted_admissions: p. 49, 2019 to 2021; adds up
- ✅ volume 2022, drug_offender_admissions: p. 102, 2010 to 2021; adds up
- ✅ volume 2023, remand_admissions: p. 40, 2020 to 2022; adds up
- ✅ volume 2023, convicted_admissions: p. 53, 2020 to 2022; adds up
- ✅ volume 2023, drug_offender_admissions: p. 105, 2011 to 2022; adds up
- ✅ volume 2024, remand_admissions: p. 40, 2021 to 2023; adds up
- ✅ volume 2024, convicted_admissions: p. 57, 2021 to 2023; adds up
- ✅ volume 2024, drug_offender_admissions: p. 112, 2012 to 2023; adds up

## Notes

- **Admissions, not people, and not crime.** They depend on policing, courts and unpaid fines. Agree the wording before showing any of this.
- The volumes do not say whether the district is that of the home, the court or the prison.
- A total that the districts do not add up to is withheld for that year if the newest volume has the gap.
- Drug offenders: the total also holds people from other countries, who have no district.
- Not built: tables by ethnicity, religion, prison and death sentence.
- All tables: 2 figures differ between editions, 2 by more than 10%. The newest edition is used. Largest: convicted_admissions LK13 2022: 1,103 then 2,775; convicted_admissions LK12 2022: 7,109 then 5,437.
