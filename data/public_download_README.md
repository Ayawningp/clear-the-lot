# Orange County home permit waits: data download

Prototype. Not legal, financial or lending advice. Check any record with the city before relying on it.

**A long wait does not prove the city caused it.** Neither source separates time the city held an application from time the applicant took to answer corrections, pay fees or pause a project.

## Files

| File | One row is | From |
|---|---|---|
| `waits_all_cities.csv`, `waits_by_city/` | one wait, for one city, source and housing type | both sources, labelled, never blended |
| `state_permit_records_all_cities.csv`, `state_permit_records_by_city/` | one entry a city reported to the state | state report only |
| `permit_records_city_portals/` | one housing permit or planning approval | that city's public permit portal |

Every file in a folder has the same columns. Portal permit records are offered only for cities the team has cleared (`publish_rows` in `data/portal/cities.json`). As of January 1, 2027 that is no city, so that folder is not made.

## The three waits

| Wait | Starts | Ends |
|---|---|---|
| application to approval | planning application | planning approval |
| application to permit | application date the source records (see `check_before_using`) | building permit issued |
| permit to final | building permit issued | final date in the source |

Months are days divided by 30.4375. City portal waits count applications from January 1, 2023 (permit to final: permits issued from then). State report waits count projects whose last step is dated 2023 to 2025. **Homes still waiting or being built are not counted, so recent waits read shorter than they will turn out to be.** The two sources count different things; do not average them.

## Columns in the waits files

- `records`: waits counted. Under 10, no median is given.
- `median_months`: half the records took less, half took more. `middle_half_from` and `middle_half_to` hold the middle 50%.
- `same_day_records`: both steps on one date. `left_out_below_zero`: later step dated before the earlier one.
- `housing_type`: from the words in the city's own permit type. "Type not named" means the name does not say. Planning waits are not split.
- `check_before_using`: known problems with that city's figure. `covers`: which records count.

## Columns in the records files

- Dates are as the source gives them (year-month-day). A blank means the source has none. In portal files, dates outside 2000 to 2026 are typing errors and left blank. A negative number of days means the source's dates are out of order.
- State files: `report_year` is the year of the city's report; the same project can appear in more than one report and as several rows. `date_after_report_year` is "yes" when a date falls after that year, which is an error in the published file.

## What is left out

Names, contacts, addresses, parcel numbers, permit numbers, project names and descriptions. Someone could still match a record's dates against the city's portal or the state's own file, which do show addresses.

## Sources

- State report: California Department of Housing and Community Development, Annual Progress Report Table A2, https://data.ca.gov/dataset/housing-element-annual-progress-report-apr-data-by-jurisdiction-and-year (downloaded November 7, 2026). The state lists it as Creative Commons CC0 (checked December 31, 2026).
- City portals: each city's public permit search, collected November and December 2026. Santa Ana: files the city released, permits issued January 2019 to July 1, 2024. Orange and Brea permit dates come from the state report.
