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
- Conclusion and caveats in `docs/plan.md`, Step 10.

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
December 2) and sorted the 38 rows in `docs/plan.md`, "Checklist answers": 23 adopted, 13 held, 2 open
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

## Where the city trial stands (December 12, 2026): pick up here

All 14 cities on our two platforms have been tried. Branch `city-trial`, local, not pushed. Rows are on
this machine only (`.gitignore`); `cities.json` and these notes are committed.

| Result | Cities |
|---|---|
| Works end to end (types filled, link, master and APR check run) | Aliso Viejo |
| Pulled January 2023 to November 2026; type lists still empty | La Habra (planning records from about April 2024), Laguna Hills, Laguna Niguel, Lake Forest, Tustin |
| Script works, data does not | Brea (placeholder dates; recheck later), Huntington Beach (no new-home permit type) |
| Script cannot search the Building tab | Anaheim (terms silent; Building search has no record-type list) |
| Terms need the City's written permission | Fullerton, Mission Viejo |
| City site refused our fetch; terms unread | Santa Ana, Westminster |
| Portal unreachable | Costa Mesa |

**Next, in order:**

1. **Fill the type lists for the five pulled cities.** For each, reprint the types from the saved
   months (no requests sent):
   `PYTHONIOENCODING=utf-8 python energov.py --city <key> --start 2023-01 --end 2026-11 --list-types`
   (keys `la_habra`, `laguna_hills`, `laguna_niguel`, `lake_forest`, `tustin`). Choose the housing
   permit types (new homes, ADUs, JADUs), the entitlement plan types and their approved statuses, and
   the dead permit statuses, as for Aliso Viejo; mark them `ASSUMPTION` in `assumption_note`. A planner
   should review them.
2. **Run the checks** for each: `python portal_link.py --city <key>`, `python portal_master.py --city
   <key>`, `python apr_compare.py --city <key> --source sample`. Record the results here.
3. **Run the quick tests** (`pytest tests --ignore=tests/test_sensitivity.py`), then push `city-trial`
   and open a pull request when the owner asks.

**Decisions and checks waiting on a person:**

- **Santa Ana and Westminster:** open each city's website in a browser, confirm the portal link and
  read the terms.
- **Fullerton and Mission Viejo:** pull anyway, or ask each City for written permission (a draft
  email to be written later; a person sends it), or a Public Records Act request for the data.
- **Anaheim:** change `accela.py` to search the Building tab by date or by APR parcel, or leave it out.
- **Huntington Beach:** count "Residential Combo" permits, labelled as ADUs and houses together, or
  leave them out.
- **Brea:** recheck its dates in a few months.
- **Laguna Niguel:** whether its city-level figures may be published (its terms allow
  "retaining for reference").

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
