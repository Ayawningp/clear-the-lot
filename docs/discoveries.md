# Discoveries

Things we learned that change how we work. One entry per finding, newest first, each with the date
and how we know. If it is not confirmed, say so. Plans go in `docs/plan.md`, what was built and what
it produced goes in `docs/progress.md`, and ideas we dropped go in `docs/closed-ideas.md`.

> Prototype, not legal or financial advice.

## December 15, 2026: in Costa Mesa an ADU's building permit is called a house

Costa Mesa issues most ADU building permits as "New Single Family Dwelling" (105 APR ADU rows issued
the same day as one) or inside a remodel type (99), after a separate "Accessory Dwelling Unit" record
that carries the application and plan check, and the building permit record is created only weeks
before issue. So the type name does not say the unit type, and the permit's "applied" date is not the
start of the wait. Garden Grove's multi-family permits behave the same way. Before a city's permit wait
is used, check its building application → issue gap against the APR (0.7 months here is a warning).
How we know: the December 15 Costa Mesa entry in `docs/progress.md`.

## December 15, 2026: portals change; recheck the ones that failed

Two portals that failed on December 11 to 13 behaved differently four days later: Costa Mesa, which
refused every connection, now answers and serves anonymous searches; San Juan Capistrano, whose host
did not answer, now answers but asks for a login. A "not reached" city is a recheck, not a verdict,
and a pulled one can close. How we know: one request per portal on December 15 (`docs/progress.md`,
"Which other cities can be pulled").

## December 15, 2026: Garden Grove's untyped ADU permits are faster than its typed ones

The 186 untyped permits counted under the owner's rule are all ADUs by the APR, and take a median 3.7
months from "created on" to issue, against 5.0 for the 797 typed ADU permits. Adding them moves the
city's ADU median from 5.0 to 4.8 (APR like-for-like 5.1). Why they are faster is not known; they may
be simpler work. A planner should look before the figure is published.

## December 15, 2026: where the APR reports one date for two steps, the portal gives the real wait

Laguna Beach and Tustin report approval and application (or approval and permit) on the same day, so
the APR's medians are near zero (Laguna Beach approval 0.05 months; Tustin approval 0.0, approval →
permit 0.6); their portals give 2.8, 3.6 and 5.6. Where both sources measure the same thing since
2023 they agree within about a month (Westminster, Garden Grove, La Habra, Laguna Beach). Counts agree
within about 10% for most cities if permits are compared with APR rows, not units. How we know:
`eda_portals.py`, December 15 (`docs/progress.md`).

## December 15, 2026: a permit's "created on" may be its issue paperwork, not its application

In Garden Grove's permit search, ADU permits are created a median 154 days before issue, but
multi-family permits a median 8 days before (53 of 76 within two weeks): for those, the plan review
apparently ran under a separate plan-check record, and the permit record was made near issue. A
"created" date is an application date only where a check shows it; test it by type before using it
for a wait. How we know: `apr_compare.py` and the opened permits (`docs/progress.md`, December 15).
Not confirmed with the City.

## December 14, 2026: a portal can skip records silently; check every list against its total

Two ways an eTRAKiT portal (San Clemente) hid records without any error: (1) any search lists at
most 1,000 planning rows or 25 permit rows, saying so only in a note ("1,000 of 2,115"); (2) a new
search posted from a results page opens on that page's number, not page 1, so 1,515 of 2,115
planning cases went unlisted in the first full run. Both were caught only because the fetcher
compares what it listed with the total the portal states. So every fetcher should check its list
against the portal's own count, and stop on a first page that is not page 1. How we know: the
December 14 San Clemente runs (`docs/progress.md`).

## December 14, 2026: an APR "no match" can be timing, not a missing record

Huntington Beach's "Residential Combo" permits applied January to June 2025 matched no APR row, which
first read as "Combo is not housing". The cause was timing: those homes were mostly issued in 2026,
after the APR's last report. Looking up APR parcels instead found a Combo issued the same day for 9
of 10 APR permits. So test a permit type against the APR from the APR side (its parcels or
addresses), or only over months the APR already covers. How we know: the December 13 and 14 checks
(`notes` for `huntington_beach` in `cities.json`, "combo_check (2026-12-13)").

## December 14, 2026: some portals can only be searched by address, and leave types blank

Garden Grove's permit search takes an address or a whole permit number, nothing else, so a city-wide
date pull is not possible; the APR's addresses become the index (as for Yorba Linda's parcels). Its
permits also often carry no work type: 38 of 99 listed at 25 sample addresses, and 10 ADU addresses
showed only 6 ADU-typed permits. A type list alone will miss homes there; the APR check sizes the
gap. How we know: 33 requests by hand and in list-only mode, December 14 (`docs/progress.md`).

**Updated December 15, 2026:** the full run found 1,759 of 5,199 listed permits untyped, and the
permit page is blank too. Sampled at 20 unmatched APR addresses, 8 of 15 untyped permits were issued
on the APR's permit date for that address, so the date is the only way to recognise them (owner's
rule, `docs/progress.md`, "Decisions made").

## December 13, 2026: a robots.txt group naming Claude overrides the general group

Newport Beach's portal host allows everyone under `User-agent: *` but has groups for `ClaudeBot`,
`Claude-User`, `Claude-Web` and `anthropic-ai` with `Disallow: /`. A crawler follows the group that
names it, so the general `Allow: /` does not apply to Claude, and Claude does not pull Newport Beach.
Whether the team pulls it any other way is a person's decision. How we know: the host's robots.txt, read December 13, 2026 (`robots_txt` for
`newport_beach` in `cities.json`).

## December 13, 2026: portals hold typo dates years in the future

Laguna Beach's committed rows hold five dates after today, all likely typos in the city's own
records: a finaled date in the year 4202, a plan completed in 2626, one completed in 2034, and two
permits issued in April 2027. None is a housing permit, and none reaches a figure. But two are approval types
(Design Review - Administrative; Residential Planning Entitlements), and `portal_link.py` links an
approval only if it is dated on or before the permit, so those two can never link. A future-date
flag for portal rows, as the APR has (checklist row 13), would catch them. How we know: the
committed `laguna_beach_plans.csv` and `_permits.csv`, checked December 13, 2026.

## December 11, 2026: recoding same-day ADU rows can hide a filled-in report

Anaheim's 2025 report is flagged because most of its rows give approval and permit on the same day.
Most of those are ADUs. Once same-day ADU rows are recoded as "no approval step" (checklist row 14),
judging the report on what is left unflags it, and its same-day house rows come back as 0-month
permit waits. So reports are judged on the rows as the city reported them, before any recode. How we
know: both versions run side by side on the committed sample (`docs/progress.md`, December 11).

## December 11, 2026: the ZPC follow-up share depends on what counts as a follow-up

The December 2 figures (68% of Laguna ZPCs followed by a discretionary case within 365 days, 76%
within 730) are reproduced only when coastal exemptions and waivers count as follow-ups. With them
excluded, as row 24 says they must be, it is 611 of the approved ZPCs (63%) within 365 days. The
rule now coded uses the stricter count. How we know: rerunning both counts on the same Laguna Beach
pull. Not confirmed by the City: whether a ZPC followed by a case is the start of that case's
review (the checklist's answer to rows 23 and 27; Ord. 1732, which it cites, is unverified).

## December 11, 2026

From answers to the owner's questions on checklist rows 12, 20, 29 and 33. The reply ("This reverses
what we told you on Dec 1") reads as coming from the same source as the December 1 checklist answers
(CrossBeam); the owner to confirm. **It is not a City's answer.** Where our own data can test a
claim, the result is given; the rest is **unverified**, including every city code section cited.
One permit number in the reply is not copied here (permit numbers lead to addresses).

- **San Juan Capistrano's APR approval dates are mostly not entitlements (row 12).** Checked in our
  sample, all confirmed:
  - In the 2018 and 2019 reports the approval date falls a few days before the permit (median gap 4
    and 16 days).
  - In 2020 and 2021 the dates are placeholders: January 1, 2020 on all 15 ADU rows that have one,
    July 1, 1961 on all 8 mobile homes.
  - Since 2022 no permit row has an approval date.
  - The 8 same-day rows that flag its 2018 report are mobile homes, not ADUs.

  Not checkable from the APR: that the 2018–19 dates are per-permit dates on tract homes approved
  years earlier as one case, and that only 4 rows carry a real hearing decision (median 4.8 months).
  The reply says this reverses its December 1 answer. So the 0.5-month permit wait is not a wait.
- **Laguna Beach's portal "Completed" date is the decision date (row 20).** Per the reply: 54 of 55
  heard cases checked fall on a hearing date; it is not the end of the appeal period, which would be
  14 days later (LBMC 25.05.040(K)(1), unverified). Staff often close cases late but backdate to the
  hearing. Some decided cases still show "In Process" with no date, so a blank does not mean
  undecided. "Approved" and "Completed" mean the same; key on the date. This matches how
  `portal_link.py` uses the date. Missing dates on decided cases would add to the permits with "no
  entitlement found".
- **Seal Beach's portal "Completed" date is when staff closed the record, not the decision (row
  20).** Per the reply: against 11 Planning Commission decisions it runs from 41 days before to 56
  days after the hearing (median 21 days after). Planning cases have no "Completed" status
  (confirmed in our pull); "Approved" means approved with the appeal period passed. So Seal Beach's
  portal approval dates run late by weeks. Hearing dates are in the Planning Commission agendas
  (sealbeach.primegov.com, not read). Appeal window 10 days (SBMC 11.5.10.050.A), which the reply
  itself calls inferred.
- **Seal Beach "Development Permit, Residential" is a Public Works grading and drainage permit
  (row 29).** Per the reply, not an entitlement and it creates no homes. Our pull: 35 records, in
  the building permits module, in neither our approval nor our housing lists. SBMC Chapter 11.5.20
  "Development Permits" is unrelated (use permits and variances), per the reply, unverified.
- **Seal Beach "Other - Planning Applications" is a zoning sign-off for minor work (row 33).** Per
  the reply: mostly AC condensers, solar and batteries, walls, signs and EV chargers. Our pull: 940
  records (the reply counts 983). 80% are followed by a building permit application on the parcel,
  median 19 days later. The next permit is mostly mechanical (327), electrical (98), remodel (98) or
  solar (65), and **none of 746 is a housing permit**. Not like Laguna's Zoning Plan Check. It is
  in neither our approval nor our housing lists.

## December 8, 2026

From `pipeline.build(1, 200)` on the APR sample, while measuring checklist row 9. The two field
observations are the owner's, **not confirmed** with either city or any source.

- **Westminster's and Santa Ana's waits are mostly ADU waits.** ADUs are 91% of Westminster's
  projects and 92% of Santa Ana's. Permit wait with ADUs and without: Westminster 3.1 months (386
  batches) against 7.7 (10 batches); Santa Ana 1.0 (56, flagged near-zero) against 15.2 (10). Approval
  wait: Westminster 3.5 against 4.5; Santa Ana 6.1 against too few to show. The owner reports both
  cities are tough on ADUs and that ADUs there often remove parking spaces, so some ADUs may skew a
  city's months. The finished-ADU medians are short, so if the cities are tough, it may show in
  applications that stall, are withdrawn or are denied rather than in the medians. Not checked yet;
  no statute on ADU parking has been read for this.
- **An application or permit can be abandoned without ever being closed.** Owner's observation.
  Where we handle it: APR Pending applications older than 9 in 10 finished approvals are "status
  unknown", not still waiting (plan step 4, November 20). Where we do not: 599 APR projects have an
  approval and no permit or occupancy, 244 of them approved more than 36 months before December 31,
  2025, and all count as still waiting for a permit with no age limit; in the portals, an unissued
  permit whose status is not dead counts as "no permit issued yet" however old it is
  (`portal_link.py`). Medians use finished projects only, so this inflates the still-waiting counts,
  not the medians; it would move medians if the censoring of checklist row 16 is adopted.
- **Checklist row 9 (tract permits issued the same day count once) barely matters, and we cannot
  find a tract.** APNs are hashed, so there is no tract or book-page number. Tested on the permit
  wait for all 32 cities with a stage: (A) also merge non-ADU projects permitted on the same day;
  (B) the same, only when they share a parent parcel (`PRIOR_APN`). No ranking changes under either.
  A merges 9 groups: 2 look like real developments (Tustin, 18 homes, 36 units, permitted July 9,
  2019 in two phases; Cypress, 3 projects, 295 units, waits 29.6 to 30.0 months) and 7 look like
  coincidences (Anaheim's apartment projects with waits of 6.7 and 24.7 months; small pairs in
  Laguna Beach, Laguna Niguel, San Juan Capistrano and Yorba Linda, one with waits of 3.3 and 45.3).
  Anaheim moves 15.8 to 16.6 months under A, for the wrong reason. **B merges nothing.** A first
  scratch count said B merged Tustin's 18 homes (28 to 27 batches); that was an error in the
  scratch script, which looked parent parcels up by APN, and those 18 homes have no APN. Each
  Tustin phase has its own parent parcel (8 homes approved December 6, 2016 on one, 10 approved
  January 16, 2018 on another). In the pipeline, 348 non-ADU projects with an approval and a permit
  carry a parent parcel (344 in Tustin), and none share a permit day and a parent across two
  approval dates. B was coded (`timelines.TRACT_BATCHES`) and changes no figure today.
- **The cities that build tracts barely report entitlement dates.** Projects with an approval date:
  Irvine 22 of 4,653, Lake Forest 3 of 1,631, Newport Beach 4 of 261, the County 7 of 2,302. So
  their permit wait has 0 to 7 batches: missing, not slow. None of their rows is dropped by the
  same-day rule. Why they leave it blank is unknown.
- **San Juan Capistrano reports entitlement dates decades old.** Eleven projects in its 2021
  report give approval on July 1, 1961 (8 projects, all **mobile homes**, permit waits about 716 to
  724 months) or November 15, 2002 (3 single-family homes, about 218 to 228 months). *Corrected
  December 11: this entry first called all eleven single-family; the 1961 ones are mobile homes
  (`UNIT_CAT` "MH").* The 1961 date is a placeholder (see December 11). Laguna Beach has one from 2002. 23 finished waits
  over 10 years in all. The median is unchanged (0.5 months), but no rule catches them: row 13
  catches dates after the report year, not before it.
- **ADUs filed with a new house wait much longer for their permit.** 50 ADUs share a parcel and an
  application or approval date with a house project; their permit wait is 11.7 months against 3.9
  for other ADUs. Only 7 have finished, so it is a hint, but it fits the checklist's row 7 (the city
  may hold the ADU until it decides the house; Gov. Code § 66317, unverified).
- **A general approval on a parcel is weak evidence that a Pending application finished.** 3 of the
  4 Laguna Pending applications the portal "contradicted" were ADUs closed only by an administrative
  Design Review, which may be for another project on the parcel. Only same-kind housing records count
  now (row 17).
- **The ministerial or discretionary flag exists only from the 2023 reports on.** Table A's
  `PROJECT_TYPE` is filled for every Orange County application in the 2023 to 2025 reports and for
  almost none before. Joined to our projects, it covers 49% of finished approval waits and 28% of
  finished permit waits. Most ADUs that have it are ministerial (732 of 767 approval waits, median
  0.7 months). So rows 6, 11 and 14 can split by it for recent years only; older projects stay
  "unknown". Why the field starts in 2023 (form change or something else) is not confirmed.
- **The APR dataset on data.ca.gov changed after our download.** Both tables were modified on
  December 4, 2026. For Orange County, Table A is unchanged and Table A2 gained one duplicate row. We
  kept the November 7 Table A2. A future refresh should compare before replacing, as was done here.
- **Where JADUs are filed is unknown in both coastal cities.** Laguna Beach files them with ADUs in
  one planning case type; no building permit type in Laguna Beach or Seal Beach names them.

## December 2, 2026

From checking the returned planner checklist (CrossBeam's answers, PDF dated December 1, 2026)
against HCD's 2026 APR Instructions and November 2026 FAQ (read December 2), our APR sample
(`data/sample/oc_tablea.csv`) and our portal files. Which rows were adopted is in `docs/plan.md`,
"Checklist answers" (now in `docs/progress.md`, "Archive: finished plan steps and checklist answers"). Gov. Code sections and the Coastal Commission's coastal program list answered
HTTP 403, so every statute and coastal-program claim below is **unverified**.

- **HCD confirms the APR's start date is the completeness date.** Definition 4: "'Application
  submitted' means an application submittal that has been determined complete by the jurisdiction."
  Table A field 4 says the same, with a worked example. So the APR approval wait is complete
  application to approval, not filing to approval. Checklist rows 1 and 5.
- **Table A reports only a project's first application.** FAQ, Table A question 12: the planning
  application if there is one, otherwise the building permit. For an ADU with no planning step, the
  Table A date is the building permit application.
- **A city with no entitlement step reports no entitlement date.** FAQ section E question 1: report
  the application in Table A and the permits in Table A2. So most same-day ADU rows mean "no approval
  step", not a reporting error (checklist row 14). The checklist cites a January 2026 FAQ; the one on
  HCD's site today is dated November 2026.
- **An application appears in Table A in one report year.** In our sample, 13,682 of 13,754
  applications appear in only one year, and 1 of 4,330 Pending ones appears in more than one. So a
  "Pending" status is a snapshot from that year, which supports censoring it at the end of that year
  (row 16). HCD's own texts differ slightly here: the Instructions say Table A reports applications
  that "changed status" in the year, while the FAQ says those "determined complete" in the year. Our
  data fits the FAQ.
- **The checklist's fix for stale Pending is the Kaplan-Meier variant already tested.** Censoring
  every Pending application at its report year, stale ones included, is the November 21 version with
  rank correlation 0.29 (San Clemente 1.5 to 30.2 months, Garden Grove no median). With most
  applications censored within a year, a city's median rests on the few finished cases, so it needs
  its censored count and interval shown. The checklist's April 1 date is the filing deadline; the
  status describes the reporting year, so we censor at December 31.
- **Table A has a ministerial or discretionary flag, but our sample dropped it.** Instructions,
  Table A field 14 (mixed projects count as discretionary). The full download's `PROJECT_TYPE`
  column is probably this field (not confirmed); `extract.py` does not keep it. How often it is filled
  for 2018 to 2025 is unknown. Rows 6 and 11 depend on it.
  **Superseded December 8, 2026:** `PROJECT_TYPE` was added to the sample (filled from the 2023
  reports on).
- **The Local Jurisdiction Tracking ID is a weak join key for us.** The Instructions require it but
  allow "N/A" (Table A field 1). `docs/fields.md` found it is often a per-permit number that changes
  between stages, and we keep it out of git because a permit number leads to an address. Useful for
  matching portal records in local data only (rows 1, 18, 21).
- **The APR's entitlement date is the city's, not the Coastal Commission's.** Table A2 field 5 asks
  for the date "all required land use approvals or entitlements were issued by the jurisdiction",
  while Definition 8 ("completed entitlement") covers all land use approvals needed for a permit.
  For Seal Beach (row 32) a portal wait ending at the Commission's permit would not match what the APR
  measures. Seal Beach having no certified coastal program is CrossBeam's claim, not checked.
- **The checklist's portal counts are close to ours but not equal.** They come from CrossBeam's copy
  of the records. Laguna Beach since 2023: approval-status planning records 5,281 (ours 7,324), Denied
  17 (18), Expired building permits 43 (60), ADU/JADU planning cases 104 (100). Seal Beach: "Other -
  Planning Applications" 940 (940), mobile home park 2 (2), "Development Permit, Residential" 35 (36).
- **Most expired Laguna Beach permits were issued first.** 78 of 89 Expired building permits have an
  issue date, so treating Expired as dead (rows 26, 34, 38) dropped real permit waits.
- **Laguna's ZPCs usually open a discretionary case, as the checklist found.** Of 963 cleared or
  approved ZPCs with a parcel, 653 (68%) have a Design Review, coastal permit, variance or use permit
  applied on the parcel within 365 days (732, 76%, within 730); the nearest one follows by a median of
  57 to 70 days. The checklist gives 73% and 50 days without saying its window. The direction holds;
  the window must be chosen before coding row 27.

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
  **Superseded December 11, 2026:** those ADU rows are recoded, not dropped (row 14); the rule now
  drops 248 rows.
- **Anaheim's ranked permit wait does not compare like with like.** All 1,856 Anaheim ADU rows with an
  approval and a permit date give both on the same day, and the rule above drops every one. The
  published 15.8 months (26 batches, the slowest ranked city) comes from its non-ADU rows, while other
  cities' figures include ADUs. With the rows kept, Anaheim's median is 0 months and it is flagged.
  Fullerton loses 1,218 ADU rows the same way. A planner should decide how to treat these (checklist
  row 14).
  **Superseded December 11, 2026:** same-day ADU rows are now recoded as "no approval step" in every
  city (row 14), so the comparison is like for like.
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
  **Superseded December 14, 2026:** four fetchers now (`energov.py`, `accela.py`, `etrakit.py`,
  `ggpermits.py`); per-city results in `docs/progress.md`, "Where the city trial stands".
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
  **Superseded December 11, 2026:** decided (rows 23 and 27): a ZPC is the approval when no
  discretionary case follows within 365 days (`zpc_rule` in `cities.json`).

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
  because it is one year among several. A per-report check would catch it. **Superseded the same day:** the same-day report flag (plan step 15) now catches it. Details in
  the November 17 EDA write-up, now in git (`git show 14b047b:docs/eda-yorba-linda-laguna-beach.md`).
- **The APR's "still waiting" can be badly overstated.** 16 of 47 Laguna Beach projects the APR shows
  as waiting for a permit have one issued in the city's portal.
- **Yorba Linda's 5.2 months is held down by permits the city's portal does not have.** Of 31, the
  portal has 18 and confirms 15 dates exactly; those 18 wait 8.5 to 10.6 months. The other 13,
  mostly 2020, show approval and permit days apart in the APR (median 0.3 months). A low median can
  rest on a small group of near-same-day rows that no flag catches (21% same-day share, under the
  50% flag). Checked with `apr_compare.py --pipeline`.
  **Superseded:** after the same-day report flag it was 7.9 months, and 6.6 counting ADUs (December
  11); see `docs/plan.md`, "Pick up here".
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
  **Superseded November 20, 2026:** all 34 are inventoried in `cities.json`; four fetchers by December 14.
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
  **Superseded December 13 and 14, 2026 (owner):** no-login portals are pulled despite such wording;
  city-level figures are published and rows stay private (`docs/progress.md`, "Decisions made").
- **The meaning of "applied" has no published city definition we could find** for Laguna Beach. A
  proposed sentence could not be traced to either page given as its source. See Step 2 in
  `docs/progress.md`'s archive.

## November 10, 2026

From the Laguna Beach pull; details and numbers are in `docs/progress.md`.

- **Go slower than the advice suggests.** At one request every 4 seconds the portal reset the
  connection after about 50 requests. At 8 seconds it did not. **Updated December 11, 2026:** 10 seconds for every city, since many city sites ask for it.
- **EnerGov searches need an exact request shape:** type and status filters sent as `"none"`.
- **Cache every finished unit of work.** The first long pull failed partway and resumed from cache.
- **Each city names its own record types,** so each needs its own reviewed type lists.
