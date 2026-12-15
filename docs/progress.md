# Progress: city permit portal scraper

**Date:** November 10, 2026, last updated December 11. **Status:** working for three cities: Laguna Beach and Seal Beach (Tyler EnerGov, same fetcher) and Yorba Linda (Accela). Used to check the APR's dates (`data/portal/verification.csv`); not part of the app's numbers yet. Newest sections near the end.

> Prototype, not legal or financial advice. A long wait in this data does not prove the city caused
> it: the portal can't separate city delay from applicant delay.

## What we did

We tested whether a city's own permit portal can give us the dates the state APR data can't. It can.
We pulled Laguna Beach's public permit and planning records, linked entitlement approvals to housing
building permits, and merged everything into one file that tracks each property's dates.

| Step | Script | Output |
|---|---|---|
| Pull plans and permits, one month at a time | `energov.py` | `data/portal/laguna_beach_plans.csv`, `laguna_beach_permits.csv` |
| Link entitlements to housing permits | `portal_link.py` | `data/portal/laguna_beach_ent_to_permit.csv` |
| Merge into one timeline per site | `portal_master.py` | `data/portal/laguna_beach_master.csv` |

Run them with the project's `.venv` Python (the system Python has no pandas):

```
python energov.py --city laguna_beach --start 2023-01 --end 2026-10 --list-types
python portal_link.py --city laguna_beach
python portal_master.py --city laguna_beach
```

## Source

Laguna Beach Citizen Self Service (Tyler EnerGov):
<https://lagunabeachca-energovweb.tylerhost.net/apps/selfservice>, checked November 10, 2026.
Public search, no login.

**Not yet confirmed by a person:**

- That the city's own website links to this portal. The city site refused our automated request.
- The portal's terms of use. We found no `robots.txt` (404) and no terms page.

Both should be checked before any larger pull or before publishing results.

## What we pulled

Records applied January 2023 to October 2026:

| | Records | With a parcel number |
|---|---:|---:|
| Plans (planning and plan check cases) | 9,825 | 9,646 |
| Permits | 9,483 | 9,382 |

The portal reports 57,839 permits in total, so its history goes back well before 2023. We have not
pulled the earlier years.

We keep type, work class, status and the applied, issued, finaled, completed and expiry dates.
Addresses and parcel numbers are replaced with the same one-way hashes `extract.py` uses for the APR
sample. Permit numbers, project names and descriptions are never saved.

## What we learned about scraping

1. **Go slower than the advice suggests.** At one request every 4 seconds the portal reset the
   connection after about 50 requests. At one every 8 seconds, the remaining 216 requests finished
   with no errors. We don't know the portal's actual limit.
2. **The search needs an exact request shape.** Permit and plan searches fail with a server error
   unless the type and status filters are sent as `"none"` rather than empty. That is what the
   portal's own search page sends. We expect other Tyler cities to behave the same way, but have not
   tested one.
3. **Cache every month.** The first long pull failed partway. Because each finished month is saved,
   the re-run picked up where it stopped. The scraper also backs off for minutes on a dropped
   connection and stops on a 403 or 429.
4. **Each city needs its own type lists.** Type names are set by the city. Laguna Beach has 89 plan
   type and work class combinations and 119 for permits.

## Results

### Building permit application to issuance (first test, permits applied January to June 2025)

Across all 1,178 permits the median is 0 days, because 546 of the 1,014 issued permits were issued
the day they were applied for (reroofs, electrical, plumbing). The all-permit number says nothing
about housing. Housing-related types take months: new single-family homes had a median of 231 days
(7 issued of 10), and attached ADUs 127.5 days (14 issued of 20).

### Entitlement to building permit (permits applied January 2023 to October 2026)

Wait is from the last approved entitlement on the parcel to building permit issuance.

| Permit type | Housing permits | Linked and issued | Median months | Middle half (months) | Entitled, no permit yet | No entitlement found |
|---|---:|---:|---:|---|---:|---:|
| All housing types | 452 | 117 | 8.4 | 5.6 to 14.2 | 99 | 236 |
| ADU attached | 241 | 64 | 7.4 | 5.5 to 14.3 | 46 | 131 |
| ADU detached | 106 | 24 | 6.4 | 4.8 to 10.5 | 26 | 56 |
| New single-family residence | 88 | 23 | 12.6 | 10.4 to 15.1 | 26 | 39 |

- **Cross-check with the APR.** New single-family homes show a 12.6-month median here. `docs/plan.md`
  has 12.5 months for Laguna Beach from the APR. With 23 permits this could be coincidence, and
  the two samples are not the same projects, but it is our first comparison between the sources.
- **Projects still waiting.** The 99 entitled permits with no issuance have waited a median of
  13.0 months so far, longer than the median for those that finished. Medians of finished permits
  are biased short.
- **First or last entitlement.** 62 of the 117 had more than one entitlement on the parcel.
  Measured from the first one, the median is 9.9 months.

### Application to approval (same pull, from the master file)

`portal_master.py` also writes both waits onto each row of the master file: `days_apply_to_approval`
on plan rows and `days_approval_to_permit` on housing permit rows.

- **The master file is housing only.** It keeps housing permits (new single-family, ADU, new mixed
  use) and entitlement-type plans, and only at sites that have at least one housing record: 1,119
  records at 453 sites, down from 19,308 records at 5,288 sites. Reroofs, electrical, plumbing,
  remodels, additions and plan checks are dropped. ASSUMPTION: this is our reading of "housing
  relevant". Known gap: an entitlement for a new home with no building permit application yet can't
  be told apart from design review for a deck, so it is dropped until the permit appears.
- **Application to approval, all entitlements in the pull:** a median of 2.4 months across 969
  approved entitlements. Design review 2.3 (576), coastal development permit 2.4 (233), variance 2.8
  (78), conditional use permit 1.4 (39), ADU review 3.7 (33). The APR gives 2.3 months for Laguna
  Beach.
- **Application to approval, housing sites only (what the master file holds):** 2.6 months across
  405 approved entitlements.
- **Approval to permit, matched by site:** 8.3 months across 118 issued housing permits. The link
  file above matches by parcel only and finds 117.
- **Dates out of order:** in the full pull, 65 plans have a completed date before their applied
  date, 4 of them entitlements. They are not corrected. The cause is unknown.

## Assumptions

All of these are the team's choices, marked `ASSUMPTION` in the code and in
`data/portal/cities.json`. None is a city or HCD definition. A planner should review them.

| Assumption | What we chose |
|---|---|
| Which plans are entitlements | Design Review, Coastal Development Permit (not exemptions or waivers), Variance, Conditional Use Permit, ADU review, Second Residential Unit, parcel maps |
| Which are left out | "Residential Planning Entitlements" (1,371 records). Its only work class is "Zoning Plan Check", which looks like a step inside the building permit. Including it would shorten the waits. Unconfirmed. |
| When an entitlement is approved | Status is Approved, Completed, Cleared, or Cleared subject to requirements, and the record has a `completed` date |
| What the entitlement date is | The plan's `completed` date. What the city means by it is unknown. |
| Which permits are housing | New single-family, ADU and new mixed-use types. The portal has no "new multifamily" type. |
| How a permit finds its entitlement | Same parcel, entitlement completed on or before the permit was issued. Nothing in the search results says which entitlement belongs to which permit. |
| What "applied" means | Unknown. It could be the submittal date or the date the application was deemed complete. The team will decide how to treat it. |
| What a site is (master file) | Every address and parcel that any record connects |

## Where it gets things wrong

- **Half of housing permits found no entitlement.** 236 of 452. The cause is unknown: the approval
  may predate 2023, the project may be ministerial, or the parcel may not match.
- **The link can pick the wrong entitlement.** An unrelated approval on the same parcel, such as
  design review for a deck, can be linked to a later ADU permit.
- **Addresses and parcels don't always agree.** 147 addresses map to more than one parcel and 112
  parcels to more than one address. Likely reasons are ADUs with their own address, lot splits and
  condos, but we can't verify that from hashed data.
- **Some merged sites may be wrong.** Across the full pull, 145 of 5,288 sites join more than one
  address or parcel, and the largest joins 8 addresses and 35 parcels. Those large sites have no
  housing records, so they are not in the housing-only master file, where 22 sites join more than one
  key and none joins more than 2 addresses and 2 parcels. A wrong parcel number can still chain two
  unrelated properties.
- **The link and the master file group differently.** `portal_link.py` joins on parcel only and does
  not use the merged sites yet.
- **Small samples.** 23 issued new-home permits is not enough to rank a city.

## Second city: Yorba Linda (November 15, 2026)

Yorba Linda runs Accela Citizen Access, not Tyler EnerGov, so it needed a new fetcher, `accela.py`.
It writes the same columns as `energov.py`, plus a steps file with each record's dated history.
Results and the comparison with the APR are in `docs/plan.md` under "Yorba Linda, from the city
portal". The pulled rows are local only and are not committed (`terms_notes` in `cities.json`).

```
python accela.py --city yorba_linda --start 2023-01 --end 2026-10 --kinds permits --list-types
python accela.py --city yorba_linda --start 2023-01 --end 2026-10 --build-only
```

| | Requests | Records | Errors or blocks |
|---|---:|---:|---:|
| Planning records (Design Review, Conditional Use) | 332 | 150 | 0 |
| "Residential New Building" permits, first run | 317 | 150 | 0 |
| Same, second paging run (stopped: list not in date order) | about 470 | 62 | 0 |
| Parcel lookup, filtered by type (missed most permits) | 482 | 78 | 0 |
| Parcel lookup, unfiltered, 162 APR parcels | 558 | 98 | 0 |

About 2,200 requests in all over roughly six hours, at one every 8 seconds. One name-lookup failure
on our side; no refusals. 388 permits and 150 planning records are in the local files.

The parcel lookup needs the public APR rows with un-hashed parcel numbers, kept in the ignored
`data/raw/` folder:

```
python accela.py --city yorba_linda --start 2023-01 --end 2026-10 --parcels-from data/raw/yorba_linda_tablea2.csv --all-rows
```

`apr_compare.py` downloads those rows through the data.ca.gov API and prints the comparison:

```
python apr_compare.py --city yorba_linda --download
```

Result on November 15, 2026: 69 permits matched (65 ADU, 4 single-family); the APR permit date
equals the portal issue date for 63. For the 63 with an APR approval date: 7.8 months from approval
to permit, of which 1.4 months is approval to building application and 5.7 months is application
to issue (medians, so they need not add up).

What went wrong and was fixed: the first history parser split the page into text cells and let
multi-line staff comments, some with a name or phone number, into the step column of a local,
uncommitted file. The parser now matches only the step heading and the "Marked as ... on ..." line,
the cached file was scrubbed, and `tests/test_accela.py` checks that comment text is dropped.

## Plan steps 4 to 7 (November 17, 2026)

**Step 4, still waiting for approval.** `stitch.pending_applications()` turns Table A applications
with no approval yet into projects with only an application date. Rule: owner, non-ADU, has an APN,
the APN appears in no Table A2 row of that city (any tenure, as APN or prior APN), latest status
"Pending" (`ASSUMPTION`). 514 such applications; 507 within 1 to 200 units. The approval wait now
shows 414 still-waiting batches countywide. Limit: an application approved under a different APN
shows as waiting by mistake.

**Step 5, reporting flags** (`timelines.flags_for`, all thresholds `ASSUMPTION`):

| Flag | Threshold | Catches (10+ batches) |
|---|---|---|
| High same-day share | 50% or more of finished batches at 0 months (the app's old cut-off) | Anaheim (both), Fullerton (permit), Laguna Niguel (approval) |
| Near-zero median | under 1 month | San Juan Capistrano 0.4 (permit), Anaheim, Fullerton |
| Dates after the report year, or after the data pull | 5% or more of the stage's projects | Placentia (permit; also occupancy), Fullerton, La Habra (occupancy) |

Measured before choosing: 65% of approval dates sit in an EARLIER year than the report that lists
them. That is normal (a permit row carries the project's approval date forward), so only dates
AFTER the report year count. Those are rare: 17 permit dates and about 75 occupancy dates in owner
rows. One approval date is in 2028; future-dated durations are dropped. `app.py` now uses the same
`flagged` column instead of its own same-day check.

**Step 6, Laguna Beach APR against the portal.** `apr_compare.py --city laguna_beach --source sample`
reads the committed hashed sample, so nothing needs downloading. Portal side: housing permit types
only, dead statuses dropped (the first run without that filter paired APR permits with reroofs).

| | APR dates since 2023 | Portal record on the parcel | Matched | Same day | Within 30 days |
|---|---:|---:|---:|---:|---:|
| Building permit | 360 | 250 | 207 (178 ADU, 27 SFD) | 149 | 157 |
| Approval | 159 | 133 | 129 (81 ADU, 38 SFD) | 40 | 66 |

- For 39 permits the APR's permit date is the portal's **application** date. In Yorba Linda that was
  6 of 71. If Laguna Beach reports some permits by application date, its APR permit wait runs
  short; for the 82 with an APR approval date, approval to permit is 8.6 months on APR dates and
  11.3 with the portal's issue date. Unconfirmed: it could also be a wrong pairing.
- Approvals agree less well (median difference 0 days, middle half 71 days earlier to 13 later).
  A Laguna Beach home often has two approvals (a Coastal Development Permit and a Design Review),
  and the nearest-date pairing cannot tell which one the city reported.

**Step 7, one linking rule.** `portal_link.py` now groups records into sites with
`portal_master.py`'s rule (moved into `portal_link.site_keys`), and both use `linkable()`: an
approval links if it completed on or before the permit was issued (or today) and no more than
`MAX_LOOKBACK_DAYS` (1,096, `ASSUMPTION`) before the permit was applied for. Measured with no limit:
approval to permit application is 90 days at the median, 830 at most, so the limit cuts nothing
today. Result: both files give 452 permits, 118 issued at a median of 8.3 months, 102 waiting and
232 with no entitlement, identical permit by permit (before: 117, 99 and 236 in the link file).
The link file's `parcel_key` column is now `site_key`.

### The ranked 5.2 months, checked (November 17, 2026)

`apr_compare.py --city yorba_linda --pipeline` takes the exact projects `pipeline.build(1, 200)`
uses for Yorba Linda's approval → permit wait (31 finished, 11 still waiting, on 42 parcels) and
looks for each permit in the portal. The parcel lookup was first extended to those parcels:
`accela.py --parcels-from <their APR rows> --min-year 2018 --all-rows`, 21 new parcels, 68 requests,
13 new records; 12 parcels had no housing permit in the portal.

| | Count |
|---|---:|
| Finished projects in the 5.2 | 31 (24 batches) |
| With a portal housing permit on the parcel | 19 |
| Matched within 400 days | 18 |
| APR permit date = portal issue date | 15 (16 within 7 days) |
| Off by about a year | 2 (wrong pairing or a different permit; unknown) |

| Median, approval → permit | Months | Batches |
|---|---:|---:|
| As ranked, APR dates | 5.2 | 24 |
| Same 31, portal issue date swapped in where matched | 6.1 | 24 |
| Only the 18 matched, APR dates | 8.5 | 17 |
| Only the 18 matched, portal issue dates | 10.6 | 17 |

- **The 13 not in the portal are why the 5.2 is low.** 11 have APR permits from 2020, on 9
  approval dates; their APR approval-to-permit median is 0.3 months. 12 of their parcels have no
  housing permit in the portal at all. Why approval and permit are days apart is unknown (possible:
  an approval reported at plan check, or a pre-approved plan); the APR cannot tell us.
- **2 of the 11 "still waiting" projects have a permit in the portal,** issued February 2024 and
  April 2025 and since finaled. The APR did not report them, or reported them on another row.
- **All within the interval.** The ranking's 90% interval for Yorba Linda is 1.7 to 8.2 months;
  6.1 is inside it. 8.5 and 10.6 are on a subset and are not a replacement figure.

### Same-day report flag (plan step 15, November 17, 2026)

`stitch.drop_same_day_rows()` runs before stitching. For each city's report year it counts rows
that carry two stage dates (approval and permit, or permit and occupancy) and how many give both on
the same day. Measured first across all Orange County reports: most have 0 to 3 such rows; a few
have many. Rule (`ASSUMPTION`): flag a report with at least 5 such rows that are at least 25% of
its two-date rows; drop only those rows.

| Flagged report | Two-date rows | Same day | Share |
|---|---:|---:|---:|
| Fullerton 2025 | 95 | 87 | 92% |
| Fullerton 2024 | 29 | 20 | 69% |
| Yorba Linda 2020 | 38 | 15 | 39% |
| Garden Grove 2023 | 15 | 15 | 100% |
| Anaheim 2025 | 56 | 14 | 25% |
| Fullerton 2021 | 22 | 13 | 59% |
| Fullerton 2022 | 22 | 13 | 59% |
| San Juan Capistrano 2018 | 23 | 8 | 35% |
| Fountain Valley 2019 | 10 | 7 | 70% |

Not flagged, for comparison: Anaheim 2019 (15 of 149, 10%).

Effect (approval → permit, owner, 1 to 200 units): Yorba Linda 5.2 → **7.9 months** (24 → 19
batches; same-day share 21% → 0%); Laguna Beach unchanged at 12.5. The same 8 cities are rankable
on the permit wait; Fullerton now has 11 batches but stays flagged for dates after the report
year. On the approval wait only Garden Grove (12 → 11 batches) and Anaheim (31 → 23) change.

Verification refreshed (`data/portal/verification.csv`): Yorba Linda 16 of 20 ranked permits found
in its portal, 14 with the same date; 8.8 months on those (APR dates), 11.7 (portal dates).

Demo, recomputed with the app's own receipt code and checked in the app: Yorba Linda saves about
**$34,196 per home** against Laguna Beach (was $56,151), multiplier **3.5×** (was 5.1×). Dollar
figures are `ASSUMPTION`s.

### Laguna Beach ranked parcels and verification (plan step 13, November 17, 2026)

Parcel lookup on the 103 parcels behind Laguna Beach's two rankings (approval wait and permit
wait): 101 new, 204 requests at one per 8 seconds, one connection reset (waited 90 seconds, then
continued; no 403 or 429). The portal files now reach back to 2000 (plans) and 2010 (permits).

| `data/portal/verification.csv` | Yorba Linda | Laguna Beach |
|---|---:|---:|
| Finished permits in the ranked permit wait | 31 | 54 |
| Found in the portal | 18 | 44 |
| Same permit date | 15 | 38 |
| Median, ranked (APR) | 5.2 | 12.5 |
| Median on found permits, APR / portal dates | 8.5 / 10.6 | 12.5 / 12.9 |
| APR "still waiting", of which the portal shows a permit | 11 / 2 | 47 / 17 |
| Ranked approval dates checked / found / same day | not in portal | 105 / 86 / 43 |

- **Laguna Beach's permit wait holds.** On the 44 permits found, the median moves from 12.5 to 12.9
  months with the city's issue dates.
- **The five 54 to 82 month outliers:** the portal confirms the permit date for 4. In those 4 the
  building permit application came 2 to 5 years after the approval, so most of the wait is before
  any building application. For 2, the portal shows a newer approval than the APR's; measured from
  it (HCD's "last approval") they are 34.5 and 49.1 months, not 70.4 and 58.5. 2 have no approval in
  the portal to check.
- **Approvals agree less than permits:** 43 of 86 the same day, 57 within 30 days. As before, a
  home often has more than one approval.
- `portal_link.py` and `portal_master.py` re-run on the longer history: 493 housing permits (452
  before), 167 linked and issued (118), 106 waiting, 220 with no entitlement (232); identical permit
  by permit. 20 permits that had "no entitlement found" now link to an approval from before 2023.
  New single-family: 14.0 months on 59 permits (was 12.5 on 22).
- **33 portal records (none housing) carry 1901 as the applied date,** a placeholder. They don't
  reach any wait because they are not housing types; any new use of `applied` should drop them.

### Parcel lookup for EnerGov, and one command for both platforms (plan step 12, November 17, 2026)

- `energov.py --parcels-from <APR Table A2 CSV>`: every plan and permit on each APR parcel, any
  year. One request per module per parcel; the search results carry every date, so no record needs
  a second request (Accela needs two per record).
- **Parcel numbers must keep their dashes.** On 2 known Laguna Beach parcels, "123-456-78" found
  all 4 cached permits on each, plus 4 older ones; digits only found nothing (6 requests).
- `lookup.py --city <key>` picks the fetcher from `cities.json` ("platform"). Parcels mode by
  default; `--start --end` for recent months (EnerGov only); `--download` fetches the APR rows.
- Trial on 3 Laguna Beach parcels: 8 requests; the combined files now reach back to 2010
  (permits) and 2012 (plans). The full 424 parcels since 2018 are not run yet.
- Laguna Beach's public APR rows (916, 2018 to 2025) were fetched from data.ca.gov into
  `data/raw/laguna_beach_tablea2.csv` (ignored: real parcel numbers).
- `portal_link.py` and `portal_master.py` were not re-run, so their files still reflect the
  2023-on pull.

### Yorba Linda vs Laguna Beach, exploratory analysis (November 17, 2026)

Full write-up: [eda-yorba-linda-laguna-beach.md](eda-yorba-linda-laguna-beach.md). Reproduce with
`python eda.py`. Headlines:

- Approval → permit is 5.2 vs 12.5 months as ranked (2.4×). Without Yorba Linda's 2020 approvals
  it is 8.3 vs 12.6 (1.5×); for approvals from 2021 on, 10.6 vs 9.9 (thin: 7 Yorba Linda batches).
- Yorba Linda's 2020 report has 11 rows with approval and permit on the same day and 8 with
  approval, permit and occupancy on the same day. No other report from either city does this.
- Laguna Beach's five 54 to 82 month outliers (approvals 2015 to 2018) are in the APR as reported;
  removing them moves its median from 12.5 to 12.1.
- On permits each portal confirms: Yorba Linda 8.5 to 10.6 months, Laguna Beach 10.5 to 11.6.
- 16 of Laguna Beach's 47 APR "still waiting" projects have a permit issued in the portal.
- `apr_compare.py --pipeline` now works for Laguna Beach too (committed data).

### Address search (plan step 10, November 17, 2026)

`accela.py --addresses-from data/raw/yorba_linda_tablea2.csv` searches the portal by street
address for APR rows whose parcel has no match yet, and records which permits each address
returned (`cache/yorba_linda/address_hits.csv`, hashes only). `apr_compare.py` now joins on that
address first, then on the parcel.

- 4 test addresses with a known answer: 4 found (8 requests).
- 15 addresses searched in all (6 tract, 9 other), 34 requests at one per 8 seconds.
- Tract: 0 of 6 have a new-building record in the portal. Other: 7 of 9 have one; 2 new matches.
- `apr_compare.py`: 71 matched (67 ADU, 4 SFD); 69 on parcel, 2 on address; 65 of 71 identical.
- Conclusion and caveats below, "From the plan", Step 10.

## November 20, 2026: ADUs counted, Pending split, Laguna Beach record numbers

**Team decisions:** ADUs count, because they add homes. "Pending" in the APR is not proof that an
application is still waiting.

**ADUs.** `stitch.ranked_rows()` keeps owner rows of every other home type plus every ADU row
(about 4 in 5 OC ADU rows are reported as rentals). `stitch.stitch_by_kind()` stitches ADU rows
apart from other rows, so an ADU and the main house on one parcel are two projects (`ASSUMPTION`),
and an ADU application joins only the ADU. Switch: `INCLUDE_ADUS` in `stitch.py` (on), "Count ADUs"
in the app (on), `apr_compare.py --pipeline --no-adus`. Each city table in the app shows a "Without
ADUs" column.

| Figure (1-200 units) | With ADUs | Full homes only |
|---|---|---|
| Ranked rows / projects | 48,571 / 21,111 | 32,968 / 11,807 |
| Yorba Linda permit wait | 6.5 months (119 batches) | 7.9 (19) |
| Laguna Beach permit wait | 8.0 months (156) | 12.5 (48) |
| Approval waits, both demo cities | flagged near-zero | 2.7 and 2.3 months |
| County typical permit wait | 5.0 months | 11.0 |
| Demo receipt, 6 homes, default `ASSUMPTION` costs | about $12.1k per home, 1.9× | about $33.7k per home, 3.5× |
| Portal check, Yorba Linda | 89 of 131 found, 77 same day | 16 of 20, 14 |
| Portal check, Laguna Beach | 92 of 182 found, 64 same day | 44 of 54, 38 |

**Pending.** Each Pending application with no approval in any report is now *waiting*, *status
unknown* or *portal contradicted* (`pending_status`). Status unknown: filed longer ago than the 90th
percentile of finished OC approval waits for the same kind of home, leaving out same-day batches
(19.0 months full homes, 9.5 ADUs; `ASSUMPTION`, `STALE_PENDING_QUANTILE`). Portal contradicted: a
portal cleared to publish (Laguna Beach only) shows an approval or housing permit on the parcel on
or after the application date. Only *waiting* counts as still waiting; the app shows "Status
unknown" in its own column. With ADUs: 1,680 Pending, 744 waiting, 932 status unknown, 4
contradicted. Full homes only: 514, 302, 211, 1. Medians do not change.

**Laguna Beach record numbers.** 4 requests on November 20, 2026, 8 seconds apart: the portal's
search form and one page each of November 2026 permits and plans. Only masked patterns and counts
were printed. `R<yy>-` is every residential building permit; `ZPC-<yyyy>-` is Zoning Plan Check.
Recorded in `cities.json` (`record_number_formats`). Its "Residential Planning Entitlements" type is
not in our approval list; see plan step 16.

Tests: 55 pass (6 new in `tests/test_adus_pending_status.py`).

## November 20, 2026: Seal Beach, the second EnerGov city (plan step 8)

**Terms.** The live Terms of Use page is gone (HTTP 404, not found by the site search either). A team
member read and saved the [Internet Archive copy of August 14, 2026](https://web.archive.org/web/20260814194443/https://www.sealbeachca.gov/Terms).
It is silent on automated access, forbids obtaining information "through any means not intentionally
made available or provided for through the Web Site" and reserves all rights in the site's contents.
**Team decision:** pull, using only the portal's public search at one request every 8 seconds, with the
rows kept out of git (`data/portal/seal_beach_*.csv` is ignored). Only aggregates are committed.

**Pull.** `python energov.py --city seal_beach --start 2023-01 --end 2026-10 --list-types`: 176
requests in all (6 for a first month, 170 for the rest), no refusals, one dropped connection on our
side (recovered after 90 seconds). 9,726 permits (applied 2023 onward) and 1,274 planning records
(applied August 2024 onward, the portal's launch). No code change.

**Type lists** (`ASSUMPTION`, in `cities.json`, for a planner): housing permits are residential new
construction (20 since 2023, not void) and ADUs (27). Approvals are the discretionary planning types,
including Coastal In-Concept Review. Left out for a planner: "Development Permit, Residential" (35,
meaning unknown) and "Other - Planning Applications" (940, meaning unknown).

| What | Result | Rankable? |
|---|---|---|
| Approval → building permit, portal (`portal_link.py`) | 47 housing permits; 8 linked and issued, median 9.2 months; 30 with no approval found | No: under 10 |
| Approval → building permit, APR | 4 batches, median 0.6 months, high same-day share | No |
| Application → approval, portal | 160 approved planning applications of every kind, median 2.1 months (Site Plan Review 1.8, Coastal In-Concept 2.6) | Not housing-only |
| Building application → issue, portal | 34 issued housing permits, median 4.9 months (ADUs 4.7 from 20, new homes 7.2 from 14) | A split the APR can't give |
| APR permit dates vs portal | 10 of 11 matched permits identical | Checks out |
| APR approval dates vs portal | 2 of 2 matched within 7 days | Too few |

**What it shows.** The EnerGov path carries over without code changes. A small city with a young portal
does not become rankable: the portal only reaches back to August 2024 for approvals. The APR's permit
dates again agree with the city's own records.

## November 21, 2026: sensitivity check of the planner checklist rules

A methods reviewer asked whether the checklist's data-quality and scope rules move cities in the
rankings. `sensitivity.py` reruns `pipeline.build(1, 200)` with one rule off at a time and compares
the city order with the published baseline. Rules are switched off by setting module values for one
run and restoring them; `pipeline.py`, `stitch.py` and `timelines.py` are unchanged.

```
python -m pytest -q tests/test_sensitivity.py   # 17 gates, about 1 minute
python sensitivity.py                           # prints the comparison
```

`sensitivity_check.ipynb` runs the same code (imported from `sensitivity.py` since December 11, 2026;
before that it held a copy), the gates and the results with written notes. Run it from the repo root.

**Method.** Ranked = 10 or more finished batches and no flag. Batches are the pipeline's own (same
city, stage and start date). Compared among cities ranked in both versions: Spearman's rank
correlation, and cities that move 3 or more places (`ASSUMPTION` of this check). The two
Kaplan-Meier versions change the approval wait only, keep the baseline's flags, and censor an open
application at Dec 31 of the last report year that listed it as Pending (the APR status is a
year-end snapshot). Their medians use the midpoint convention, so with nothing open they equal the
ordinary median.

| Version | Approval wait: ranked, correlation | Permit wait: ranked, correlation | Cities that move 3+ places |
|---|---|---|---|
| Baseline | 8 | 10 | |
| Rule 11 off | 9, 1.00 | 10, 1.00 | none |
| Rule 12 off | 11, 1.00 | 13, 1.00 | none |
| Rule 14 off | 11, 1.00 | 9, 0.98 (Anaheim flagged) | none |
| Rules 11, 12, 14 off | 19, 1.00 | 15, 0.44 | Anaheim 10th to 1st (15.8 to 0 months) |
| Kaplan-Meier, "waiting" open | 8, 0.83 | unchanged | Garden Grove 4th to 7th |
| Kaplan-Meier, stale Pending open too | 8, 0.29 | unchanged | San Clemente 2nd to 7th, Garden Grove 4th to 8th, Santa Ana 8th to 5th |
| Rentals included | 10, 0.98 | 12, 1.00 | none |
| Rentals included, no 200-unit cap | 10, 0.98 | 14, 1.00 | none |

What it means is in `docs/discoveries.md` (November 21, 2026). The planner checklist has a
"Sensitivity check" section and a tested result in the rows for rules 6, 8, 11, 12, 14 and 16. No
rule was changed: that waits for the planner (plan step 9).

Tests: 75 pass (17 new in `tests/test_sensitivity.py`). Run on pandas 3.0.5; `requirements.txt`
pins 3.1.1.

## December 1, 2026: stale-Pending rule checked against the portals (checklist row 16)

`python pending_check.py` takes every APR "Pending" application in the three portal cities, as
`pipeline.py` labels it (*waiting* or *status unknown*, by age), and looks up the parcel hash in that
city's portal pull already on disk. No request was sent to any portal. Aggregates only:
`data/portal/pending_check.csv`. Portal outcome on the parcel, after the APR application date:
**moved on** (approved entitlement or issued housing permit), **in process** (a live housing permit or
entitlement plan, none approved yet; void, withdrawn, cancelled, denied and expired plans left out,
`ASSUMPTION`), or **no record**.

| City | Label | Pending | Moved on | In process | No record |
|---|---|---:|---:|---:|---:|
| Laguna Beach | status unknown | 20 (2 full homes, 18 ADUs) | 4 | 4 | 12 |
| Seal Beach | status unknown | 17 (7 full homes, 10 ADUs) | 3 | 7 | 7 |
| Seal Beach | waiting | 4 (full homes) | 1 | 3 | 0 |
| Yorba Linda | status unknown | 7 | 0 | 0 | 7 |
| Yorba Linda | waiting | 12 | 0 | 1 | 11 |

What it shows:

- **The sample is small: 60 Pending applications, 41 with a usable portal check** (Laguna Beach and
  Seal Beach). Yorba Linda tells us nothing: its pull looked up only parcels with an APR approval row,
  and a Pending application has none by definition (1 of 19 parcels was in the pull).
- **Rows labelled *waiting* hold up.** 1 of 4 (Seal Beach) had moved on; 3 are in process in the
  portal, as the label says.
- **Rows labelled *status unknown* are mixed, not mostly finished.** Of 37, 7 had moved on (the
  APR's "Pending" was out of date) and 11 have a live record in the portal (Seal Beach plans mostly
  "Resubmittal Required"; Laguna Beach "In Process"). Those 11 may still be waiting, and the rule
  leaves them out of the approval wait. 19 have nothing in the pull.
- **What it means for row 16:** the age cutoff does not separate finished from waiting; in these two
  cities more stale rows look still open than finished. That fits the sensitivity check (Kaplan-Meier
  with stale Pending kept open reorders the approval wait). Too few rows to change the rule; it is
  evidence for the planner.
- **Laguna Beach agrees with the pipeline:** the 4 moved on are the 4 `portal_contradicted` rows.

The portal's statuses are the cities' words; what "Resubmittal Required" or "In Process" means for
how long an application stays open is unknown.

## December 1, 2026: same-day rule against the portals (checklist row 14): not answerable yet

`python same_day_check.py` joins every APR same-day row in the three portal cities (approval = permit,
or permit = occupancy; dropped by `stitch.drop_same_day_rows` or not) to the nearest housing permit on
the parcel in the portal pull, and reads the portal's applied, issued and finaled dates. No request was
sent. Aggregates: `data/portal/same_day_check.csv`.

**Result: 2 of 37 rows found, too few to say anything.** Only Yorba Linda has flagged reports among the
portal cities (2020 and 2022, 28 rows dropped); Laguna Beach (4 rows, 2022), Seal Beach (3, 2020) and
Yorba Linda 2021 (2) are same-day rows in reports that are not flagged. Why so few:

- Laguna Beach and Seal Beach were pulled by month from January 2023; these rows are 2020 to 2022.
- Yorba Linda's parcel lookup covered APR rows from 2023 and the parcels behind the ranked wait. The
  dropped rows are not in the ranked wait, so 23 of their 26 parcels were never looked up.

To answer it: a parcel lookup on those parcels only (`accela.py --parcels-from` with the Yorba Linda
rows, about 75 requests and 10 minutes at 8 seconds each, estimated from the 21-parcel run on
November 17). Anaheim, whose ranked permit wait this rule sets, has no portal pull; the rule cannot be
checked there from portal data yet.

Seen on the way: 2 Laguna Beach permits in the pull have an issue date after December 1, 2026 (a
demolition and an electrical permit, not housing types). They touch no figure.

## December 2, 2026: checklist answers recorded; Expired permits (checklist rows 26, 34, 38)

The checklist came back with CrossBeam's answers. The team checked them (see `docs/discoveries.md`,
December 2) and sorted the 38 rows in "Checklist answers" (now below, "From the plan"): 23 adopted, 13 held, 2 open
for a City.

First adopted rule coded: an **Expired** portal permit counts in the permit wait when it has an issue
date, and is dead when it has none. `cities.json` has a new list per city,
`permit_dead_unless_issued_statuses` (`["Expired"]` for Laguna Beach, Seal Beach and Yorba Linda;
Expired removed from Seal Beach's and Yorba Linda's `permit_dead_statuses`).
`portal_link.is_dead_permit()` applies both lists and is used by `portal_link.py`, `portal_master.py`
and `apr_compare.py`. Test: `test_expired_counts_only_when_issued` in `tests/test_portal_link.py`.

Result: **no figure changed.**

| City | Housing permits | Expired | Expired with an issue date | Effect |
|---|---:|---:|---:|---|
| Laguna Beach | 532 | 4 | 4 | None: Expired was never on Laguna's dead list |
| Seal Beach | 52 | 0 | 0 | None |
| Yorba Linda | 289 | 53 | 2 | Now counted; no match in `verification.csv` changed |

The 60 to 89 Expired Laguna Beach permits counted on December 2 are almost all non-housing types.
`apr_compare.py --pipeline` rerun for Laguna Beach and Yorba Linda: identical figures, new
`checked_on` dates in `verification.csv`. Laguna Beach's link file today: 493 housing permits, 167
issued (median 9.9 months, last approval), 106 waiting, 220 with no entitlement; the November 10
figures above (452, 117, 8.4) are from the first pull.

Housekeeping: scipy installed from `requirements.txt` (the venv lacked it, so
`tests/test_sensitivity.py` could not run); an untracked `Claude outputs/` folder holding an identical
copy of `sensitivity.py` and its test was deleted, because pytest picked up the copy.

## December 8, 2026: tract permits (checklist row 9) and old dates (row 13)

**Row 9.** Measured first on all 32 cities with a permit wait, three at a time, with data checks
after each group (the "now" figures reproduced the published ones). Two ways to find a tract, since
APNs are hashed: same permit day alone (merged 9 groups, 7 of them unrelated projects; moved Anaheim
15.8 to 16.6 months for the wrong reason) or same permit day and same parent parcel. The team chose
the second. Coded: `stitch()` keeps each project's parent parcel (`prior_apn_norm`, hashed);
`timelines.batches()` joins permit-wait batches whose finished non-ADU projects share a permit date
and a parent parcel; switch `timelines.TRACT_BATCHES`. **No figure changed**: no two approval dates
share a permit day and parent in today's data (Tustin's 18 homes permitted July 9, 2019 are two
phases on two parent parcels). A scratch count had said it would merge Tustin; that count was wrong
(see `docs/discoveries.md`, December 8).

**Row 13, old dates.** `timelines.durations()` drops a wait whose start date is more than
`OLD_DATE_YEARS` (10, `ASSUMPTION`) before the project's first report year, and `summarize()` counts
them in `old_dates`.

| City and stage | Batches before → after | Median before → after (months) | Old dates |
|---|---|---|---:|
| San Juan Capistrano, permit wait | 36 → 34 | 0.5 → 0.5 (still flagged near-zero) | 11 |
| San Juan Capistrano, approval to occupancy | 31 → 29 | 9.7 → 9.5 | 11 |
| Laguna Beach, approval wait | 166 → 165 | 0.1 → 0.1 (still flagged) | 1 |
| Laguna Beach, permit wait | 156 → 155 | 8.0 → 8.0 | 1 |
| Laguna Beach, approval to occupancy | 83 → 82 | 22.6 → 22.2 | 1 |

Both ranked orders are unchanged (`sensitivity.py`: new variants V8 and V9 each give rank
correlation 1.00 and no city entering or leaving). `apr_compare.py --pipeline`: Laguna Beach 182 →
181 finished permit waits in `verification.csv`, other columns identical; Yorba Linda identical.
Tests: `tests/test_tract_old_dates.py` (10 new); 86 passed.

**Row 13, dates after the report year.** These were counted toward the 5% flag but still used in
the median. Now `timelines.durations()` drops a wait whose start or end date falls after the year of
the report that listed it (switch `DROP_LATE_DATES`), and `summarize()` counts them in `late_dates`.
The flag is unchanged (18 city-stages flagged before and after).

- 507 waits dropped (110 without ADUs); 33 city-stages change. Most are building permit → occupancy
  in Fullerton (202 waits; 143 → 90 batches, 10.1 → 8.7 months, already flagged).
- Mission Viejo's permit wait falls from 16 to 9 batches, below the 10 needed for a median; it was
  flagged and unranked already.
- Rankings: no city enters or leaves. Approval wait: Placentia 1.544 → 1.528 months, now tied with
  San Clemente (1.528) for 2nd; their intervals overlap almost entirely (1.17 to 1.78 and 1.00 to
  2.09). Permit wait order unchanged. `sensitivity.py` V10 (rule off): rho 0.99 and 1.00.
- Demo, full homes only: Laguna Beach permit wait 12.5 (48 batches) → 12.4 (46); waiting cost of
  choosing Laguna Beach for 6 homes about $33.7k → $32.5k per home, gap 3.48× → 3.39×
  (`ASSUMPTION` costs). Counting ADUs: unchanged (8.0 and 6.5 months).
- `verification.csv`: Laguna Beach 181 → 178 finished permit waits, 92 → 91 found in the portal;
  medians identical. Yorba Linda identical.

Tests: 3 more in `tests/test_tract_old_dates.py`; 89 passed.

**Labels (checklist rows 1 and 2).** The approval wait is now "Complete application → entitlement"
("Complete application to approval" in the app), after HCD's 2026 APR Instructions, Definition 4.
`timelines.STAGE_NOTES` holds one sentence per wait: the approval wait starts at completeness, and
the permit wait includes the applicant's time preparing construction plans (no building-permit
application date in Table A2). The app shows both under the step tables and links the 2026
Instructions on the limitations tab; the board memo lists both as limitations. The app's older
"HCD instructions" link is kept beside the new one: its caption ("dates are reported only in the
year they happen") was not checked against the 2026 edition. Checked with a headless app run
(`streamlit.testing`): no errors, new wording shown, old name gone. No figure changed.

**Rest of the adopted checklist table.** Every row checked; three coded. No figure changed: the
summaries with and without ADUs are identical to the last commit's, and so is `verification.csv`.

| Row | Result |
|---|---|
| 7 | `stitch.flag_adu_with_house()`: an ADU sharing its parcel and an application or approval date with a house project gets `adu_with_house`. 50 flagged (353 ADUs share a parcel with a house). Their permit wait: 11.7 months (7 finished) against 3.9 for other ADUs. Flag only. |
| 17 | `pipeline.mark_portal_contradicted()`: only an issued housing permit or an approved housing planning case of the same kind (ADU or not, `ADU_TYPE_WORDS`, `ASSUMPTION`) contradicts a Pending application. Before: 4 contradicted, 3 of them ADUs closed only by a "Design Review - Administrative". Now 1 (a new house with a new-house permit); the 3 are status unknown, being older than the stale cut-off. |
| 38 | Yorba Linda: Withdrawn (6 housing permits, none issued) added to dead; Cancelled not used; "Exp Plancheck" (3, none issued) and "Exp Permit" (1, issued) treated as Expired (`ASSUMPTION`). |
| 22 | Laguna "Multifamily Permit" / "(OLD)": 5 records, not 6; none issued since 2018, none on an APR parcel. JADUs: in the ADU planning case type (100); no permit type names them. |
| 28 | Seal Beach: no JADU type or work class; ADU permits are all work class "ADU". |
| 30 | Seal Beach park records: 2 (Issued 1, Fees Due 1). Whether they install a new home is unknown. |
| 37 | Yorba Linda: issued date in the record equals the issued step for 187 of 187 housing permits. |
| 4 | No appeal records in any portal; Laguna's "appeal" hits are coastal permits in an appealable zone. |
| 3, 8, 10, 15, 19, 24, 25, 36 | Already what the code does. |
| 31 | Waits on rows 32 and 33 (held). |
| 35 | Not done: needs a team decision. |

Tests: 3 more in `tests/test_adus_pending_status.py`; 92 passed.

**`PROJECT_TYPE` added (plan item 6).** The full statewide download is no longer on this machine,
so `extract.py` gained `--from-api`: Orange County rows only, kept columns only (no notes, names or
tracking IDs), through the data.ca.gov datastore API, sorted by record id, one request every 8
seconds (3 for Table A, 11 for Table A2). The resources were modified on data.ca.gov on December 4,
2026. Table A came back identical to our sample except for the new column, and was rewritten in its
committed row order (each line = old line + `PROJECT_TYPE`). Table A2 came back with one duplicate
Garden Grove row; its committed sample was kept unchanged. `clean_a` adds `project_type`. Pipeline
summary identical. Fill rate and reach in `docs/fields.md` and `docs/discoveries.md`. Tests: 2 new
in `tests/test_pipeline.py`; 94 passed.

## December 11, 2026: San Juan Capistrano's approval dates set aside (checklist row 12)

Answers to rows 12, 20, 29 and 33 came back (from the checklist's source, not the cities) and were
checked against our data (`docs/discoveries.md`, December 11). Rows 20, 29 and 33 needed no code.
For row 12 the owner chose option (a): `pipeline.APR_APPROVALS_NOT_ENTITLEMENTS` blanks San Juan
Capistrano's APR approval dates after the same-day rule, and `flag_unreliable_approvals()` gives
each of its approval stages (approval wait, permit wait, approval → move-in) a row with n = 0 and
the flag "approval dates not entitlements", in all three summaries. The app shows a flag's reason
now even when a city has fewer than 10 batches.

Compared with the last commit, run side by side:

| San Juan Capistrano | Before | After |
|---|---|---|
| Permit wait | 0.5 months, 34 batches, flagged near-zero | unknown, flagged |
| Approval → move-in | 9.5 months, 29 batches | unknown, flagged |
| Approval wait | 1 batch | unknown, flagged |
| Building permit → move-in | unchanged | unchanged |

Nothing else changed: no other city-stage, both rankings, the Pending split (721 waiting, 958
status unknown, 1 contradicted) and the stale cut-offs (17.7 and 9.2 months). The countywide pool
(`pooled_baseline`, computed but not shown anywhere) moves: permit wait 4.96 → 5.09 months, approval
→ move-in 13.54 → 13.78. Checked with a headless app run on San Juan Capistrano: no errors, reason
shown. Tests: 1 new in `tests/test_pipeline.py`; 95 passed.

## December 11, 2026: Laguna Beach zoning plan checks (checklist rows 23 and 27, plan step 16)

The owner adopted the recommendations for the held rows. Rows 5, 18/21, 32 and 16 closed with no
code. Row 35: Yorba Linda's portal check now prints "ADUs and houses together"
(`portal_check_label` in `cities.json`).

Rows 23 and 27 are coded in `portal_link.zpc_roles()` with the rule in `cities.json` (`zpc_rule`).
A Laguna Beach "Residential Planning Entitlements" record with work class "Zoning Plan Check" (ZPC),
approved, is:
- **the approval**, when no discretionary case is filed on the parcel within 365 days after it
  (`ASSUMPTION`: the window is the team's choice; 76% are followed within 730 days). The cases that
  count are Design Review, coastal development permit, variance and use permit. Coastal exemptions
  and waivers do not count (row 24).
- **the start**, otherwise: the master file gives the case `approval_wait_start` = the ZPC's applied
  date and `days_start_to_approval`.

`approval_keys()` is now the one list of approvals in `portal_link.py`, `portal_master.py` and
`apr_compare.py`. `pending_check.py` and `same_day_check.py` are unchanged: they are the December 1
checks as run.

| Laguna Beach portal | Before | After |
|---|---|---|
| Housing permits with no approval found | 220 | 168 |
| Issued and linked to an approval | 167 | 210 |
| Median approval → permit, portal dates | 9.9 months | 8.4 months |
| Master file rows | 1,343 | 1,716 (ZPCs: 259 starts, 114 approvals) |
| Approvals whose wait starts at a ZPC | 0 | 317; their approval wait median 2.8 → 4.9 months |
| APR approval dates matched to an approved portal record | 168 (71 same day) | 177 (73 same day) |

64 permits changed the approval they link to. Of the approved ZPCs, 611 (63%) are followed within
365 days, not the 68% of December 2, which counted exemptions and waivers as follow-ups. The APR
rankings do not change: they do not use the portal. The APR-to-portal permit check
(`verification.csv`) is unchanged except the approvals columns. Tests: 4 new in
`tests/test_portal_link.py`; 99 passed.

## December 11, 2026: ministerial and discretionary apart (checklist rows 6 and 11)

An extra figure, not the ranking. `stitch.project_types()` gives each project the type its Table A
rows of the 2023 reports on report (field 14, `PROJECT_TYPE`; `PROJECT_TYPE_FROM_YEAR = 2023`,
because earlier reports almost never fill it). Rows that disagree make the project "both", left out.
`pipeline.build()` returns `summary_project_type` (by city and type) and `project_type_counts`; the
app shows the two chosen cities in the expander "Ministerial and discretionary apart (2023 to 2025
reports only)". Rentals stay out, as decided. Row 11 (same-day flag on discretionary rows only) is
covered by row 14.

Projects (1 to 200 units, ADUs counted): Ministerial 4,462, Discretionary 238, both 32, none 18,015.
Finished batches countywide: approval wait 597 ministerial and 91 discretionary; permit wait 432 and
26. Only Dana Point (3.3 months, 20 batches) and Laguna Beach (24 batches) have 10 or more
discretionary approval batches. Laguna Beach's are flagged: a high same-day share and a near-zero
median, which is odd for discretionary review and unexplained (26 of its 39 discretionary projects
are not ADUs, so ADUs do not explain it; a question for the City). No city has 10 discretionary permit-wait batches. The ranked summary is
identical to before (compared file to file). Checked with a headless app run: no errors. Tests: 2
new in `tests/test_pipeline.py`; 101 passed.

## December 11, 2026: same-day ADU rows have no approval step (checklist row 14)

Measured first and shown to the owner, who chose version B. `stitch.recode_no_approval_step()`
blanks the approval date of every ADU row whose approval and permit fall on the same day, in every
city and report (3,195 rows; switch `stitch.ADU_SAME_DAY_NO_APPROVAL`). Such a project leaves the
approval wait (no end), the permit wait (no start) and approval → move-in. The same-day report rule
then runs on the recoded rows but judges reports on the rows as reported (`flag_on`), so the same
22 reports stay flagged; it drops 248 rows instead of 3,397 (`same_day_rows_dropped` now counts rows
actually removed). New sensitivity variant `V11_no_approval_recode_off`.

| | Before | After |
|---|---|---|
| Rankings (approval and permit wait, with and without ADUs) | | no city enters, leaves or moves |
| Laguna Beach permit wait, ADUs counted | 8.0 months (155 batches) | 8.1 (152) |
| Yorba Linda permit wait, ADUs counted | 6.5 (119) | 6.6 (118) |
| Westminster approval wait | 3.5 (405) | 3.6 (404) |
| Full homes only | | unchanged |

The small moves come from the 45 recoded rows outside flagged reports, which counted as 0-month
waits before. Version A, flagging reports after the recode, was measured and not chosen: 22 reports
fell to 4, Anaheim's same-day house rows came back (permit wait 0.0, flagged, out of the ranking)
and Fullerton entered the approval ranking at 4.7 months. Not done: an ADU application → permit
figure (Anaheim's 1,106 and Laguna Beach's 167 ADUs with no approval step have a median of 0.0
months, so their application date is the permit date). Tests: 1 new in
`tests/test_tract_old_dates.py`; 102 passed.

## December 11, 2026: ADU application → permit, an extra figure (checklist row 14)

At the owner's request. `pipeline.build()` returns `summary_adu_no_approval`: ADUs with a building
permit and no approval date (the recoded same-day rows, or none reported), from the complete
application to the permit issued (stage `app_bp`, `timelines.ADU_STAGE_DEFS`; `durations()` and
`summarize()` take an optional `stages`). Finished only, by construction. Not in the ranking: the
ranked summary is unchanged. The app shows it in the expander "ADUs with no approval step", with Gov.
Code § 66317(a)(3)'s 60 days (about 2.0 months) as a reference, not a pass/fail line: the figure ends
at permit issue, which can follow the approval, and the 60 days can be tolled or delayed.

8,243 such ADU projects; 5,297 have an application date and are counted. 20 cities have 10 or more
batches. Flagged near-zero: Anaheim (780 batches, 0.0 months), Laguna Beach (148, 0.0), Tustin (13,
0.0), Villa Park (0.2). Unflagged, fastest to slowest: Lake Forest 1.8, Stanton 2.5, La Habra 3.9,
Garden Grove 4.3, Westminster 4.6, Fountain Valley 4.8, Newport Beach 5.1, Brea 5.8, Dana Point 7.2,
Orange 7.3, Costa Mesa 7.4, Buena Park 7.7, San Clemente 8.7, Santa Ana 9.5 (Mission Viejo 5.0 and
Fullerton 10.6 are flagged for late dates). Yorba Linda has 3 batches: unknown. The statute text was
pasted by the owner from Justia; our fetches were refused (plan source 11). Checked with a headless
app run: no errors. Tests: 1 new in `tests/test_pipeline.py`; 103 passed.

## December 11, 2026: folder cleanup and the sensitivity notebook rerun

After the merge into `main`. The sensitivity notebook held a copy of `sensitivity.py` from November
21 and its results predated the December rules. It now imports the code and was rerun; its notes are
rewritten from that run. Results: rule 14 (the same-day report rule) now drops 248 rows, not 3,397,
because same-day ADU rows are recoded (row 14); V8 to V11 change no rank; V5b's rho is 0.35 (was
0.29). The EDA doc is marked historical in the README. Local only (git-ignored): `needs-review/`
holds the December 8 API pulls and two `apr_compare.py` by-products, with a note on each.

## December 11, 2026: do the scripts work on more cities? First round

The owner asked to try the 14 other cities on our two platforms (Tyler EnerGov, Accela), three at a
time, alphabetically. Each city first: portal link found on the city's own site, terms and
`robots.txt` read, public search confirmed. Rows stay on this machine (`publish_rows: false`,
`.gitignore`); 10 seconds between requests (the city sites ask for a 10-second crawl delay).

| City | Platform | Result |
|---|---|---|
| Aliso Viejo | EnerGov | **Works unchanged**, end to end. 167 requests, 718 plans and 8,902 permits (January 2023 to November 2026). Built out: 15 live housing permits (ADUs and new homes), 2 linked to an approval (9.7 months), 13 with none (likely ADUs approved by staff). APR check: 3 of 3 permit dates identical. Too few to rank. |
| Anaheim | Accela | **On hold:** anaheim.net refused our fetch (HTTP 403), so its terms and the portal link were not read. An archived copy was not used. |
| Brea | Accela | **Script runs, data unusable:** every record shows today (December 11, 2026) as its only date and has no history; likely a fresh move to the new portal with placeholder dates. Stopped at about 100 requests. |
| Costa Mesa | EnerGov | **On hold:** city site 403; the portal refused the connection. |
| Fullerton | EnerGov | **On hold:** city site 403. |
| Huntington Beach | Accela | **Script works unchanged** on a 20-record sample (57 requests): real dates and histories. But the Building tab has no new-home or ADU type; "Residential Combo" mixes them with smaller work, which only descriptions (never saved) could separate. Not pulled further. The portal reset the connection once. |

Code: `accela.py`'s build no longer crashes when a run saves no records (found on Brea). Type and
step lists for the new cities are `ASSUMPTION`s in `cities.json`, not reviewed by a planner.

The owner then checked three portals in a browser (December 11, 2026): Anaheim's Accela portal
(<https://aca-prod.accela.com/ANAHEIM/Default.aspx>) and Fullerton's EnerGov portal
(<https://easydev.cityoffullerton.com/energov_prod/selfservice>) load; Costa Mesa's
(<https://permits.costamesaca.gov/energov_prod/selfservice>) cannot be reached. Anaheim and Fullerton
stay on hold until a person reads each city's terms in a browser (`public_search` and `terms_notes` in
`cities.json`).

## December 11, 2026: more cities, second round (in progress)

Same method as the first round, next three cities alphabetically. All work is on the local branch
`city-trial` (not pushed).

| City | Platform | Terms (read December 11, 2026) | State when this was written |
|---|---|---|---|
| La Habra | EnerGov | "All rights reserved" plus a disclaimer; nothing on automated access or re-use. Pull, rows kept out of git. | **Pull finished** (152 requests, no refusals): 573 plans and 7,751 permits, January 2023 to November 2026. **Planning records are nearly absent before April 2024** (5 in all of 2023, 2 to 4 a month in early 2024, then 12 to 27 a month), so an approval wait can only count from about April 2024, as with Seal Beach (August 2024). Why is unknown (likely the move to this portal). Type lists not yet filled. |
| Laguna Hills | EnerGov | Privacy policy only; no terms page found. Pull, rows kept out of git. | **Pull finished** (129 requests, no refusals): 348 plans and 4,940 permits, January 2023 to November 2026. Type lists not yet filled. |
| Laguna Niguel | EnerGov | "Permission is granted to view and print materials from this site" … "Any other copying, distribution … is strictly prohibited." | **Owner decided to pull** (December 11): the clause continues "for the non-commercial purpose of viewing, reading, and retaining for reference". Rows kept out of git; publishing city-level figures is a separate call. **Pull finished** (237 requests, no refusals): 333 plans and 15,058 permits, January 2023 to November 2026; planning records throughout (1 to 13 a month). Type lists not yet filled. |
| Lake Forest | EnerGov | General website terms; nothing on automated access, scraping or re-use. Pull, rows kept out of git. | Added as the third city in place of Laguna Niguel. **Pull finished** (152 requests, no refusals): 322 plans and 7,657 permits, January 2023 to November 2026. Type lists not yet filled. |

To finish this round (each step as done for Aliso Viejo):

1. Finish the pulls. Each runs
   `python energov.py --city <la_habra|laguna_hills|lake_forest> --start 2023-01 --end 2026-11 --list-types`
   at 10 seconds a request. Finished months are cached, so if a pull stopped, the same command picks up
   where it left off. On Windows, set `PYTHONIOENCODING=utf-8` first: Lake Forest's type list has a "Ω"
   that crashed the printout (the records were already saved; a rerun from the cache sends no requests).
2. From the type and status lists the pull prints, fill each city's empty lists in `cities.json`
   (`housing_permit_types`, `housing_plan_type_prefixes`, `entitlement_plan_type_prefixes`,
   `entitlement_approved_statuses`, `permit_dead_statuses`, `permit_dead_unless_issued_statuses`) and
   mark them `ASSUMPTION` in `assumption_note`.
3. Run `portal_link.py`, `portal_master.py` and `apr_compare.py --source sample` for each city, and
   record the results here.

Later the same day (owner's checks):

- **Anaheim:** the city's copyright page (<https://www.anaheim.net/site/copyright>) is empty, so its
  terms are silent, as Lake Forest's. But its portal can't be pulled as it stands: the Planning
  search offers only two broad types ("Development Project", "Planning and Zoning"), and the
  Building search has no record-type list at all, only address fields. `accela.py` searches by type
  and month, so Building needs a code change. 4 requests.
- **Fullerton: on hold.** The city's website says "Any use of it or any of the materials stored on the
  City's website is prohibited without the written permission of the City." The portal is on the
  City's own address (easydev.cityoffullerton.com), so the different site does not obviously take
  it outside those terms. Pull only with the owner's decision or the City's written permission.

The open decisions are gathered in "Where the city trial stands" below.

## December 11, 2026: more cities, third round (the last four)

| City | Platform | Terms (read December 11, 2026) | State |
|---|---|---|---|
| Mission Viejo | EnerGov | "Any use of the materials stored on the City's website is prohibited without the written permission of the City of Mission Viejo"; re-use, distribution and mirroring also need prior written permission. Same wording as Fullerton's. Its website's robots.txt also blocks ClaudeBot from the whole site. | **On hold**, as Fullerton. Portal: <https://portal.missionviejo.gov/energovprod/selfservice>. |
| Santa Ana | Accela | Not read: city site 403. | **On hold** until a person reads its terms. The portal loads without login. |
| Tustin | EnerGov | Only "All content © 2006-2026 Tustin, CA and its representatives. All rights reserved." (as La Habra). Pull, rows kept out of git. | **Works unchanged** (one-month test: 19 plans, 192 permits, 6 requests). **Full pull finished** (198 requests in all, no refusals): 793 plans and 11,077 permits, January 2023 to November 2026; planning records throughout (5 to 35 a month). Type lists not yet filled. The city's page now links a new portal address (tylerhost.net), recorded in `cities.json`. |
| Westminster | EnerGov | Not read: city site 403. | **On hold** until a person reads its terms. |

## December 12, 2026: type lists for the five pulled cities

Chosen from each city's own type names, statuses and dates (no requests sent), all `ASSUMPTION`s,
not reviewed by a planner; the reasons for each choice are in `assumption_note` in `cities.json`.
Then `portal_link.py`, `portal_master.py` and `apr_compare.py --source sample` for each.

| City | Housing permits (types) | Approvals found | Approval → permit linked | APR permit dates matching the portal |
|---|---|---|---|---|
| La Habra | 300 (new SFD, new multi-family, ADU/JADU) | Yes, from about April 2024 | 23 linked and issued, median 7.7 months (most from one approval, so the middle half is 7.7 to 7.7) | 72 of 78 same day |
| Laguna Hills | 50 (new single family, ADU) | **None dated**: no planning record has a completed date | 0 | 19 of 19 same day (all ADUs) |
| Laguna Niguel | 98 (SFD, multi-family, ADU, JADU, the old "2nd Unit") | **None in the portal**: its planning records are business permits and 57 "Legacy Plan" records | Not run (no approval types) | 28 of 30 same day |
| Lake Forest | 359 (new residential building, ADU) | 89 approved | **0**: the new homes are on tract lots and the approvals likely on the parent parcel, as Yorba Linda's tract (not checked) | 52 of 52 same day; but only 57 of 330 APR permits have a portal permit on the parcel, which also points to tract lots |
| Tustin | 242 (new, new single family, new multi family) | Yes | 12 linked and issued, median 5.6 months | 10 of 12 same day |

What it shows:

- **The APR's permit dates hold** in all five, as in the first four cities: 181 of 191 matched permits
  have the same date.
- **The approval wait is the weak side.** Two cities show no dated approvals at all (Laguna Hills,
  Laguna Niguel), one links none because of tract parcels (Lake Forest), one starts in April 2024 (La
  Habra). None of the five has 10 linked permits for one housing type, so none is rankable from the
  portal yet.
- **ADUs hide under other types.** Matching the APR's exact permit dates found Tustin's ADUs filed as
  "Addition" (14) and "New" (10), and some of Laguna Niguel's as Addition or Remodel. Additions are
  left out (they also hold ordinary additions), so Tustin's portal check misses most attached ADUs.
  The same check, exact APR date on the same parcel, is a quick way to find a new city's ADU types.

Code: `apr_compare.py` no longer crashes when no approval matches (found on Laguna Hills). Tests: 86
passed (quick suite).

## December 13, 2026: new laptop, everything rerun and spot-checked

A fresh setup: Python 3.14.10 (from winget), a new `.venv`, `pip install -r requirements.txt`. No
code changes were needed.

- **Tests:** 103 passed (full suite, 2 min 20 s). The app loads all four tabs with no error
  (Streamlit's headless test runner).
- **Scripts run:** `pipeline.py`, `portal_master.py`, `portal_link.py`, `apr_compare.py` (`--source
  sample` and `--pipeline`), `pending_check.py`, `same_day_check.py`, `eda.py`, `lookup.py --list`.
  Pipeline figures as before (1,680 Pending: 730 waiting, 949 status unknown, 1 contradicted).
- **Committed outputs reproduce.** The Laguna Beach link file is identical apart from
  `days_waiting_so_far` (counts to today). `pending_check.csv` and `same_day_check.csv` lose their
  Yorba Linda and Seal Beach rows on this laptop only because those rows were never in git; the
  Laguna Beach rows are identical. All three reverted.
- **One stale row fixed:** `verification.csv`'s Laguna Beach ADU row was written at 14:33 on
  December 11, 21 minutes before the same-day ADU recode (checklist row 14). Rerun: 175 finished
  (was 178), APR median 8.1 months (was 8.0), 301 approvals (was 304); the match counts are
  unchanged (91 found, 64 same date). 8.1 is the figure the README and app already show.
- **Scraped rows against the live portal.** June 2024 and September 2026, plans and permits, pulled
  again from Laguna Beach's portal (14 requests, 8 seconds apart; nothing written to the repo). Every
  record is in both copies (206, 194, 185 and 259); type, work class, applied date and the parcel and
  address hashes match on every record. The only differences are records that moved on since the
  pull: status (1, 13, 3, 24 records), completed or issued dates filled in, and new expiry dates.
  Ten September 2026 permits have a different or new issue date. So the pull is accurate as of its
  date, and recent months go stale within weeks: the quarterly refresh (plan, next step 3) should
  re-request recent months, not only new ones.
- **Not on this laptop:** Yorba Linda, Seal Beach and the trial cities' rows, and `data/raw/` (see
  README, "Files on this machine only"). Not rebuilt today.

## December 13, 2026: Fullerton, Mission Viejo and Westminster pulled; draft type lists

**Owner decisions, December 13, 2026:** pull Fullerton and Mission Viejo despite their websites'
written-permission wording, and Westminster (owner found no terms in a browser). Rows stay out of
git. Santa Ana: the owner found no terms and its portal needs a login, so it is not pulled (our rule:
no restricted assets). None of the three portal hosts has a `robots.txt` (HTTP 404). `energov.py`
now sends `Origin` as scheme and host, so portals under `/energovprod/` work (unchanged for `/apps/`).

Pulls, January 2023 to November 2026, one request every 10 seconds, no refusals (one DNS hiccup each
for Westminster and Mission Viejo, retried by the fetcher). Type lists drafted by Claude from each
city's type names, statuses and APR dates matched on the same parcel; all `ASSUMPTION`, not reviewed
by a planner; reasons in `assumption_note`.

| City | Requests | Plans / permits | APR permit dates matching the portal | Approval → permit linked and issued |
|---|---|---|---|---|
| Westminster | 188 | 1,924 / 10,935 | 451 of 454 same day | 437, median 0.7 months: ADUs 406 (0.5), new single family/duplex 21 (8.3) |
| Fullerton | 339 | 1,028 / 24,850 | 168 of 175 same day | 61, median 11.9 months: detached ADU 21 (12.6), attached ADU 14 (8.2), Combo new residential 17 (10.6); 498 with no approval found |
| Mission Viejo | 151 | 51 / 5,966 | 21 of 92 (all untyped legacy permits) | None: no type lists possible |

What it shows:

- **Westminster is the first trial city with linked counts past 10 on houses as well as ADUs.** Its
  APR approval dates also match the portal (134 of 138 same day): the APR's ADU approvals are the
  portal's Zoning Clearance (a zoning check, like Laguna Beach's ZPC) or Administrative Review.
  ADU approvals land at the end of plan check (APR approval 2.2 months after the building
  application), so the ADU approval → permit wait is near zero. Without Zoning Clearance as an
  approval the ADU median is 0.7 months instead of 0.5 and houses 8.8 instead of 8.3: the result does
  not hinge on that choice. A planner should still confirm Zoning Clearance as an approval.
- **Fullerton's APR approval date is its building permit date** (1,052 of 1,126 approvals reported
  2023 on). The portal's planning cases ('Minor Site Plan Residential' mostly) sit a median 248 days
  before them. So for Fullerton the portal is the only source of an approval date. ADU permit types
  start in November 2023; earlier ADUs are filed under combo alteration and addition types, which are
  left out. Tract permits ('Residential – Building – NEW') link to no approval, as Lake Forest's.
- **Mission Viejo's public portal stops in September 2023.** Its 5,564 building permits are all
  untyped 'Legacy Permit' records, January to early September 2023; after that the anonymous search
  shows only transportation, parking and event permits, and the 51 plans are legacy records to August
  2023. Where its current records are is unknown: a question for the City.

## December 13, 2026: an eTRAKiT fetcher (`etrakit.py`), tried on San Clemente only

The three eTRAKiT cities (San Clemente, San Juan Capistrano, Dana Point) stay `inventory_only`: no
person has read their terms. So this was a small test, at most about 25 requests per city, to learn
the portal and test the new fetcher. Rows stay on this machine (`.gitignore`).

| City | Requests | robots.txt | Result |
|---|---|---|---|
| San Clemente | 25 (16 by hand, 9 by `etrakit.py`) | none (HTTP 404) | Public search works without login. Sample: 2 plans applied 2026-11, 2 permits applied 2026-01 |
| San Juan Capistrano | 2 (no answer) | unknown | The host name resolves but the connection timed out twice. Down, moved or closed to outside networks: unknown |
| Dana Point | 1 | HTTP 403 from www.danapoint.org | Treated as a block: nothing else sent, eTRAKiT address not looked up (`fetch_blocked`) |

What San Clemente's eTRAKiT offers (read December 13, 2026; details in `cities.json`):

- **The search takes one field at a time.** Permits: number, address, type or subtype. No date and no
  parcel field. Projects (planning cases): number, address, name, type, subtype, status and **applied
  date** ("at least" / "at most"). Parcels: parcel number or address, but a parcel's view listed no
  permits, so there is **no parcel mode**.
- **The permit results list has no dates.** Every date is on the record's own view, one request per
  record. Permit view: Applied, Approved, Issued, Finaled and Expiration dates. Project view: Applied,
  Approved, Closed and Expired dates.
- `etrakit.py` keeps the same columns as `energov.py`. Plans: `completed` is the project's Approved
  date. Permits: `completed` stays blank (the permit's Approved Date, its plan-check approval, has no
  column), and so does the project Closed date.
- **By month:** plans are searched by applied date "at least" the first month, and only the listed
  rows applied in the range are opened. Permits are searched by number per year (`B26-` = 2026;
  `ASSUMPTION` from the portal's own search help, "B13-1234"). A month range therefore costs whole
  years of the chosen permit types. A city needs type lists (`etrakit_plans_types`,
  `etrakit_permits_types`) before a real pull; they are not filled.
- Each opened record is cached at once; a finished month or year is not searched again.
- Results come 20 rows a page. Paging posts the grid's "next page" button but **has not been tried
  live**.

**Before any full pull,** a person must read San Clemente's terms of use (the portal footer only
disclaims warranties and says use of the site means acceptance), fill the type lists, and remove
`inventory_only`. A full year of permits costs one request per permit opened plus one per 20 listed,
about 6 minutes per 36 records at 10 seconds a request. For San Juan Capistrano, check the portal
link in a browser. For Dana Point, a person finds the eTRAKiT address and reads `robots.txt` and the
terms in a browser.

## December 14, 2026: the six trial cities pulled again on the new laptop

Their rows were never in git, so they were pulled again (January 2023 to November 2026, one request
every 10 seconds, two chains of three cities so Tyler's hosting saw at most two requests per 10
seconds; 1,037 requests in all, no refusals; one DNS hiccup each for La Habra and Laguna Niguel,
retried). Then `portal_link.py`, `portal_master.py` and `apr_compare.py --source sample`.

Every figure reproduces the December 11 and 12 results: Aliso Viejo (15 housing permits, 2 linked,
9.7 months; APR 3 of 3), La Habra (302 housing permits, 2 more than on December 12, filed in
November 2026; 23 linked, 7.7 months; APR 72 of 78), Laguna Hills (50; 0 linked; 19 of 19), Laguna
Niguel (98; no approvals; 28 of 30), Lake Forest (359; 0 linked; 52 of 52), Tustin (242; 12 linked,
5.6 months; 10 of 12). So the pulls are repeatable and the cities' older records had not changed in
the meantime.

## December 14, 2026: San Clemente cleared, type lists drafted, pull stopped by the fetcher's row check

- **Terms:** the city website's terms link leads to CivicPlus's own terms (the vendor that hosts the
  city site; non-commercial use allowed). No terms of the City's own, none on the eTRAKiT portal.
  Pulled under the owner's December 13 decision. Hold lifted.
- **Type lists drafted** from list-only surveys (92 requests, no record opened); `ASSUMPTION`, not
  reviewed: housing permits BLDG SFD / NEW and / ADU, every ADU subtype, BLDG MFD / NEW and / ADU;
  approvals Administrative Development Permit, Development Permit, Conditional Use Permit, Cultural
  Heritage, Architectural, Housing Project, Public Hearing Project, parcel maps.
- **Two portal limits:** any search returns at most 1,000 rows ("1,000 of 2,114" planning cases
  since 2023) and the planning list is not in date order, so a single applied-date search sees about
  half the cases; permits are searched by number prefix, which `etrakit.py` lengthens when cut short.
- **The pull stopped itself** after 10 planning records: "The record view that opened is not the row
  clicked." Likely the second results page (never tried live); not confirmed. A fix that clicked from
  the list page's state failed on its first click and was reverted. Permits not reached. Next: debug
  the paging carefully, then rerun. Details: `pull_status` in `cities.json`.

## December 14, 2026: the eTRAKiT row check explained and fixed (San Clemente)

Branch `etrakit-paging-fix` (from `city-trial`). 84 requests to San Clemente's portal, one every
10 seconds, 38 records opened; only structural facts were printed (no names, addresses or record
numbers kept).

- **Cause of the stop: not the page change.** Paging and clicks on pages 2 and 3 work. The 11th
  planning case opened (row 18 of page 1) has no site address. Opened from the previous record's
  view, it showed the *previous* record's address and map link (the page's ASP.NET state carried
  them over), and the check read the record number from that link. Opened from the list page, it
  shows none, and the old fallback check failed on the list's cut type name ("ADMINISTRATIVE
  DEVELOPMENT PER..."); that is why the tried fix stopped too.
- **Fix (`etrakit.py`):** rows are clicked, and pages turned, from the list page; the record is
  checked by its own number label (`lblActivityNo` on projects, `lblPermitNo` on permits); the
  address and parcel number are kept only when the map link names the same record, else blank.
  Offline tests reproduce the carry-over, paging and caps with a fake portal.
- **The 1,000-row planning cap:** sorting by APPLIED sorts only the 1,000 listed, so it does not
  help. When the date search is cut short, `etrakit.py` now searches project numbers by year
  (`contains 23-`; `ASSUMPTION`: numbers carry a two-digit year, as all seen did) and checks the
  count against the portal's total for the date search (2,114 since 2023). `23-` lists 458 cases.
- **Permit searches list at most 25 rows** ("25 of 2,419" for `B26-`, "25 of 2,905" for `B23-`),
  so a year of permits is listed about ten numbers a search: roughly 340 list requests a year.
- **Live proof:** 22 planning cases opened over 5 pages of the `23-` search, and permit rows 21 to
  23 of two prefix searches, each the record clicked. The full pull has not been rerun.

## December 14, 2026: San Clemente full pull, a second eTRAKiT bug fixed, pull restarted

- **First full planning run** (116 requests, 74 records opened) printed "COVERAGE INCOMPLETE":
  600 of the portal's 2,115 planning cases since 2023 listed. Cause: each number search was posted
  from the previous search's last results page, and the portal kept that page number. `25-` (546
  cases) opened on page 28 and showed its last 6 rows; `22-`, `21-`, `26-` the same way. Every
  record opened passed the number check, so none was wrong; cases were skipped, not mislabeled.
- **Fix (`etrakit.py`, commit 3069cc9, pushed):** each search starts from a fresh load of the form,
  and a search whose first page does not hold its first rows stops the run. The test portal now
  keeps the page index the way the real one does; the old code fails the new test.
- **Restarted** the same evening; every number search now starts on page 1. 609 planning records
  cached by the time of writing; one dropped connection, recovered after the fetcher's 3-minute
  wait. Permits (year by year) come after planning. Results to follow.

## December 14, 2026: terms checked by the owner (CityTech cities, Cypress, Garden Grove)

Recorded in `cities.json` (`terms_notes`):

- **Fountain Valley, Stanton, Los Alamitos, Rancho Santa Margarita (CityTech):** "all rights
  reserved", no terms of use found. Not pulled: no CityTech fetcher, and the team noted on November
  20 that these portals look login or submittal only (not checked by us).
- **Fountain Valley:** the search link given (publicrecordsdata.us) is a third-party property-records
  site, not the city's. Not used: not the city's records, its terms are unread, and such sites can
  carry owners' names.
- **Cypress:** no online permit records; only a Public Records Act form, mailed or delivered to the
  City Clerk. Nothing to pull.
- **Garden Grove:** the privacy page asks for an inquiry before using content the City holds
  copyright in. Owner's view: we publish only city-level medians and counts, facts drawn from the
  records (Feist v. Rural, 1991; `docs/background.md`); rows stay private.

## December 14, 2026: Garden Grove, a fetcher for its permit search (`ggpermits.py`)

- **The search** (<https://ggcity.org/buildingpermit/permits/search>, no login; `robots.txt` names
  no Claude group and disallows nothing under `/buildingpermit/`) takes an address or a whole permit
  number, nothing else. So `ggpermits.py` looks up each APR address with a building permit since
  2023 (1,483 addresses) and opens its housing permits by number: about 2 requests an address,
  roughly 8 hours at 10 seconds. No planning cases in this system: a permit wait and an APR check
  only, no approval wait.
- **Probe** (7 requests by hand): permit 2024-01371's "issued on" (March 25, 2024) is the APR's
  permit date for its address; "created on" is kept as the application date (`ASSUMPTION`).
- **Privacy:** only the labelled type, status and dates are read; the address is hashed; the
  contractor, descriptions and the inspections table (inspectors' names and phones) are never read.
- **Type list drafted** from 25 addresses, nothing opened (26 requests): "ADU: …", New Single Family
  Residence, New Multi Family Residence, New SB9 Residential Unit, 2-Unit (`ASSUMPTION` that it is
  housing). **Gap:** 38 of 99 listed permits have a blank work type, and 10 ADU addresses listed only
  6 ADU-typed permits; 3 of 15 house addresses found nothing. The APR check will size it.
- **Full run started** December 14. 8 tests (`tests/test_ggpermits.py`); quick suite 115 passed.

## Where the city trial stands (December 14, 2026): pick up here

Branch `city-trial`, pushed to GitHub (no pull request yet). Rows are on this machine only
(`.gitignore`); `cities.json` and these notes are committed.

| Result | Cities |
|---|---|
| Works end to end (types filled, link, master and APR check run) | Aliso Viejo; since December 12 La Habra, Laguna Hills, Laguna Niguel, Lake Forest, Tustin (only La Habra and Tustin link any approval) |
| Pulled December 13 (owner decision), type lists drafted | Fullerton, Westminster |
| Pulled December 13; public portal holds only legacy records to September 2023 | Mission Viejo |
| APR check only: "Residential Combo" (decided December 14) | Huntington Beach (9 of 10 APR permits matched on 10 parcels) |
| Pull running (December 14) | San Clemente (eTRAKiT), Garden Grove (`ggpermits.py`, by APR address) |
| Script works, data does not | Brea (placeholder dates; recheck later) |
| Script cannot search the Building tab | Anaheim (Building search has no record-type list; address search returns nothing) |
| Not pulled: robots.txt disallows Claude | Newport Beach |
| Not pulled: login, no portal, or no fetcher | Santa Ana (login), Cypress (records only by mailed request), the 4 CityTech cities (no fetcher; likely login only) |
| Not reached | Costa Mesa (portal refused the connection), San Juan Capistrano (host did not answer), Dana Point (portal address unknown) |

**Next, in order:**

1. **Finish the San Clemente and Garden Grove pulls**, then `portal_link.py`, `portal_master.py` and
   `apr_compare.py` for each; record the results here. For Garden Grove, size the blank-work-type gap
   from the APR check before deciding whether to open blank-type permits.
2. **A planner reviews the type lists** of the ten trial cities with lists (`assumption_note` in
   `cities.json`): the six from December 12, Westminster and Fullerton (December 13), San Clemente
   and Garden Grove (December 14).
3. **Open a pull request** for `city-trial` when the owner asks.

**Decisions and checks waiting on a person:**

- **Mission Viejo:** ask the City where its building permits and planning cases since September 2023
  are published (a draft message; a person sends it).
- **Fullerton and Mission Viejo:** pulled on the owner's decision (December 13); whether to publish
  even city-level figures is still a person's call, given the written-permission wording.
- **Anaheim:** change `accela.py` to search the Building tab by date or by APR parcel, or leave it out.
- **Huntington Beach: "Residential Combo" holds the ADUs and new houses** (corrected December 14,
  2026). A first check (Combos applied January to June 2025) found no APR match, but only because
  those homes are mostly issued in 2026, after the APR's last report. On 10 APR housing parcels, 9
  of 10 APR permits (5 ADU, 4 SFD) have a Combo issued the same day. The type also holds remodels,
  which only descriptions could separate. **Decided December 14, 2026 (owner): Combo is used only for the APR
  permit check** (`apr_check_permit_types` in `cities.json`, read by `apr_compare.py`), never as a
  housing type in the portal ranking. On the 10 parcels looked up so far: 9 of 10 APR permit dates
  match a Combo issue date on the same day. All APR parcels since 2023 (about 400) would take about
  2,000 requests, roughly 5.5 hours at 10 seconds. Details:
  `combo_check_2026_12_13` in `cities.json`.
- **Brea:** recheck its dates in a few months.
- ~~**Laguna Niguel:** whether its city-level figures may be published.~~ Decided December 14, 2026
  (owner): city-level figures are published for every pulled city; rows stay private.

## Adding another city

Every city follows the same five steps. Only step 3 depends on the portal system.

1. **Find the portal from the city's own website** and record the page that links to it
   (`portal_linked_from`), the date, and what `robots.txt` and the terms say (`terms_notes`).
2. **Add an entry to `data/portal/cities.json`** with `platform`, `base_url` and `delay_seconds: 10`
   (8 for the first cities; many city sites now ask for a 10-second crawl delay).
3. **Pull a small sample** with the fetcher for that platform and `--list-types`:
   - `energov` (Tyler): `energov.py`, one month. Tenant settings are discovered automatically.
   - `accela`: `accela.py`, with the record types from the portal's search form listed in
     `plans_record_types` and `permits_record_types`, and a low `--max-records`.
   - `etrakit` (CentralSquare): `etrakit.py`, with `etrakit_permit_prefixes` and, before a real
     pull, `etrakit_plans_types` and `etrakit_permits_types`. `--test-sample` allows a test of at
     most 10 records on an `inventory_only` city that sets `test_sample_allowed`.
   - `ggcity` (Garden Grove's own search): `ggpermits.py`, by APR address, `--list-types` first.
   - Anything else needs a new fetcher that writes the same CSV columns (`FIELDS` in `energov.py`).
4. **Fill the type, status and step lists** from what prints, mark them `ASSUMPTION`, and write down
   why. Check that the planning records are kept current before counting on an approval wait.
5. **Compare with the APR** for that city by parcel hash before trusting either source.

Tested on four cities end to end (Laguna Beach, Seal Beach, Aliso Viejo on EnerGov; Yorba Linda on
Accela) and on samples from two more Accela cities (Brea, Huntington Beach). The link and master
scripts have been run on Laguna Beach and Aliso Viejo.

## Next steps

The current list, in recommended order, is "Pick up here" at the top of `docs/plan.md`. Plan steps 1
to 16 are done as of December 11, 2026 (step 14 partly). Still open from the Laguna Beach work: pull
its records from before 2023 to see how many of the 168 permits with no approval found it explains.

## From the plan: finished steps and answers (moved December 12, 2026)

These sections were in `docs/plan.md` until December 12, 2026 and were moved here unchanged (headings one
level down), so the plan holds only what is next. Links to "Pick up here" and "Goal" now point to
the plan.

### The numbered steps 1 to 16

Steps 1 to 16 of Phases 1 to 3, all done by December 11, 2026 except step 14 (partly done), with
what each found.

| # | Step | Who | Done when |
|---|---|---|---|
| 1 | Confirm the Laguna Beach portal link on the city's own website and read its terms of use. | A person | **Answered yes, November 15, 2026; terms page read November 20, 2026.** See [Step 1](#step-1-may-we-pull-and-publish-laguna-beach). The city's legal notices are silent on automated access and re-use. Portal link confirmed in a browser November 20, 2026. **Done November 20, 2026:** the three conditions have no city source and are kept as the team's own rules for every city. |
| 2 | Decide the open definitions: what "applied" means in a portal, and whether ADUs are ranked. | The team | **Answered November 15, 2026.** See [Step 2](#step-2-what-applied-means). "Applied" is treated as submittal, as an `ASSUMPTION`. **ADUs: decided November 20, 2026: they count**, whatever tenure the APR gives, with a "without ADUs" figure shown beside each number. |
| 3 | List which of the 34 jurisdictions have a public permit portal, and on which system. | A person | `cities.json` or a new table has every jurisdiction marked EnerGov, other, none or unknown, each with a source and date. **Done November 20, 2026 through step 11:** all 34 in `cities.json`. |
| 4 | Count applications that have no approval yet, so the approval wait shows who is still waiting. | Code (`stitch.py`, `timelines.py`) | **Done November 17, 2026.** `pending_applications()` adds owner, non-ADU Table A applications whose APN has no Table A2 row and whose latest status is "Pending" (`ASSUMPTION`; blank status is not counted). 514 added; 414 still-waiting batches on the approval wait. Medians unchanged. Tests in `tests/test_flags_pending.py`. **Revised November 20, 2026:** "Pending" may only mean no one updated the record, so each Pending application is *waiting*, *status unknown* (filed longer ago than 9 in 10 finished OC approvals took: 19.0 months for full homes, 9.5 for ADUs, `ASSUMPTION`) or *portal contradicted* (the city's portal shows a later approval or housing permit on the parcel; Laguna Beach only). Only *waiting* counts as still waiting. With ADUs: 1,680 Pending, 744 waiting, 932 status unknown, 4 contradicted. Tests in `tests/test_adus_pending_status.py`. |
| 5 | Add flags for near-zero medians, a high same-day share, and out-of-year and future dates. | Code (`timelines.py`) | **Done November 17, 2026.** San Juan Capistrano's 0.4 months is flagged. Thresholds, all `ASSUMPTION`: same-day share 50% or more, median under 1 month, 5% or more of a stage's projects with a date after its report year or after the data pull. Future-dated durations are dropped. Placentia's permit wait is newly flagged. |
| 6 | Join Laguna Beach portal records to the APR sample by parcel hash. | Code (new) | **Done November 17, 2026** (`apr_compare.py --source sample`). Permits: 207 in both, 149 same date, 39 where the APR date is the portal's application date. Approvals: 129 in both, 40 same date, 66 within 30 days. See `docs/progress.md`. |
| 7 | Make `portal_link.py` use the merged sites from `portal_master.py`, and limit how far back an entitlement can link. | Code | **Done November 17, 2026.** Both files: 452 permits, 118 issued (8.3 months), 102 waiting, 232 with no entitlement, identical permit by permit. Look-back 3 years before the permit application (`ASSUMPTION`; cuts nothing today). |
| 8 | Add a second Tyler EnerGov city from the list in step 3. | Code, after steps 1 and 3 | **Done November 20, 2026 with Seal Beach.** `energov.py` worked with no code change; only the `cities.json` entry and its type lists (`ASSUMPTION`) were new. 170 requests, no refusals. Terms: archived copy read, team decided to pull with rows kept out of git (see `terms_notes`). Both metrics computed, but **neither is rankable for Seal Beach**: the portal's planning records start August 2024, so only 8 housing permits link to an approval (9.2 months, under the 10 needed), and the APR has 4 permit batches. The APR's permit dates check out (10 of 11 identical). See `docs/progress.md`. |
| 9 | Have a planner review the metric definitions and the Laguna Beach type lists. | A person | **Done December 11, 2026**: every adopted row coded or checked, every held row decided, rows 20 and 29 answered; unknowns (row 30, where JADU permits go) recorded. The `ASSUMPTION` notes in `cities.json` are confirmed or corrected. **Checklist drafted November 20, 2026:** [Planner review checklist](https://claude.ai/artifact/CtELtj8W7r7uzwwZ6QtgvY), 38 rows (the two waits, which projects count, data-quality rules, linking, and the Laguna Beach, Seal Beach and Yorba Linda type lists, step 16 included), each with a Confirm / Correct / Unsure choice. **Sensitivity check added November 21, 2026** (`sensitivity.py`): rows 14 and 16 can move cities; rows 6, 8, 11 and 12 mostly change which cities are ranked. |
| 10 | Search Yorba Linda's portal by street address for the APR permits the parcel lookup could not match. Added November 15, 2026. | Code (`accela.py`) | **Answered November 17, 2026, on a sample: no.** The tract's single-family permits are not in the public portal, so the portal cannot check them. 2 more ADUs matched (65 of 71 identical). See [Step 10](#step-10-yorba-linda-address-search). |

| 11 | **Portal inventory.** For each of the 34 jurisdictions: public permit portal or not, platform (EnerGov, Accela, other, none, unknown), link from the city's own website, terms of use, with a source and date. Replaces step 3. Added November 17, 2026. | A person | **Done November 20, 2026.** Every jurisdiction has an entry in `cities.json`: Tyler EnerGov 13 (incl. Laguna Beach; 2 of them likely, not confirmed), Accela 5 (incl. Yorba Linda; Brea likely), eTRAKiT 3, CityTech 4, OpenGov 3 (Cypress not verified on the city site), other 5 (Garden Grove, Placentia, Newport Beach, Orange, Irvine) plus the County, unknown 1 (Villa Park). Leads from a web search, checked by a team member on the cities' websites the same day. New entries are `inventory_only`: the fetchers refuse them until someone confirms an anonymous public search and reads the terms. Public search confirmed by the team for 6 (Tustin, Brea, San Juan Capistrano, San Clemente, Garden Grove, Irvine); likely login-only for the 4 CityTech cities. |
| 12 | **One lookup interface for every platform:** a city and a list of APR parcels in; housing permits with applied and issued dates out, in the same columns. `accela.py` has it (`--parcels-from`); add it to `energov.py`. Added November 17, 2026. | Code | **Built November 17, 2026.** `energov.py --parcels-from` and `lookup.py` (one command for both platforms). Tested on 2 known Laguna Beach parcels: all 4 cached permits found on each, plus older ones; 3 more parcels looked up (8 requests), records back to 2010. Parcel numbers must keep their dashes. Not yet run on all 424 parcels since 2018 (about 850 requests, 2 hours). |
| 13 | **Verify every portal city's ranked numbers** with `apr_compare.py --pipeline`, and record per city: permits found, same-day agreement, the median on confirmed permits, and APR "still waiting" projects that have a permit. Added November 17, 2026. | Code | **Done November 17, 2026** for Laguna Beach and Yorba Linda: `data/portal/verification.csv` (aggregates only), written by `apr_compare.py --pipeline`. Not yet shown in the app. |
| 14 | **Record what each portal holds** in `cities.json`: record families kept current, earliest year held, whether it has approval dates. Added November 17, 2026. | Code + a person | Filled for every portal city, from the step 13 checks. |
| 15 | **Same-day report flag:** within one city's report year, rows giving approval and permit (or all three stages) on the same day. Drop the flagged rows, not the whole city. Threshold an `ASSUMPTION`. Added November 17, 2026. | Code (`stitch.py`) | **Done November 17, 2026.** `stitch.drop_same_day_rows()`, before stitching. Rule (`ASSUMPTION`): at least 5 rows with two stage dates on the same day, and at least 25% of such rows, in one city's report year. Flags 9 reports, drops 192 rows. Yorba Linda 7.9 months (19 batches) against Laguna Beach 12.5; still the fast city. Demo now about $34k per home, 3.5×. Tests in `tests/test_flags_pending.py`. |
| 16 | **Laguna Beach ZPC records.** Decide whether "Residential Planning Entitlements" (record numbers ZPC-, work class "Zoning Plan Check") are approvals for the approval wait. Added November 20, 2026. | A planner | **Done December 11, 2026** (checklist rows 23 and 27): the approval when no discretionary case follows within 365 days (`ASSUMPTION`), else the start of that case's wait. `cities.json` `zpc_rule`; see [Held rows](#held-rows-questions-answers-and-decisions-december-8-to-11-2026). |

Steps 9 and 16 done December 11. Step 14 is partly filled (`earliest_records` for Seal Beach);
finish it for Laguna Beach and Yorba Linda from the step 13 checks. For each new portal city: read its
terms, confirm a public search, then steps 12 to 14.

### History (November 10 to December 11, 2026)

- December 11: answers for rows 12, 20, 29 and 33 received (not from the cities) and checked
  against our data; row 12 set aside (San Juan Capistrano's approval dates are not entitlements).
  The owner adopted the recommendations for every other held row: Laguna zoning plan checks counted
  (365-day window), ministerial/discretionary and ADU application → permit shown as extra figures,
  same-day ADU rows recoded as "no approval step" (version B), rows 5, 16, 18/21 and 32 closed. No
  ranking changed. Steps 9 and 16 done; merged into `main` (pull requests #2 and #3). Folder cleaned:
  the sensitivity notebook imports `sensitivity.py` and was rerun.
- December 8: venv rebuilt after the project folder moved. Row 9 measured city by city and coded
  (tract permits joined by parent parcel; changes nothing today); row 13 coded (12 decades-old
  waits and 507 waits with a date after their report year dropped; rankings hold). Labels for rows
  1 and 2. Rest of the adopted table: rows 7, 17 and 38 coded, the others checked; no figure
  changed. `PROJECT_TYPE` added to the Table A sample through the data.ca.gov API; the
  dataset was updated on data.ca.gov on December 4, 2026 (see `docs/fields.md`). The held rows laid out
  with recommendations; the owner is emailing for rows 12, 20, 29 and 33. Westminster and Santa Ana ADU share,
  abandoned-but-open records, and the tract cities' missing approval dates recorded in
  `docs/discoveries.md`.
- December 2: checklist answers checked against HCD's 2026 Instructions and FAQ and our data; 23 rows
  adopted, 13 held with reasons, 2 open for a City. Rows 26, 34, 38 coded (Expired permits that were
  issued count); no figure changed. scipy installed; a stray copy of `sensitivity.py` removed.
- December 1: stale-Pending (row 16) and same-day (row 14) rules checked against the portals
  (`pending_check.py`, `same_day_check.py`); too few rows to change either rule. Checklist returned.
- November 21: sensitivity check of the checklist's rules. Rules 11 and 12 change who is ranked, not
  the order; rentals barely move it; the same-day rule drops mostly ADUs and sets Anaheim's figure;
  counting open applications reorders the approval wait. Checklist updated; no rule changed.
- November 20: ADUs counted; Pending split; Laguna Beach record numbers (R26-, ZPC) checked and step 16
  added; portal inventory (step 11, closes step 3); Seal Beach pulled (step 8); step 1 closed;
  planner checklist sent.
- November 17: steps 4 to 7, 10, 12, 13 and 15. Yorba Linda's 5.2-month permit wait became 7.9 after
  the same-day report flag; the team kept it as the demo's fast city.
- November 15: steps 1 and 2 answered; Yorba Linda pulled from Accela.
- November 10: Laguna Beach pulled from EnerGov; the goal fixed on two rankings.

### Checklist answers (December 2, 2026)

The checklist came back on December 1, 2026 as "Planner review checklist: Orange County permit wait
rankings" (PDF, Mike Brown) [8]. Its Decisions are **CrossBeam's pre-filled answers**; the PDF does
not say a city or planning professional confirmed each row. Totals: 18 Confirm, 18 Correct, 2 Unsure.
The team checked the answers on December 2 against HCD's current Instructions and FAQ [9][10], our APR
sample and our portal files (`docs/discoveries.md`, December 2). Gov. Code citations and the Coastal
Commission's coastal program list could not be read (HTTP 403), so they are **unverified**.

**Adopted as written (team decision, December 2, 2026).** No code has changed yet. Each row is a
change to make, then rerun `pipeline.py`, `apr_compare.py --pipeline` and `sensitivity.py`.

| Row | Rule now | Change to make | Where |
|---|---|---|---|
| 2 | Permit wait = approval to permit issued | Keep. Label it: includes the applicant's time drawing construction plans; the APR has no building-permit application date. | App, `README.md` |
| 3 | Earliest date per stage | Keep. For multi-building projects the earliest permit is the right end. **Confirmed December 8**: `stitch()` keeps the earliest date. | `stitch.py` |
| 4 | Portal permit wait starts at the last approval | Keep. Keep an appeal record if a portal shows one, since it can move the end. **Checked December 8**: no portal holds an appeal record (Laguna's 16 "appeal" hits are coastal permits in an appealable zone), so nothing to keep yet. | `portal_link.py` |
| 7 | ADU and house on one parcel are two projects | Keep. Flag ADUs filed with a new house: the city may hold the ADU decision until it decides the house (Gov. Code § 66317, unverified), so their wait is really the house's. **Done December 8**: `adu_with_house` flags 50 ADUs that share an application or approval date with a house on the parcel; their permit wait is 11.7 months (7 finished) against 3.9 for other ADUs. Flag only. | `stitch.py` |
| 8 | 1 to 200 units | Keep for the prototype. Later option: report 25-or-fewer and 26-or-more apart instead of capping. **Confirmed December 8** (`build(1, 200)`). | `pipeline.py` |
| 9 | Same-day starts in one city count once | Keep, and apply the same batching to permits issued the same day on lots of a tract. **Done December 8**: a tract is a shared parent parcel (`ASSUMPTION`); no figure changed. | `timelines.py` |
| 10 | Sample-size bands | Keep. The bootstrap intervals we already compute should be shown next to each band. **Already shown**: the app's step tables have a "Likely range (90%)" column beside the band. | App |
| 13 | Flag at 5% out-of-year or future dates | Keep, and drop the impossible rows themselves either way. **Done December 8**: old dates (more than 10 years before the report, `ASSUMPTION`) and dates after the report year are dropped; the flag stays. | `timelines.py` |
| 15 | Only "Pending" counts as still waiting | Keep. "Disapproved" ends the wait as a decision. **Confirmed December 8**: no other status counts as waiting. | `stitch.py` |
| 17 | Portal approval contradicts Pending | Keep. Before closing, check the portal record is the same project, not an unrelated remodel. **Done December 8**: only a housing record of the same kind (ADU or not) contradicts; a Design Review alone does not. 3 of the 4 contradicted ADU applications were closed by a Design Review only; they are now status unknown (stale). No figure changed. | `pending_check.py` |
| 19 | Approval links to a permit within 3 years | Keep. Basis: Laguna Design Review lapses two years after it takes effect, extensions allowed (LBMC 25.05.040, per [8], unverified); tentative maps 24 months (Gov. Code § 66452.6, unverified). **Confirmed December 8** (`MAX_LOOKBACK_DAYS = 1096`). | `portal_link.py` |
| 22 | Laguna housing permit types | Keep. Read the 6 "Multifamily Permit" / "(OLD)" records; check where JADUs are filed. **Checked December 8**: 5 such records, not 6 (Void 2, Reference Only 1, Closed 1, On-Line Submittal 1), none issued since 2018, none on an APR parcel: kept out. JADUs are filed in the ADU planning case type ("ADUs and JADUs", 100 records); no permit type names JADUs, so where JADU building permits go is unknown. | `cities.json` |
| 24 | Laguna coastal exemptions and waivers are not approvals | Keep. **Confirmed December 8** (`entitlement_exclude_work_classes`). | `cities.json` |
| 25 | Laguna approval statuses | Keep. "Denied" is a decision, not an approval. **Confirmed December 8**: Denied is not in the approved list. | `cities.json` |
| 26 | Laguna dead permits | Add **Expired**: count it when it has an issue date, dead when not. **Done December 2.** Only 4 Expired permits are housing types, all issued and already counted, so nothing moved. | `cities.json`, `portal_link.py` |
| 28 | Seal Beach housing permit types | Keep. Check where JADUs are filed. **Checked December 8**: no type or work class names JADUs; all 31 ADU permits are work class "ADU". Where JADUs go is unknown. | `cities.json` |
| 30 | Seal Beach trade and mobile home park permits left out | Keep trade permits out. Count a park record if it installs a new home (2 records). **Checked December 8**: 2 park records (Issued 1, Fees Due 1). Whether either installs a new home is **unknown**: descriptions are never saved. Left out until someone reads them on the portal. | `cities.json` |
| 31 | Seal Beach approval types | Keep. Its two additions depend on rows 32 (held) and 33 (sample first). No code until rows 32 and 33. | `cities.json` |
| 34 | Seal Beach dead permits | Expired with an issue date counts, as row 26. **Done December 2** (no Expired housing permits). | `cities.json` |
| 35 | Yorba Linda housing permit type | Split ADUs out of "Residential New Building" before the ADU ranking. Method open: the checklist suggests a model reading descriptions, but we never save descriptions (personal information), so this needs a team decision. **Decided December 11:** not split; the check is labelled "ADUs and houses together" (`portal_check_label`); the ranking uses the APR. | `cities.json`, `apr_compare.py` |
| 36 | Yorba Linda planning types | Keep. Use them only to confirm an approval exists, never for its date. **Confirmed December 8**: `apr_compare.py` reports no approval dates for Yorba Linda ("the portal has no dated approvals"). | `apr_compare.py` |
| 37 | Yorba Linda issued and finaled steps | Keep. Compare with the record's own issued date on a sample. **Checked December 8**: 187 of 187 housing permits give the same issued date in the record and its issued step. | `accela.py` |
| 38 | Yorba Linda dead permits | Expired with an issue date counts; add Withdrawn or Cancelled if the portal uses them. **Expired done December 2** (2 of 53 Expired housing permits were issued; no match changed). **Rest done December 8**: Withdrawn is used (6, none issued) and is now dead; Cancelled is not used; "Exp Plancheck" and "Exp Permit" treated as Expired (`ASSUMPTION`). No match changed. | `cities.json` |

**Held: the team agrees with the direction but not the detail.** Reasons in `docs/discoveries.md`,
December 2.

| Row | Checklist answer | What holds it |
|---|---|---|
| 1, 5 | Start the wait at the completeness date, in the APR and the portals | Confirmed by HCD [9][10]. Rename the approval wait "complete application to approval". Joining on the Local Jurisdiction Tracking ID is not adopted: the ID changes between stages and is kept out of git (row 21). **Closed December 11:** row 1 done (labels); row 5 not possible, no portal file has a completeness date, so the portal approval wait starts at submittal (`ASSUMPTION`). |
| 6 | Include rentals; split ADU / other and ministerial / discretionary (Table A field 14) | Field 14 is real [9], but `extract.py` drops `PROJECT_TYPE`. Re-extract and check how often it is filled in 2018 to 2025 before relying on it. **Decided December 11:** an extra ministerial/discretionary figure for the 2023 to 2025 reports only, not the ranking; rentals stay out. |
| 11 | Same-day flag on discretionary rows only | Needs field 14, as row 6. **Decided December 11:** covered by row 14. |
| 12 | Keep the near-zero warning but rank the city | Ask San Juan Capistrano first. The Gov. Code § 65913.3(j) basis is unverified. **December 11:** the source reversed this answer; the approval dates are mostly not entitlements. **Decided and coded December 11:** the dates are not used; SJC's approval stages show unknown with the reason. |
| 14 | Recode same-day rows as "no approval step"; ADU wait from application to permit | Adopt the recode, but for every city, not only the 22 flagged reports, and take those rows out of the approval wait too. Show § 66317's 60 days as a reference, not a pass/fail line. **Done December 11** (version B; [Held rows](#held-rows-questions-answers-and-decisions-december-8-to-11-2026)). |
| 16 | Drop the age cutoff; censor Pending at the report date | This is the Kaplan-Meier variant already tested (correlation 0.29; San Clemente 1.5 to 30.2 months). Adopt only with censored counts and intervals shown. Censor at Dec 31 of the report year, not April 1. **Closed December 11:** not the ranking; revisit once abandoned records have a stale rule. |
| 18, 21 | Join on Prior APN, then the tracking ID, then parcel and date | Prior APN: adopt. Tracking ID: local, uncommitted data only, logging which method paired each row. **Closed December 11:** prior APN already joined (`stitch._link`, `attach_applications`); tracking ID not adopted. |
| 23, 27 | Count Laguna ZPCs: the approval when no discretionary case follows, else the start | Direction reproduces in our data (68 to 76% followed, not 73%). Choose and record the window before coding. Ord. 1732 is unverified. **Done December 11:** 365 days (`ASSUMPTION`), coded; [Held rows](#held-rows-questions-answers-and-decisions-december-8-to-11-2026). |
| 32 | End Seal Beach's coastal-zone wait at the Coastal Commission's permit | Table A2 field 5 asks for approvals "issued by the jurisdiction" [9]. Rank on the City's part; show the Commission's part beside it. We have no Commission data (the 87 items are CrossBeam's). **Closed December 11:** rank on the City's part; the Commission's part is unknown. |
| 33 | "Other - Planning Applications" like Laguna's ZPC | Sample first, as the checklist says. **Answered December 11:** a zoning sign-off for minor work, not like Laguna's ZPC; our pull agrees. Stays out. |

**Open for a City:** row 20 (what each portal's "completed" date records) and row 29 (Seal Beach's
"Development Permit, Residential", 36 records in our pull). Rows 12 and 33 are also being asked; the
owner is emailing for all four (December 8). Questions and the state of every held row: [Held rows](#held-rows-questions-answers-and-decisions-december-8-to-11-2026).
**Answered December 11** (not by the cities): rows 20, 29 and 33 need no change; row 12 decided
(option a). (Row 29's count is 35: the 36th record is "Development Permit,
Commercial".)

Step 9 closes when the adopted rows are coded and rerun, the held rows are decided, and rows 20 and 29
have an answer or are marked unknown in `cities.json`.

#### Held rows: questions, answers and decisions (December 8 to 11, 2026)

**Asked of a City or another source (the owner is emailing, December 8, 2026).** Until an answer
comes back, each stays as it is and is marked unknown. Record each answer with who gave it and
the date, in `cities.json` and here. Questions as drafted:

| Row | To | Question |
|---|---|---|
| 12 | San Juan Capistrano | Your APR reports approval and building permit dates very close together (our permit-wait median is 0.5 months). Does the approval date in your APR record the final land-use approval, or another step? Do most of your housing projects have no separate land-use approval? |
| 20 | Laguna Beach and Seal Beach | In your online permit portal, what does a planning case's "Completed" date record: the decision, the end of the appeal period, or when the record was closed? |
| 29 | Seal Beach | Is a "Development Permit, Residential" a land-use approval (entitlement) or a review at the building-permit stage? |
| 33 | Seal Beach | What is filed as "Other - Planning Applications"? Is it a zoning check that comes before a discretionary case, as Laguna Beach's Zoning Plan Check does? |

Row 33 could also be answered in part from our own Seal Beach pull (types and timing only); the
owner chose to ask first.

**Answers received December 11, 2026.** Not from the cities: the reply reads as from the
December 1 checklist source (CrossBeam); the owner to confirm. Details and what our own data
confirmed: `docs/discoveries.md`, December 11. The cities could still confirm three points: which
date San Juan Capistrano reported as the approval date in 2018–19, when Seal Beach stamps the
completion date, and whether its "Other - Planning Applications" is its zoning conformance review.

| Row | Answer | What it means for us |
|---|---|---|
| 12 | San Juan Capistrano's approval dates are mostly not entitlements: per-permit dates a few days before issue (2018–19), placeholders (2020–21: 1/1/2020 on every ADU, 7/1/1961 on every mobile home), blank since 2022. Only 4 rows are real hearing decisions (median 4.8 months, not checkable here). Reverses the December 1 answer. | Every checkable part confirmed in our sample. **Decided December 11: option (a), coded** (below). |
| 20 | Laguna Beach: "completed" is the decision date; a blank can still be decided. Seal Beach: it is when staff closed the record, median 21 days after the hearing. | Laguna: our use is right; no change. Seal Beach: portal approval dates run late; noted in `cities.json`. Seal Beach is not rankable, so no figure changes. |
| 29 | Seal Beach "Development Permit, Residential" is a Public Works grading permit, not an entitlement or a home. | Already out of our lists. **Answered; no change.** |
| 33 | Seal Beach "Other - Planning Applications" is a zoning sign-off for minor work, unlike Laguna's ZPC. | Our pull agrees (none of 746 followed by a housing permit). Already out. **Answered; no change.** |

**Row 12: decided December 11, option (a), and coded** (`pipeline.APR_APPROVALS_NOT_ENTITLEMENTS`).
San Juan Capistrano's APR approval dates are not used; its approval wait, permit wait and
approval → move-in show "unknown" with the flag "approval dates not entitlements" (the app now
shows a flag's reason even below 10 batches). Before: permit wait 0.5 months (34 batches,
flagged near-zero), approval → move-in 9.5 (29). No ranking changed. The countywide typical
permit wait (`pooled_baseline`, not shown in the app) rises from 4.96 to 5.09 months. The options
were:
(a) treat its APR approval dates as not entitlements, so both waits show "unknown: approval
dates are not entitlements", with the reason in the app (recommended; 4 real decisions is under
the 10 the app needs to show a median, and the reply's 4.8 months cannot be checked);
(b) show 4.8 months with n = 4, labelled from the reply; (c) leave it flagged near-zero as now.

**Decided December 11, 2026: the owner adopted every recommendation below.** State of each
after the table.

| Row | Recommendation | Why |
|---|---|---|
| 1, 5 | Close row 5 as not possible with our portal data; the portal approval wait keeps starting at submittal, labelled `ASSUMPTION`. | Row 1 is done (labels, December 8). No portal file has a completeness date. |
| 18, 21 | Close: prior APN done; tracking ID not adopted. | Prior-APN joining is already in `stitch._link` and `attach_applications`. The tracking ID stays out of git, so a clone could not reproduce the join. |
| 32 | Close: rank on the City's part; the Coastal Commission's part is unknown. | Table A2 field 5 records the jurisdiction's approval [9]; we have no Commission data; Seal Beach is not rankable anyway. |
| 14 | Adopt: same-day ADU rows become "no approval step" in every city, out of the approval wait, ADU wait from application to permit. Measure and show the ranking change before committing. | HCD FAQ section E question 1 [10]. The current rule drops 3,397 rows (93% ADUs) and sets Anaheim's 15.8 months. Largest change left. |
| 6, 11 | Show a ministerial/discretionary split as an extra figure for the 2023 to 2025 reports only, not the ranking; row 11 is covered by row 14; rentals stay out. | `PROJECT_TYPE` exists only from 2023 (49% of finished approval waits, 28% of permit waits). Rentals do not change the order (November 21). |
| 16 | Do not adopt as the ranking; revisit after a stale rule for abandoned records. | Rank correlation 0.29 (November 21). Abandoned records never close, so censoring would read them as very long open waits (`docs/discoveries.md`, December 8). |
| 23, 27, step 16 | Choose the window, recommended 365 days (`ASSUMPTION`), then code and measure. | 68% of ZPCs are followed by a discretionary case within 365 days, 76% within 730; 83 of 461 Laguna housing permits would gain an approval. |
| 35 | Keep the ranking on the APR, which already separates ADUs; label Yorba Linda's portal check "ADUs and houses together". | Splitting the portal type needs descriptions, which we never save. |

State, December 11:
- **Closed, no code:** rows 5, 18/21, 32 and 16 (as the table says).
- **Row 35, done:** `portal_check_label` in `cities.json`, printed by `apr_compare.py --pipeline`.
  The label says the type *may* hold ADUs: our own `assumption_note` says whether it does is
  unknown, and the checklist's claim that it does is not checked by us.
- **Rows 23/27 and step 16, done** (`portal_link.zpc_roles`, `cities.json` `zpc_rule`, window 365
  days, `ASSUMPTION`). A Laguna ZPC is the approval when no discretionary case (Design Review,
  coastal development permit, variance, use permit; exemptions and waivers do not count, row 24)
  is filed on the parcel within 365 days after it; otherwise it is the start of that case's
  approval wait. Measured: 611 of the approved ZPCs (63%) are followed within 365 days; the
  December 2 figures (68%) counted exemptions and waivers. Laguna portal permit check: permits with
  no approval 220 to 168, issued and linked to an approval 167 to 210, median approval to permit
  9.9 to 8.4 months. Master file: 317 approvals now start at a ZPC; their approval wait median
  2.8 to 4.9 months. APR approvals matched to the portal 168 to 177. APR rankings unchanged (they
  do not use the portal).
- **Rows 6/11, done:** `summary_project_type` in `pipeline.build()` and an app expander
  "Ministerial and discretionary apart". The type comes only from Table A rows of the 2023 reports
  on (`stitch.PROJECT_TYPE_FROM_YEAR`); a project whose rows disagree is "both" and left out.
  Projects: Ministerial 4,462, Discretionary 238, both 32, none 18,015. Not in the ranking; the
  ranked summary is unchanged.
- **Row 14, done** (owner approved version B after seeing the measurement). An ADU row with the
  same approval and permit date has no approval step: `stitch.recode_no_approval_step` blanks its
  approval date in every city (3,195 rows), so it leaves the approval wait, the permit wait and
  approval → move-in. Reports are still flagged on the rows as reported (`drop_same_day_rows(...,
  flag_on=...)`): 22 reports, and the rows dropped fall from 3,397 to 248 (the rest are recoded).
  No city enters, leaves or moves in any of the four rankings. Version A (flag after the recode)
  unflagged 18 reports, brought back Anaheim's same-day house rows (permit wait 0.0, flagged, out
  of the ranking) and added Fullerton to the approval ranking; not chosen.
  **ADU application → permit, done as an extra figure (December 11, owner's request), not
  ranked:** `pipeline` `summary_adu_no_approval` (stage `app_bp`, `timelines.ADU_STAGE_DEFS`) and
  an app expander, with Gov. Code § 66317(a)(3)'s 60 days shown as a reference, not a pass/fail
  line. Statute text: pasted by the owner from Justia [11] on December 11; our own fetches of
  Justia and leginfo.legislature.ca.gov were refused (HTTP 403), so the code edition is not
  confirmed.

### Step 1: may we pull and publish Laguna Beach?

**Answer: yes, with a source and date.** The city's terms page, its
[Legal Notices About this Website](https://www.lagunabeachcity.net/government/departments/city-attorney/legal-website-notices)
(read November 20, 2026), says nothing against automated access or re-use.

**Our rules for every portal city (team decision, November 20, 2026).** The three conditions below were
first reported on November 15 as Laguna Beach's terms, but no source for them was found: they are not on
the legal notices page. The team kept them as **our own rules**, applied to every city we pull, on top of
whatever each city's terms say. They are not the city's terms; do not cite them as such.

| Our rule | How the repo meets it |
|---|---|
| Attribution: credit the municipality as the source of public data. | `attribution` in `cities.json`; every portal figure in this file and `docs/progress.md` names the city portal and the date pulled. |
| Automated access: no server overload or bot-driven traffic spikes. | One request every 8 seconds, every finished month cached, stop on HTTP 403 or 429 (`energov.py`). |
| Restricted assets: no copyrighted logos, official seals, proprietary GIS mapping software or personal records. | We store no images or map layers. Addresses and parcel numbers are one-way hashes; permit numbers, names and descriptions are never saved. |

**History.** The three conditions were reported by a team member on November 15, 2026, with no source
page; `www.lagunabeachcity.net` answered HTTP 403 to our automated requests, so we could not check
them. On November 20 the legal notices page was read in a browser and did not contain them, so they
were relabeled as our rules.

**Portal link: partly confirmed.** Search-engine copies of the city's
[Building & Permits page](https://www.lagunabeachcity.net/government/departments/community-development/building-permits)
describe a "Public Permit Portal" with a "Search Public Records" link (seen November 15, 2026). We have
not seen the link's target address, for the same HTTP 403 reason. A person should open the page in a
browser and confirm it points to the portal in source [6].

**Terms page found, November 20, 2026.** A team member read and saved the city's
[Legal Notices About this Website](https://www.lagunabeachcity.net/government/departments/city-attorney/legal-website-notices)
page (now `terms_url`). It covers accuracy, official copies ("may be obtained from the City Clerk") and
links ("Once you link to another site, you are subject to the policies of that site"). It says nothing
about automated access, re-use or attribution, and **it does not contain the three conditions above**,
so they are now our own rules (see above). Nothing on it forbids our use.
The portal is a separate Tyler site with no terms or `robots.txt` found.

**Update, November 20, 2026, reported by a team member:** an attorney based in Laguna Beach reviewed
the three conditions and said they are correct (as rules to follow; it does not make them the city's terms). Their practice is personal injury; they have
experience of construction permits and of web scraping. This supports the answer but is not a formal
legal opinion or a land-use attorney's review. It does not cover Yorba Linda, whose rows stay out of git.

**Worth a person's judgment:** the city website itself refuses automated requests. The permit portal
is a separate site on Tyler's servers and has not refused us at 8 seconds per request, but the 403 is a
signal about how the city feels about bots. We do not work around it.

### Step 2: what "applied" means

**Decision: treat a portal's `applied` date as the day the application was logged (submittal), not the
day the city deemed it complete. This is an `ASSUMPTION`, not a city definition.**

- **The proposed wording could not be confirmed.** The sentence offered ("an Applied status and date
  ... means your application, plans, and initial plan check fees have been electronically logged into
  the Community Development Department's queue") was checked on November 15, 2026 against the two
  pages given as its source, the Community Development page and `ecode360.com/42894497`. Both
  refused automated requests (HTTP 403), and no search result for either site contains the sentence
  or a definition of "Applied". Do not quote it as the city's wording.
- **What the city does say, indirectly.** Search-engine copies of the
  [Design Review Process page](https://www.lagunabeachcity.net/government/departments/community-development/planning/design-review-process)
  say a planner reviews a submitted application "to see if it is complete for processing" and sends a
  status letter within approximately 30 days saying whether it is complete or incomplete. So
  completeness is decided after submittal. Not read on the page itself.
- **What this means for the numbers.** HCD's "application submitted" is a submittal "determined
  complete by the jurisdiction" [2]. A portal wait measured from submittal starts earlier, so it can
  run longer than the same project's APR wait. Say so wherever the two are shown together.
- **A better answer exists for Accela cities.** Yorba Linda's portal records an "Application
  Submittal" step with its own result and date, so the start of the wait is stated by the city
  instead of assumed. See [Yorba Linda](#yorba-linda-from-the-city-portal).
- **ADUs: decided November 20, 2026: they count,** because they add homes. See [Decisions](#decisions-for-the-team).

### Step 10: Yorba Linda address search

**Result, November 17, 2026: the portal cannot check Yorba Linda's single-family permit dates.**

| | Addresses searched | With a "Residential New Building" record | New APR matches |
|---|---:|---:|---:|
| Tract (one parent parcel, 4 streets) | 6, at least 1 on each street | 0 | 0 |
| Everything else left over | 9 (7 ADU-row, 3 SFD-row; one address has both) | 7 | 2 ADUs, both dates identical |

- **The tract.** 71 of the 80 rows left over are single-family homes on one parent parcel, across
  4 streets, with APR permit dates on 7 days from June to July 2024 and certificates of occupancy
  for 61 of them in 2025. The APR gives none of them an approval date. At all 6 addresses we
  searched, the portal lists only later work (pool, fence, electrical); there is no new-building
  record. The 41 new-building records on the parent parcel are a different batch: opened January
  2026, 40 of them expired, at none of the 71 addresses. Why the 2024 permits are missing is
  unknown (issued in another system, filed under the developer, or not made public).
- **We stopped at 6.** 6 of 6 on every street pointed the same way, so the other 65 tract addresses
  (about 150 requests) were not searched. `accela.py --addresses-from` can finish them if anyone
  needs the full count.
- **Elsewhere the agreement holds.** Matched permits go from 69 to 71, with dates identical for 65.
- **What it means for the 5.2 months: nothing.** The 71 tract rows have no APR approval date and
  are not in the 5.2. That figure was checked separately the same day; see "Pick up here".
- **Count differs from the plan.** A recount on November 17 found 80 rows left (73 SFD, 7 ADU) on
  10 parcels, not 76 on 8. The plan's count method is not recorded.
- **How the search works.** House number in both ends of the number range, the street name without
  its type word, no record type filter. Tested first on 4 addresses the parcel lookup had already
  matched: the right permit was found at all 4. When a search finds one record the portal opens it
  directly and shows no opened date, so `applied` is blank for those (none in this run).

The original plan for this step follows.

**Why.** The parcel lookup matched 69 permits, 65 of them ADUs. The APR's owner single-family
permits, which the repo's 5.2-month permit wait is built on, did not match: 78 permit rows sit on
8 parcel numbers, so they look like tract homes listed under a parcel from before the lots were
split. Each row has its own street address.

**Size** (from `data/raw/yorba_linda_tablea2.csv`, reporting years 2023 to 2025):

| | Count |
|---|---:|
| APR permit rows | 154 |
| On a parcel the lookup already matched | 78 |
| Left to find by address | 76 (73 owner single-family, 3 ADU) |
| Of those, addresses in "number + street" form | 76 |

**Estimate:** 20 to 30 minutes to build and test, then about 230 requests (45 minutes at one per 8
seconds). All 110 unmatched addresses, including rows with no permit date yet, would take about an
hour.

**How.**

1. Add an `--addresses-from` mode to `accela.py` beside `--parcels-from`. The search form already
   has street number and street name fields; the new code splits an APR address into the two.
2. Test on 3 or 4 addresses already matched by parcel, where the right answer is known.
3. **Search with no record type filter** and keep types by name. The filter hid most permits in the
   parcel lookup, and three passing tests did not catch it.
4. Run the 76, then compare with `apr_compare.py`. It joins on the parcel hash today, so it needs an
   address-hash join added for these rows.
5. Addresses are search terms only. Save hashes, as everywhere else.

**Unknown until tested:** how the portal matches street names (prefixes like "Via", suffixes like
"Dr"), and whether new tract addresses exist in the portal under the APR's wording. Report the miss
rate; do not chase every miss.

**What it settles.** Whether the 63-of-69 agreement on permit dates also holds for single-family
homes, and what the approval-to-permit wait is for them when the end date comes from the city's
records. It still cannot check the approval date itself.

### Where we stand today

> **Snapshot of November 17, 2026, kept for the record.** Rules changed after it (ADUs counted,
> Pending split, the checklist rules). Today's figures are in [Pick up here](plan.md#pick-up-here).

#### Approval wait, from the APR

Owner-occupied, 1-200 units, cities with 10 or more approval batches. Computed November 10, 2026 from
the November 7 download [5].

| City | Median months | 90% interval | Batches | Same-day share | Left out for date order |
|---|---:|---|---:|---:|---:|
| Costa Mesa | 5.6 | 4.0 to 7.9 | 24 | 0% | 12 |
| Westminster | 5.2 | 3.7 to 7.4 | 22 | 0% | 2 |
| Dana Point | 5.2 | 4.3 to 9.4 | 23 | 4% | 2 |
| Garden Grove | 3.0 | 2.6 to 3.0 | 12 | 0% | 4 |
| Yorba Linda | 2.7 | 1.3 to 4.1 | 22 | 14% | 1 |
| Orange | 2.5 | 0.8 to 5.2 | 19 | 26% | 2 |
| Placentia | 2.4 | 1.5 to 4.9 | 20 | 10% | 1 |
| Laguna Beach | 2.3 | 1.0 to 3.9 | 56 | 25% | 19 |
| Laguna Niguel | 1.2 (check reporting) | 0.0 to 4.9 | 10 | 50% | 1 |
| Anaheim | 0.0 (check reporting) | 0.0 to 0.0 | 31 | 81% | 3 |

Not rankable: every other jurisdiction has fewer than 10 batches, including Buena Park, Fullerton and
Irvine (9 each) and Santa Ana (8).

#### Permit wait, from the APR

Same filter and date [5].

| City | Median months | 90% interval | Batches | Still waiting | Same-day share |
|---|---:|---|---:|---:|---:|
| Cypress | 15.7 | 9.6 to 27.0 | 10 | 1 | 10% |
| Santa Ana | 15.2 | 10.6 to 23.5 | 10 | 5 | 0% |
| Costa Mesa | 14.5 | 11.2 to 17.6 | 15 | 18 | 0% |
| Laguna Beach | 12.5 | 10.7 to 13.8 | 48 | 36 | 0% |
| Orange | 11.3 | 8.1 to 16.7 | 13 | 12 | 0% |
| Dana Point | 10.5 | 8.1 to 12.9 | 14 | 13 | 0% |
| Placentia | 8.7 | 5.3 to 18.1 | 17 | 13 | 0% |
| Westminster | 7.7 | 4.3 to 22.5 | 10 | 14 | 0% |
| Yorba Linda | 5.2 | 1.7 to 8.2 | 24 | 8 | 21% |
| San Juan Capistrano | 0.4 (check reporting) | 0.2 to 0.6 | 34 | 1 | 6% |
| Anaheim | 0.0 (check reporting) | 0.0 to 8.0 | 64 | 2 | 59% |
| Fullerton | 0.0 (check reporting) | 0.0 to 0.0 | 27 | 2 | 74% |

Not rankable: every other jurisdiction has fewer than 10 batches, including Buena Park and Laguna
Niguel (8 each) and Garden Grove (7).

#### Laguna Beach, from the city portal

Records applied January 2023 to October 2026, pulled November 10, 2026 [6]. Details in `docs/progress.md`.

| Metric | Portal | APR | Comparable? |
|---|---|---|---|
| Approval wait | 2.4 months (969 approved entitlements, all project types) | 2.3 months (56 batches) | Not the same projects. The portal figure includes entitlements for non-housing work. |
| Permit wait | 12.6 months for new single-family (23 permits); 8.3 months for all housing types including ADUs (118 permits) | 12.5 months (48 batches) | Not the same projects. The APR figure excludes ADUs. |

The two sources land close together on both metrics for the one city we can compare. That is
encouraging, not a confirmation: it is one city, and the samples differ.

#### Yorba Linda, from the city portal

Second city, on a different system (Accela Citizen Access) [7]. Pulled November 15, 2026 with
`accela.py`. Rows are not committed; see `terms_notes` in `cities.json`.

**Result: where the two sources can be compared, they agree.** For 69 permits found in both, the
APR's building permit date is the portal's issue date, to the day, for 63 (91%).

| Metric | Portal | APR | Do they match? |
|---|---|---|---|
| Approval wait | Not measurable. 145 of 150 planning records are "Pending", some since 2023, and 3 of 150 have any dated history. | 2.7 months (22 batches) | Cannot be checked. The city does not appear to keep planning records current in the portal. |
| Permit issue date | Dated "Permit Issuance" step on 261 of 263 issued or finaled permits. | `BP_ISSUE_DT1` | **Yes: 63 of 69 identical.** Of the other 6, 3 have the APR date between the portal's applied and issued dates, 2 after issue and 1 before application. |
| Permit wait (approval → permit) | 7.8 months median, middle half 5.4 to 11.2, for 63 matched permits, using the APR approval date and the portal issue date. | 7.8 months for the same 63 permits. The repo's published figure is 5.2 months (24 batches). | Same permits: yes. Against the published 5.2: not comparable, see below. **Checked directly November 17, 2026:** of the 31 owner permits behind the 5.2, 18 are in the portal (15 dates identical); their wait is 8.5 to 10.6 months. |

How the comparison was made. We looked up, by parcel number, the 162 parcels in Yorba Linda's public
APR Table A2 rows for reporting years 2023 to 2025, kept "Residential New Building" permits, and
matched each APR permit date to the portal permit on the same parcel with the nearest issue date
(within 400 days). 77 of 82 APR permit dates had a portal permit on the parcel; 69 matched.

What to keep in mind:

- **The 69 are almost all ADUs** (65 ADU, renter; 4 single-family, owner). The repo's 5.2 months is
  for owner-occupied, non-ADU homes, so 7.8 against 5.2 is two different groups of projects, not a
  disagreement. The 4 matched single-family homes are too few to test the 5.2 figure.
- **Tract homes did not match by parcel.** The APR's 78 owner single-family permit rows sit on 8
  parcels. Checking them needs a search by address, which is not built.
- **The portal adds a date the APR lacks.** For the 63: approval to building application took a
  median of 1.4 months (middle half 0.0 to 3.5; 15 applied the same day, 3 before approval), and
  building application to issue took 5.7 months (3.7 to 8.6). Most of the permit wait is after the
  building application is in.
- **The approval date is still the APR's alone.** The portal confirms the end of the permit wait,
  not the start.
- **Paging the permit list does not work here.** The Building tab has no date filter and its list
  is not in date order: 212 permits paged, none older than October 2025. That pull also has two
  batches that distort a simple median: 119 permits dated October 2026 at about 112 parcels, 79
  opened and issued the same day, and 40 opened in January 2026 that all expired. Cause unknown.
- **A type filter hid most permits.** A parcel search filtered to "Residential New Building" found
  permits on about 1 parcel in 6; the same search unfiltered found them on 5 in 6, listed under that
  same type name. Cause unknown. `accela.py` now lists everything on a parcel and keeps types by name.

#### What this adds up to

| | Approval wait | Permit wait |
|---|---:|---:|
| Jurisdictions in the filtered APR sample | 33 | 33 |
| With 10+ batches | 10 | 12 |
| Of those, flagged for same-day or near-zero dates | 2 (Anaheim, Laguna Niguel) | 3 (Anaheim, Fullerton, San Juan Capistrano) |
| **Rankable today** | **8** | **8** |

Updated November 17, 2026 with the step 5 flags: Placentia's permit wait is now flagged (dates after
the report year that listed them), so the permit wait has 8, and six cities are rankable on both:
Costa Mesa, Dana Point, Laguna Beach, Orange, Westminster and Yorba Linda. The approval wait table
now has a still-waiting column: Costa Mesa 9, Westminster 10, Dana Point 19, Garden Grove 7, Yorba
Linda 8, Orange 0, Placentia 1, Laguna Beach 2 batches. Neither ranking can order its slowest cities with confidence, because
their intervals overlap. One of the 34 jurisdictions has no rows in the filtered sample; which one has
not been checked.

### What blocked each ranking (November 17, 2026; status December 11)

Written November 17, 2026; status of each added December 11, 2026.

**Approval wait**

- **Few applications join.** Only 8.4% of stitched projects at 1-200 units have an application date.
  This is the main reason most jurisdictions can't be ranked. **Still open (December 11):** 7.4% full
  homes only, 35.6% counting ADUs.
- **Each city decides when an application is "complete".** Table A field 4 asks for the submitted
  date, or the date it was determined complete if it was incomplete at submittal [2]. Nothing records
  which one a city used. **Labelled (December 8):** HCD's 2026 Instructions define it as the date
  found complete; the wait is shown as "complete application to approval".
- **Dates out of order.** Laguna Beach has 19 batches and Costa Mesa 12 left out because the
  entitlement date comes before the application date.
- **No one is shown as still waiting.** The still-waiting count is 0 for every city, because
  `stitch.py` only attaches applications to projects that already have a Table A2 row. An application
  with no approval yet is never counted, so this ranking can't see stalled applications. **Fixed
  (step 4, November 17 and 20):** Pending applications are counted as waiting or status unknown.
  The median still uses finished batches only; counting open ones is the next step.

**Permit wait**

- **Same-day and near-zero dates.** Fullerton reports 74% same-day and Anaheim 59%. San Juan
  Capistrano's median is 0.4 months. Today's check only catches exactly 0 months. **Fixed:** flags for
  a high same-day share and a near-zero median (step 5), the same-day report rule (step 15), same-day
  ADU rows recoded as no approval step (row 14), San Juan Capistrano's approval dates set aside (row
  12).
- **Many projects are still waiting.** Costa Mesa has more batches waiting (18) than finished (15).
  A median of finished projects is biased short. **Still open:** the next step in Pick up here.
- **Ministerial and discretionary projects are mixed.** Table A field 14 records which path a project
  took [2], and `extract.py` currently drops Table A's `PROJECT_TYPE`. **Partly fixed (December 8
  and 11):** `PROJECT_TYPE` is kept; it is filled only from the 2023 reports, so the split is an extra
  figure, not the ranking.
- **Impossible dates.** The latest entitlement date in the file is July 10, 2028. **Fixed (row 13,
  December 8):** future dates, dates after the report year and dates over 10 years old are dropped.

**Both**

- **The APR can be 15 months old.** A permit issued in January 2026 may not appear until the report
  due April 1, 2027.
- **The data is self-reported and not verified by HCD** [1].

### What the portal checks changed

Written November 17, 2026, after checking both demo cities' ranked numbers against their portals
(`docs/progress.md`, `docs/eda-yorba-linda-laguna-beach.md`).

- **The APR needs checking, not just filling in.** The checks found what no statistic caught: a
  report year that looks filled in (Yorba Linda 2020: approval, permit and occupancy on one day),
  "still waiting" projects that have permits (16 of 47 in Laguna Beach), and APR permit dates that
  are the portal's application date (39 of 207 in Laguna Beach). So verification is a core output
  of the dataset (step 13).
- **Look up by parcel, not by date.** Paging an Accela list by date could not promise coverage; a
  parcel lookup driven by the APR's own parcels checked Yorba Linda's ranked number in about 100
  requests. It is cheaper, more polite and the same for every platform (step 12).
- **Cover the ranked years.** Both portal pulls started in 2023, but ranked permits go back to
  2018, so Laguna Beach's long outliers could not be checked. A parcel lookup covers whatever years
  the APR rows do.
- **Portals hold different things.** Yorba Linda keeps no current planning records and its 2024
  tract homes are missing; Laguna Beach keeps both. Record it per city (step 14).
- **Flag rows, not cities.** A whole city flagged for one bad report year drops good data (step 15).

### Decisions for the team

Decided, or in use in the code. Open ones are in the plan's "Pick up here".

| Decision | Recommendation | Why |
|---|---|---|
| Which projects count? | **Decided November 20, 2026:** owner-occupied homes plus every ADU (any tenure), 1-200 units; a "without ADUs" figure beside each number | ADUs add homes. About 4 in 5 OC ADU rows are reported as rentals, so all are kept. `ASSUMPTION`: an ADU and the main house on one parcel are two projects. Switch: `INCLUDE_ADUS` in `stitch.py`, "Count ADUs" in the app. |
| One combined score or two rankings? | Two rankings, side by side | A city can be quick to approve and slow to permit. Laguna Beach is 2.3 months on approval and 12.5 on permits. |
| What counts as "applied" in a portal? | **Decided November 15, 2026:** submittal, marked `ASSUMPTION` | No city definition found. See [Step 2](#step-2-what-applied-means). Where a portal records a submittal-accepted step (Yorba Linda), use that. |
| First or last entitlement? | Last | It matches HCD's "completed entitlement". In the Laguna Beach portal data the first gives 9.9 months against 8.4. |
| How is portal data used? | **Decided December 11, 2026 (owner): it is the base of the ranking, pulled quarterly; the APR checks it.** Until then: a cross-check and gap-filler, labeled, never blended. | See [Goal](plan.md#goal). |
| Keep Yorba Linda as the demo's fast city? | **Decided November 17, 2026: yes.** | The team's call after the portal check and `docs/eda-yorba-linda-laguna-beach.md`. The caution on the 5.2 months stays next to the demo. |
