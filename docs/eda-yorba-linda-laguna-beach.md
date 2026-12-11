# Yorba Linda vs Laguna Beach: exploratory data analysis

> **Update, later on November 17, 2026:** the same-day report flag (plan step 15) now drops the 2020
> Yorba Linda rows this analysis found. Yorba Linda's ranked permit wait is 7.9 months, not 5.2;
> Laguna Beach's is unchanged at 12.5. The tables below describe the data before the flag;
> `python eda.py` now prints the flagged data.

**Written November 17, 2026.** An exploratory comparison of the two cities in the demo, with a focus
on outliers. Every table below is printed by `python eda.py` (no network, about a minute). Portal
figures also need the cached checks from `python apr_compare.py --city <city> --pipeline`.

> Prototype, not legal or financial advice. A long wait in this data does not prove the city caused
> it: neither source can separate city delay from applicant delay. Numbers here are for the team's
> judgment, not for a decision about a real project.

## Summary

1. **The demo's gap rests mostly on one year of Yorba Linda reporting.** Ranked, Yorba Linda takes
   5.2 months from approval to building permit and Laguna Beach 12.5 (2.4×). Without Yorba Linda's
   2020 approvals it is 8.3 against 12.6 (1.5×). For approvals from 2021 on, the two cities are
   even: 10.6 against 9.9 months, on thin data (7 Yorba Linda batches).
2. **Yorba Linda's 2020 report looks filled in, not measured.** In that one report, 11 rows give
   approval and permit on the same day and 8 rows give approval, permit and occupancy on the same day.
   No other report from either city does this. The city's permit portal has none of these permits.
3. **Laguna Beach's high outliers are real gaps in the APR, and they don't move its median.** Five
   approvals from 2015 to 2018 waited 54 to 82 months for a permit. Removing them moves the median
   from 12.5 to 12.1. Their cause is unknown.
4. **On permits each city's own portal confirms, the cities are close:** Yorba Linda 8.5 to 10.6
   months, Laguna Beach 10.5 to 11.6.
5. **Laguna Beach's still-waiting count is overstated.** For 16 of 47 projects the APR shows as
   waiting, the city's portal shows a housing permit issued after the approval.
6. **No current flag catches the 2020 problem.** Yorba Linda's same-day share is 21%, below the 50%
   flag, and its median is not near zero.

## Data and method

| | |
|---|---|
| APR data | `data/sample/oc_tablea.csv`, `oc_tablea2.csv`: Orange County rows of HCD's Housing Element Annual Progress Report, downloaded November 7, 2026 from [data.ca.gov](https://data.ca.gov/dataset/housing-element-annual-progress-report-apr-data-by-jurisdiction-and-year). Reporting years 2018 to 2025. Self-reported by cities, not verified by HCD. |
| Portal data | Laguna Beach Tyler EnerGov portal, records applied January 2023 to October 2026, pulled November 10, 2026 (committed). Yorba Linda Accela portal, pulled November 15 to 17, 2026 (not committed; see `terms_notes` in `data/portal/cities.json`). |
| Projects | `pipeline.build(1, 200)`: owner-occupied, non-ADU, 1 to 200 units, the population the ranking uses. Yearly rows are stitched into projects by parcel (`stitch.py`). |
| Unit of count | An **approval batch**: projects in one city whose stage started on the same day count once, with the median of their durations. A large tract approved on one day would otherwise count hundreds of times. |
| Outliers | Two rules. **High:** above the upper 1.5 × IQR fence of the city's batch durations for that stage (Q3 + 1.5 × (Q3 − Q1)). **Near zero:** under 1 month. No batch fell below a lower fence. |
| Months | Days ÷ 30.4375. |

**Read every number with these limits.** Approvals and permits reach the APR up to 15 months after
they happen. Recent approvals only count once finished, so recent years are biased toward short
waits. Small counts are labeled; a batch count under 10 is not enough to rank.

## 1. What is being compared

| | Yorba Linda | Laguna Beach |
|---|---:|---:|
| Projects | 211 | 177 |
| Of which applications still pending (step 4) | 9 | 2 |
| Median units per project | 1 | 1 |
| Largest project | 70 units | 4 units |
| Projects with conflicting dates across APR rows | 14% | 35% |
| Single-family detached / attached / 2 to 4 / manufactured | 203 / 4 / 1 / 3 | 125 / 41 / 11 / 0 |

Both cities are mostly one home at a time. Laguna Beach has more attached homes and small
multi-unit projects, and far more projects whose yearly rows disagree on a date.

## 2. How the waits are distributed

Median months by approval batch, with the middle half (Q1 to Q3) and the tails.

| Stage | City | Batches | Median | Middle half | 90th pct | Max | Mean | Same day | Under 1 mo | Still waiting |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Application → approval | Yorba Linda | 22 | 2.7 | 1.2 to 4.4 | 9.4 | 32.0 | 5.1 | 14% | 23% | 8 |
| | Laguna Beach | 56 | 2.3 | 0.0 to 5.2 | 23.9 | 67.6 | 7.2 | 25% | 39% | 2 |
| **Approval → permit** | **Yorba Linda** | 24 | **5.2** | 0.3 to 9.3 | 14.0 | 25.5 | 6.6 | 21% | 33% | 8 |
| | **Laguna Beach** | 48 | **12.5** | 8.8 to 26.4 | 47.9 | 81.8 | 20.2 | 0% | 0% | 36 |
| Permit → occupancy | Yorba Linda | 43 | 9.9 | 5.2 to 16.2 | 32.3 | 57.5 | 13.7 | 14% | 21% | 22 |
| | Laguna Beach | 39 | 33.8 | 21.8 to 47.5 | 57.6 | 101.1 | 37.2 | 0% | 0% | 56 |

The shapes differ more than the medians suggest:

- **Yorba Linda has a pile at zero.** A third of its approval → permit batches finish in under a
  month, and a fifth on the same day. The rest spread from about 4 to 25 months.
- **Laguna Beach has no zeros and a long right tail.** Its mean is 1.6 times its median on the
  permit wait, and its slowest tenth wait four years or more.
- **Laguna Beach's application → approval is two groups.** Many 2023 and 2024 applications were
  approved the same day they were submitted (median 0.1 and 0.0 months in those years), next to
  20 to 68 month waits for applications from 2018 and 2019. Its 2.3-month median sits between them.

## 3. The outliers

### Yorba Linda, under a month (approval → permit)

| Approval date | Months | Projects | Units | Type |
|---|---:|---:|---:|---|
| 2020-01-28 | 0.0 | 1 | 1 | Manufactured home |
| 2020-02-18 | 0.0 | 3 | 3 | Single-family |
| 2020-02-25 | 0.0 | 1 | 1 | Single-family |
| 2020-02-28 | 0.0 | 1 | 48 | Attached, conflicting dates |
| 2020-03-11 | 0.0 | 3 | 4 | Single-family |
| 2020-05-22 | 0.4 | 3 | 3 | Single-family |
| 2020-06-11 | 0.6 | 1 | 1 | Single-family |
| 2020-07-02 | 0.0 | 1 | 1 | Manufactured home |

**Every one is a 2020 approval.** The same projects also show 0 months from permit to occupancy
(Section 3, permit → occupancy, in `eda.py` output). By approval year, Yorba Linda's median is 0.3
months for 2020 and 3.6 to 12.6 for every other year with data.

**What the raw rows show** (one APR row carrying more than one stage date):

| City, report year | Rows with approval and permit | Same day | Rows with all three dates | All three equal |
|---|---:|---:|---:|---:|
| Yorba Linda 2020 | 38 | **11** | 27 | **8** |
| Yorba Linda 2018, 2025 | 4 | 0 | 0 | 0 |
| Laguna Beach 2021 to 2025 | 39 | 0 | 7 | 0 |

A home approved, permitted and occupied on one day is not possible. The likeliest reading is that
Yorba Linda's 2020 report filled several date fields with one date. That is **not confirmed**: the
city would have to say. **The city's permit portal has none of these permits** (Section 5).

### Yorba Linda, high

Two single homes, approved 2020-08-26 and 2022-11-09, waited 25.5 and 22.8 months. The fence is
22.6 months, so they barely qualify; they look like ordinary slow projects.

### Laguna Beach, high (approval → permit)

| Approval date | Permit date | Months | Units | Conflicting dates |
|---|---|---:|---:|---|
| 2017-03-15 | 2021-09-08 | 53.8 | 1 | no |
| 2017-02-09 | 2021-11-08 | 56.9 | 2 | yes |
| 2018-01-25 | 2022-12-12 | 58.5 | 4 | yes |
| 2015-10-13 | 2021-08-25 | 70.4 | 2 | yes |
| 2016-02-25 | 2022-12-21 | 81.8 | 2 | yes |

- **Not a stitching artifact.** The pipeline keeps a project's earliest approval date; HCD's
  definition is the last approval. Recomputing with the last approval before the permit changes 3
  of 54 projects and moves the median from 12.5 to 12.4. These gaps are in the APR as reported.
- **Cause unknown.** Possibly approvals that sat unused for years before a permit was pulled, or an
  older approval on the parcel that the city reported again. The portal can't test it: its pull
  starts with records applied in 2023, after these approvals.
- **They don't drive the median.** Without them it is 12.1 months.

Laguna Beach has one high outlier on permit → occupancy: a single home permitted 2016-07-01 that
took 101 months to occupancy.

## 4. How much the comparison depends on the outliers

Approval → building permit, median months (approval batches in brackets).

| Removed | Yorba Linda | Laguna Beach | Gap |
|---|---:|---:|---:|
| Nothing (as ranked) | 5.2 (24) | 12.5 (48) | 2.4× |
| Same-day batches | 7.4 (20) | 12.5 (48) | 1.7× |
| Projects with approval = permit = occupancy | 6.8 (22) | 12.5 (48) | 1.9× |
| **2020 approvals** | **8.3 (12)** | **12.6 (43)** | **1.5×** |
| Approvals before 2018 (Laguna Beach's tail) | 5.2 (24) | 12.1 (43) | 2.3× |
| **Keep only approvals from 2021 on** | **10.6 (7)** | **9.9 (25)** | **0.9×** |
| Each city's IQR outliers | 4.5 (22) | 12.1 (43) | 2.7× |

- Removing Laguna Beach's long tail barely changes anything. Removing Yorba Linda's 2020 cluster
  removes most of the gap.
- Removing IQR outliers *widens* the gap, because the IQR fence only trims the high side, and
  Yorba Linda's suspect values are at zero, inside its fence. A standard outlier rule would miss
  this problem.
- The "2021 on" row has only 7 Yorba Linda batches (below the 10 needed to rank) and is biased
  short for both cities, because recent approvals only count once finished. Treat it as a
  direction, not a number.

## 5. Against each city's own permit portal

`apr_compare.py --pipeline` looks for each ranked project's permit in the city's portal, on the
same parcel, with the nearest issue date within 400 days (`ASSUMPTION`).

| | Yorba Linda | Laguna Beach |
|---|---:|---:|
| Finished projects in the permit wait | 31 | 54 |
| Found in the portal | 18 | 21 |
| Same permit date in both | 15 | 13 |
| Median on found projects, APR dates | 8.5 (17 batches) | 10.5 (19 batches) |
| Median on found projects, portal issue dates | 10.6 | 11.6 |
| Not found: their APR median | 0.3 months (13 projects) | 14.3 months (33) |
| APR says still waiting | 11 | 47 |
| Of those, portal shows a permit issued | 2 | 16 |

- **The projects missing from each portal are different.** Yorba Linda's missing ones are the 2020
  near-zero cluster. Laguna Beach's are mostly permits from before 2023, which its pull does not
  cover; their wait (14.3 months) is in line with the rest.
- **On projects both sources agree on, the cities are close:** 8.5 to 10.6 months against 10.5
  to 11.6.
- **"Still waiting" is unreliable in the APR**, most of all for Laguna Beach: a third of its
  waiting projects already have a permit in the city's records. Any still-waiting figure shown for
  Laguna Beach should say so.

## 6. What this means

- **For the demo.** "Building in Yorba Linda saves about $56k per home" depends on the 2020
  cluster. The checked range (8.5 to 10.6 months against 10.5 to 11.6) is closer and harder to
  dispute. The team decides which to show; the README carries a caution until then.
- **For the ranking.** Neither flag rule nor the IQR rule catches the problem. A flag that would:
  a high share of rows where **one report gives approval and permit (or all three stages) on the same
  day**. Its threshold would be an `ASSUMPTION` to set. Not built yet.
- **For the method.** Checking a ranked number against the city's own records found what summary
  statistics did not. The same check is cheap to repeat for any city with a public portal.

## Open questions

| Question | Who can answer |
|---|---|
| Why does Yorba Linda's 2020 APR give approval, permit and occupancy on the same day? | Yorba Linda Planning; HCD (revised APRs are accepted, see `docs/plan.md` source [3]) |
| What are Laguna Beach's five 4 to 7 year gaps between approval and permit? | Laguna Beach Community Development; a portal pull of pre-2023 records |
| Did the 16 Laguna Beach permits the APR missed appear in a later report or under another row? | Next APR download; a parcel-level check |
| Should the demo keep Yorba Linda as the fast city? | The team |

## Reproduce

```
python apr_compare.py --city laguna_beach --pipeline   # portal check, committed data
python apr_compare.py --city yorba_linda --pipeline    # needs the local Yorba Linda pull
python eda.py                                          # every table in this file
```
