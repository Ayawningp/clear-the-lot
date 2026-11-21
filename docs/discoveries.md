# Discoveries

Things we learned that change how we work. One entry per finding, newest first, each with the date
and how we know. If it is not confirmed, say so. Plans go in `docs/plan.md`, what was built and what
it produced goes in `docs/progress.md`, and ideas we dropped go in `docs/closed-ideas.md`.

> Prototype, not legal or financial advice.

## November 21, 2026

How we know, for every entry here: `sensitivity.py` and `sensitivity_check.ipynb` turn one planner
checklist rule off at a time and rerun `pipeline.build(1, 200)`; the baseline reproduces the published
summary exactly for all 132 city-stages. Rank correlation is Spearman's, over cities ranked in both
versions. Details in `docs/progress.md`.

- **The same-day report rule (plan step 15, checklist row 14) now mostly removes ADUs.** It was set on
  November 17, before ADUs were counted, when it dropped 192 rows. With ADUs it flags 22 reports and
  drops 3,397 rows: 93% are ADUs, and 3,378 give only approval and permit on the same day. Only 9 give
  approval, permit and occupancy on one day, the case the rule was written for. Same-day ADU dates fit
  an ADU approved by staff with no separate entitlement step; not confirmed with any city.
- **Anaheim's ranked permit wait does not compare like with like.** All 1,856 Anaheim ADU rows with an
  approval and a permit date give both on the same day, and the rule above drops every one. The
  published 15.8 months (26 batches, the slowest ranked city) comes from its non-ADU rows, while other
  cities' figures include ADUs. With the rows kept, Anaheim's median is 0 months and it is flagged.
  Fullerton loses 1,218 ADU rows the same way. A planner should decide how to treat these (checklist
  row 14).
- **Rules 11 and 12 decide which cities are ranked, not their order.** Turning either off adds cities
  (1 and 3 to the approval ranking, 0 and 3 to the permit ranking) and leaves the order of the others
  unchanged (correlation 1.00).
- **Medians count finished applications only, so the stale-Pending rule (checklist row 16) moves no
  rank today.** `docs/plan.md`'s ranking rules call for a Kaplan-Meier estimate; `timelines.summarize`
  does not use one yet. With one, open applications count, censored at the end of the last report year
  that listed them as Pending. Only "waiting" cases open: correlation 0.83, Garden Grove 4th to 7th
  (3.0 to 7.9 months). Stale cases open too: correlation 0.29; San Clemente 1.5 to 30.2 months, Santa
  Ana 6.1 to 12.6, Garden Grove never reaches a median. Which is right depends on whether those
  Pending records are real open cases, which only the cities can say.
- **Including rentals barely moves the order.** Rentals of every type (checklist row 6): correlation
  0.98 (approval) and 1.00 (permit), 2 cities added to each ranking. Also removing the 200-unit cap
  (row 8) adds Irvine and Laguna Niguel to the permit ranking and moves no ranked city. A
  100%-affordable split could not be tested: the committed sample has no income-band columns.

## November 20, 2026

- **A second EnerGov city needed no code changes.** Seal Beach's portal took the same requests as
  Laguna Beach's; only its `cities.json` entry and type lists were new. Evidence that the EnerGov path
  scales, for portals on the same `/apps/selfservice` pattern.
- **A portal only reaches back to its launch.** Seal Beach's planning records start August 2024 (its
  EnerGov launch); building permits were carried over from 2023. So most of its housing permits have no
  approval in the portal, and a young portal cannot fill the APR's older gaps. Check each portal's
  earliest year before planning on it (`earliest_records` in `cities.json`).
- **The archived copy is the way to read a terms page that has gone.** Seal Beach's Terms of Use is a
  404 on the live site; the Internet Archive copy of August 14, 2026 was read and saved by a team member.
  Whether it is still in force is unknown.

- **Tyler EnerGov is Orange County's most common permit system, but not a majority.** Of 34
  jurisdictions: 13 EnerGov, 5 Accela, 3 eTRAKiT, 4 CityTech, 3 OpenGov, 6 other or the County's own,
  1 unknown. Our two fetchers cover 18 at most, and only where the portal has a public search without
  login, which the team confirmed for 6 so far. The 4 CityTech portals look login-only. EnerGov address
  paths differ (`/apps/selfservice`, `/energov_prod/selfservice`, a tylertech.com host), so
  `energov.py` may need small changes per city. Web search leads checked on city websites by a team
  member; details per city in `cities.json`.
- **Several cities changed systems recently** (Santa Ana to Accela on July 1, 2026; Orange in February
  2025; Irvine moved some applications to Symbium). A new portal may not hold records from before the
  switch, so check the earliest year each one holds (plan step 14).

- **Counting ADUs changes the demo more than any fix so far.** With ADUs, Yorba Linda's permit wait
  is 6.5 months and Laguna Beach's 8.0 (was 7.9 and 12.5), the county's typical permit wait falls
  from 11.0 to 5.0 months, and both demo cities' approval waits are flagged near-zero (ADU approvals
  are mostly reported on the application day). Full homes only, the numbers barely move. Computed
  with `pipeline.build(1, 200)` with and without ADUs.
- **With ADUs, the portals check far more of the ranking.** Yorba Linda: 89 of 131 ranked permits
  found in its portal, 77 dates identical (was 16 of 20). Laguna Beach: 92 of 182, 64 identical, 22
  where the APR date is the portal's application date. `data/portal/verification.csv`.
- **Most "Pending" applications are old.** Of 1,680 Pending applications with no approval in any
  report (ADUs included), 932 were filed longer ago than 9 in 10 finished approvals took. They now
  count as "status unknown", not still waiting. Pending may only mean no one updated the record, as
  on Yorba Linda's portal. Not confirmed per application.
- **An ADU application could lend its date to the house on the same parcel.** Applications joined
  on parcel alone. Now an ADU application joins only an ADU project. Full-homes approval waits moved
  a little (Laguna Beach 2.3 months from 56 batches to 2.3 from 53).
- **Laguna Beach record numbers tell the record family, not whether it is housing.** Seen on one
  page of November 2026 permits and plans (4 requests): `R26-` is every 2026 residential building
  permit, reroofs and fences included; `ZPC-2026-` is Zoning Plan Check, including "Residential
  Planning Entitlements" and ADU/JADU reviews. Our date search already returns all of them, so a
  prefix search adds nothing for Laguna Beach.
- **Our approval list skips Laguna Beach's ZPC "Residential Planning Entitlements".** 1,487 records
  (most 2023 onward), none counted as approvals. 83 of 461 housing permits have one on the parcel
  before them and no approval we count. Whether it is an approval or a zoning check of building
  plans is unknown: a planner should decide (plan step 16).

## November 17, 2026

- **Filled-in report years are not rare in Orange County.** A simple count (rows giving two stages
  on the same day, per city report) flags 9 of 139 reports, 4 of them Fullerton's. Dropping those
  rows moves Yorba Linda from 5.2 to 7.9 months and makes 16 of its 20 ranked permits checkable in
  its portal (was 18 of 31).

- **Laguna Beach's long waits are mostly before the building application.** In 4 of its 5 longest
  approval-to-permit waits (54 to 82 months), the city's portal shows the building application
  filed 2 to 5 years after the approval. The APR can't show this; the portal can. Whether the
  owner or the city caused the gap is unknown.
- **The APR sometimes reports an older approval than the latest one.** For 2 of those 5, the portal
  shows a newer approval; from it the waits are 34.5 and 49.1 months, not 70.4 and 58.5.

- **A city's whole report year can be filled in rather than measured.** Yorba Linda's 2020 APR gives
  approval, permit and occupancy on the same day for 8 rows, and approval and permit on the same day
  for 11. Our flags (same-day share, near-zero median) and a standard IQR outlier rule all miss it,
  because it is one year among several. A per-report check would catch it. Details in
  [eda-yorba-linda-laguna-beach.md](eda-yorba-linda-laguna-beach.md).
- **The APR's "still waiting" can be badly overstated.** 16 of 47 Laguna Beach projects the APR shows
  as waiting for a permit have one issued in the city's portal.
- **Yorba Linda's 5.2 months is held down by permits the city's portal does not have.** Of 31, the
  portal has 18 and confirms 15 dates exactly; those 18 wait 8.5 to 10.6 months. The other 13,
  mostly 2020, show approval and permit days apart in the APR (median 0.3 months). A low median can
  rest on a small group of near-same-day rows that no flag catches (21% same-day share, under the
  50% flag). Checked with `apr_compare.py --pipeline`.
- **The plan searched the wrong homes for Yorba Linda's 5.2 months.** The 2024 tract homes have no
  APR approval date, so they are not in the approval-to-permit figure. It is built from 31 permits,
  25 issued 2018 to 2022. Check which rows feed a number before testing it.
- **Most APR approval dates are in an earlier year than their report.** 65% of owner rows. A
  permit row carries the project's approval date forward. So "out-of-year" can only mean a date
  AFTER the report year.
- **Laguna Beach may report some building permits by application date.** For 39 of 207 permits
  matched to the city portal, the APR permit date is the portal's application date. Not confirmed.

- **A city's public portal can be missing a whole tract.** 71 Yorba Linda single-family permits
  issued in mid-2024 (APR) have no new-building record in the city's Accela portal, by parcel or
  by street address; the same addresses show later pool and fence permits. So "check the APR
  against the portal" only works for the kinds of permit the portal actually holds. Here that is
  mostly ADUs. Found by searching 6 addresses on all 4 tract streets (plan step 10).
- **An Accela search that finds one record skips the list.** It opens the record page directly,
  and that page has no opened date. `accela.py` handles it; the applied date is left blank.

## November 15, 2026

- **Orange County cities do not share one permit system.** Laguna Beach runs Tyler EnerGov.
  Yorba Linda runs Accela Citizen Access, linked from the city's own
  [Building page](https://www.yorbalindaca.gov/186/Building) (read November 15, 2026). The EnerGov
  scraper does not carry over; each system needs its own fetcher (`energov.py`, `accela.py`) that
  writes the same CSV columns. The other 32 jurisdictions are unknown.
- **An Accela search list has one date per record.** Every other date sits in the record's
  "Processing Status" history, which costs two more requests per record. So an Accela pull is sized
  by records opened, not by months, and we pull only the record types we need.
- **That history is richer than anything EnerGov gave us.** It names each step with a result and a
  date: submittal accepted, each review marked "Revision Required" or "Approved", revisions
  submitted, permit issued. Seen on one Yorba Linda permit; how consistently staff fill it in is
  unknown. If it holds up, it could split a wait into time with the city and time with the
  applicant, which neither the APR nor Laguna Beach's portal can do.
- **A portal can be public and still not be kept current.** 145 of 150 Yorba Linda planning records
  are "Pending", some since 2023, and only 3 have any dated history. Its building permits are well
  kept (147 of 150 have a history). Check each record family before counting on it.
- **The APR's permit dates check out against a city's own records.** For 69 Yorba Linda permits
  found in both, the APR's building permit date equals the portal's issue date to the day for 63.
  An early single mismatch (APR date = portal applied date) turned out to be 1 of 3 such cases, not
  a pattern. First time we have checked APR dates against an independent record.
- **A search filter can silently hide records.** On Yorba Linda's portal, a parcel search filtered
  to "Residential New Building" missed most permits that the unfiltered search lists under that
  same type name. A passing test on three parcels did not catch it; the low hit rate did. When a
  result looks thin, re-check a few cases with the filters off before explaining it.
- **The way in to an Accela city with no date filter is the parcel, not the list.** Look up the
  parcels the public APR already names: one search per parcel, two requests per permit, and every
  hit is comparable to the APR. It cannot find projects the APR leaves out.
- **Most of the permit wait is after the building application.** For 63 matched Yorba Linda
  permits (nearly all ADUs): 1.4 months from approval to building application, 5.7 from application
  to issue. Only a portal can show this split.
- **Batches hide in permit lists.** 36 Yorba Linda permits at 34 parcels were opened and issued on
  the same day, and 40 opened in one month all expired. A plain median over them is meaningless.
- **Free-text fields leak personal information in unexpected places.** Staff comments run over
  several lines and can name people. Parse by page structure and take only named fields; never split
  a page into text and filter afterwards.
- **A city can switch the date filter off per tab, and then we cannot pull a date range.** Yorba
  Linda's Planning tab filters by date; its Building tab does not. The Building list is not one
  newest-first run: the first 100 results went from October 2026 back to October 2025, and the next
  results started at October 2026 again. After 212 permits (about 470 requests) the oldest was
  still October 2025, so we stopped. Reaching 2023 to 2025 needs a different way in, such as
  looking up specific parcels or record numbers.
- **Accela rejects a search with no `Origin` and `Referer` headers** ("potential cross-site request
  forgery"). A browser sends both. This is a form check, not a block.
- **Portal pages carry personal information we must not keep.** Yorba Linda's project name column
  can be a surname, record pages show the owner, and the history shows staff names and free-text
  comments. `accela.py` never reads these into a row, and a test checks it.
- **City websites and permit portals have different rules.** `www.lagunabeachcity.net` answered
  HTTP 403 to automated requests on November 10 and 15, 2026. Yorba Linda's
  [Terms and Conditions](https://www.yorbalindaca.gov/124/Terms-and-Conditions) do not mention
  automated access but prohibit re-using, distributing or mirroring the City's web content without
  written permission. Whether that covers permit records on Accela's servers is unknown, so Yorba
  Linda rows are not committed.
- **The meaning of "applied" has no published city definition we could find** for Laguna Beach. A
  proposed sentence could not be traced to either page given as its source. See Step 2 in
  `docs/plan.md`.

## November 10, 2026

From the Laguna Beach pull; details and numbers are in `docs/progress.md`.

- **Go slower than the advice suggests.** At one request every 4 seconds the portal reset the
  connection after about 50 requests. At 8 seconds it did not.
- **EnerGov searches need an exact request shape:** type and status filters sent as `"none"`.
- **Cache every finished unit of work.** The first long pull failed partway and resumed from cache.
- **Each city names its own record types,** so each needs its own reviewed type lists.
