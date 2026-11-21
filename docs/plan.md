# Plan: Orange County approval and permit wait rankings

**Status:** plan, partly built. Written November 7, 2026. Rewritten November 10, 2026 to fix the
goal on two rankings. Updated November 15, 2026: steps 1 and 2 answered (each with an open item), and
a second city, Yorba Linda, test-pulled from a different portal system. Updated November 17, 2026:
step 10 run on a sample; the Yorba Linda tract homes are not in the public portal. Steps 4 to 7
done the same day.

> Prototype, not legal or financial advice. A long wait in this data does not prove the city caused
> it: neither source can separate city delay from applicant delay.

## Pick up here

**November 20, 2026, end of day:** **step 8 done with Seal Beach** (no code change needed; too little
data to rank it). Step 1 closed the same day (portal link confirmed in a browser; the three
conditions kept as our own rules). **Only step 9 (planner review, with step 16 and Seal Beach's type
lists) is left before `main`.**

**November 20, 2026, later:** step 11 done (portal inventory, all 34 jurisdictions; steps 1 to 9 still
open: 1's terms URL, 8, 9). Next for step 8: **Seal Beach**, whose portal address follows Laguna Beach's
pattern. Before pulling: check its public search by hand and read its terms.

**November 20, 2026 update.** Team decisions: **ADUs count** (they add homes), and **"Pending" is not
proof of waiting** (it can mean no one updated the record). Built the same day: ADUs in the ranking
with a "without ADUs" figure beside every number and a switch in the app; Pending split three ways
(step 4). **This changes the demo:** with ADUs, Yorba Linda's permit wait is 6.5 months against
Laguna Beach's 8.0 and both approval waits are flagged near-zero, so the receipt is about $12k per
home (1.9×); full homes only, it stays 7.9 against 12.5 months, about $34k (3.5×). The team should
pick which one the pitch leads with. Laguna Beach's record numbers were checked (R26- and ZPC); its
"Residential Planning Entitlements" (ZPC) records are not in our approval list, and a planner
should say whether they belong (step 16). Details in `docs/progress.md` and `docs/discoveries.md`.

State on November 17, 2026, for whoever opens this next. Work is on the `portal-scraper` branch,
committed, not pushed.

**End of day, November 17, 2026: a good stopping point.** Done today: steps 4 to 7, 10, 12, 13
and 15; the demo cities checked against their own portals; an exploratory comparison
(`docs/eda-yorba-linda-laguna-beach.md`). Tests pass (49); the app runs. **Start tomorrow with:**
step 11 (a person: which of the other 32 cities have a portal, and on which platform), then
`python lookup.py --city <new city> --download` and `apr_compare.py --city <new city> --pipeline`
for the first one found. Optional code tasks: show `data/portal/verification.csv` in the app; the
"open parcels" re-check (Keeping it current); the rest of Laguna Beach's 424 parcels, in several
runs.

**Current goal (team, November 17, 2026): a strong dataset, and a scraper that is easy to reuse
across Orange County cities.** Steps 11 to 15 below are the plan for it; the reasons are in
[What the portal checks changed](#what-the-portal-checks-changed). **Step 12 is built:**
`python lookup.py --city <key>` runs the parcel lookup on either platform. **Step 13 is done for
both portal cities** (`data/portal/verification.csv`): Laguna Beach's ranked permit wait holds
against its own records (12.5 months APR, 12.9 portal, 38 of 44 dates identical). **Step 15 is
done:** Yorba Linda's permit wait is now 7.9 months (was 5.2), still the demo's fast city.

**Steps 4 to 7 and 10 are done.** Results in the steps table below and in `docs/progress.md`.
Steps 1, 2, 3, 8 and 9 wait on a person.

**Yorba Linda's 5.2-month permit wait was checked against the portal (November 17, 2026).** Where
the portal has the permit (18 of 31), the APR's date holds (15 identical), but the wait on those 18
is 8.5 months (APR) or 10.6 (portal issue dates). The 5.2 comes from adding 13 permits, mostly 2020,
that the portal does not have and whose APR approval and permit are days apart (median 0.3 months).
**Decided by the team the same day: Yorba Linda stays the demo's fast city,** with the caution shown. After step 15 its figure is 7.9 months. Details in `docs/progress.md`
and the full comparison in `docs/eda-yorba-linda-laguna-beach.md`. Not built yet: a per-report
flag for rows giving several stages on the same day, which would catch Yorba Linda's 2020 report.

**Waiting on a person:**

| Open item | Where it goes |
|---|---|
| Are Laguna Beach's ZPC "Residential Planning Entitlements" approvals? (step 16) | `entitlement_plan_type_prefixes` for `laguna_beach` in `cities.json` |
| May Yorba Linda rows be published? The city website's terms prohibit re-using or distributing its web content without written permission. | `terms_notes` for `yorba_linda` in `cities.json`; until then the rows stay out of git |

**On this machine only, not in git** (a fresh clone will not have them):

- `data/portal/yorba_linda_permits.csv`, `_plans.csv`, `_steps.csv`: 388 permits, 150 planning
  records and their dated histories.
- `data/portal/cache/yorba_linda/`: the per-record cache, so re-runs request nothing twice, and
  `apr_compare.csv`, the 69 matched permits.
- `data/raw/yorba_linda_tablea2.csv`: Yorba Linda's public APR Table A2 rows with un-hashed parcel
  numbers and addresses, from data.ca.gov. Needed for parcel and address lookups.

If they are gone: `python apr_compare.py --city yorba_linda --download` fetches the APR rows again,
and the parcel lookup (command in `docs/progress.md`) rebuilds the permits in about 560 requests and
75 minutes. With the files in place, `python apr_compare.py --city yorba_linda` reprints the
comparison without contacting the portal.

## Goal

Rank Orange County's 34 jurisdictions on two waits, each with its own ranking:

1. **Approval wait:** application → entitlement approval.
2. **Permit wait:** entitlement approval → building permit.

Everything else (build time, occupancy, a statewide site) is out of scope until both rankings hold up
for Orange County.

## Next steps

In order. Steps 1 to 3 need a person; the rest are code. The reasons are in
[What blocks each ranking](#what-blocks-each-ranking) and the full sequence is in [Phases](#phases).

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
| 9 | Have a planner review the metric definitions and the Laguna Beach type lists. | A person | The `ASSUMPTION` notes in `cities.json` are confirmed or corrected. **Checklist drafted November 20, 2026:** [Planner review checklist](https://claude.ai/artifact/CtELtj8W7r7uzwwZ6QtgvY), 38 rows (the two waits, which projects count, data-quality rules, linking, and the Laguna Beach, Seal Beach and Yorba Linda type lists, step 16 included), each with a Confirm / Correct / Unsure choice. |
| 10 | Search Yorba Linda's portal by street address for the APR permits the parcel lookup could not match. Added November 15, 2026. | Code (`accela.py`) | **Answered November 17, 2026, on a sample: no.** The tract's single-family permits are not in the public portal, so the portal cannot check them. 2 more ADUs matched (65 of 71 identical). See [Step 10](#step-10-yorba-linda-address-search). |

| 11 | **Portal inventory.** For each of the 34 jurisdictions: public permit portal or not, platform (EnerGov, Accela, other, none, unknown), link from the city's own website, terms of use, with a source and date. Replaces step 3. Added November 17, 2026. | A person | **Done November 20, 2026.** Every jurisdiction has an entry in `cities.json`: Tyler EnerGov 13 (incl. Laguna Beach; 2 of them likely, not confirmed), Accela 5 (incl. Yorba Linda; Brea likely), eTRAKiT 3, CityTech 4, OpenGov 3 (Cypress not verified on the city site), other 5 (Garden Grove, Placentia, Newport Beach, Orange, Irvine) plus the County, unknown 1 (Villa Park). Leads from a web search, checked by a team member on the cities' websites the same day. New entries are `inventory_only`: the fetchers refuse them until someone confirms an anonymous public search and reads the terms. Public search confirmed by the team for 6 (Tustin, Brea, San Juan Capistrano, San Clemente, Garden Grove, Irvine); likely login-only for the 4 CityTech cities. |
| 12 | **One lookup interface for every platform:** a city and a list of APR parcels in; housing permits with applied and issued dates out, in the same columns. `accela.py` has it (`--parcels-from`); add it to `energov.py`. Added November 17, 2026. | Code | **Built November 17, 2026.** `energov.py --parcels-from` and `lookup.py` (one command for both platforms). Tested on 2 known Laguna Beach parcels: all 4 cached permits found on each, plus older ones; 3 more parcels looked up (8 requests), records back to 2010. Parcel numbers must keep their dashes. Not yet run on all 424 parcels since 2018 (about 850 requests, 2 hours). |
| 13 | **Verify every portal city's ranked numbers** with `apr_compare.py --pipeline`, and record per city: permits found, same-day agreement, the median on confirmed permits, and APR "still waiting" projects that have a permit. Added November 17, 2026. | Code | **Done November 17, 2026** for Laguna Beach and Yorba Linda: `data/portal/verification.csv` (aggregates only), written by `apr_compare.py --pipeline`. Not yet shown in the app. |
| 14 | **Record what each portal holds** in `cities.json`: record families kept current, earliest year held, whether it has approval dates. Added November 17, 2026. | Code + a person | Filled for every portal city, from the step 13 checks. |
| 15 | **Same-day report flag:** within one city's report year, rows giving approval and permit (or all three stages) on the same day. Drop the flagged rows, not the whole city. Threshold an `ASSUMPTION`. Added November 17, 2026. | Code (`stitch.py`) | **Done November 17, 2026.** `stitch.drop_same_day_rows()`, before stitching. Rule (`ASSUMPTION`): at least 5 rows with two stage dates on the same day, and at least 25% of such rows, in one city's report year. Flags 9 reports, drops 192 rows. Yorba Linda 7.9 months (19 batches) against Laguna Beach 12.5; still the fast city. Demo now about $34k per home, 3.5×. Tests in `tests/test_flags_pending.py`. |
| 16 | **Laguna Beach ZPC records.** Decide whether "Residential Planning Entitlements" (record numbers ZPC-, work class "Zoning Plan Check") are approvals for the approval wait. Added November 20, 2026. | A planner | 1,487 such records, none counted. 83 of 461 housing permits have one on the parcel before them and no approval we count. `cities.json` updated or the type marked "not an approval". |

Steps 4 to 7 and step 10 don't depend on the people steps and can start now. Order for steps 11 to 15:
11 (a person, can start now) alongside 12; then 13 and 14 for each new city; 15 any time. Step 8
becomes "the next city on a platform we support", once step 11 names one. The rule in `CLAUDE.md`
against pushing to `main` names steps 1 to 9; step 10 was added later and is not part of it. Step 8 should wait for step 1: if
the terms don't allow it, we should not pull a second city the same way.

## Step 1: may we pull and publish Laguna Beach?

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

## Step 2: what "applied" means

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

## Step 10: Yorba Linda address search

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

## The two metrics

| | 1. Approval wait | 2. Permit wait |
|---|---|---|
| **Starts** | Housing application submitted | Last land use approval received ("completed entitlement") |
| **Ends** | Last land use approval received | First building permit issued |
| **APR fields** | `APP_SUBMIT_DT` (Table A) → `ENT_APPROVE_DT1` (Table A2) | `ENT_APPROVE_DT1` → `BP_ISSUE_DT1` (Table A2) |
| **Portal fields** | Plan record `applied` → `completed`, for approved entitlement plans | Last approved entitlement `completed` at the site → housing permit `issued` |
| **Unit counted** | One approval batch (APR) or one entitlement record (portal) | One approval batch (APR) or one housing permit (portal) |
| **Reported as** | Median months, 90% interval, count, number still waiting | Same |

HCD's definitions [2]: "application submitted" means a submittal "determined complete by the
jurisdiction", and "completed entitlement" means all land use approvals needed for a building permit
have been received, with "no additional action required" (p. 5).

**ASSUMPTION:** the portal mappings are ours, not HCD's or the city's. The plan record's `completed`
date stands in for approval, and the portal's `applied` date stands in for application. What each
city means by those dates is unknown. We treat "applied" as submittal ([Step 2](#step-2-what-applied-means)).

**Which projects count.** The two sources do not cover the same projects today:

| | APR | Portal (Laguna Beach) |
|---|---|---|
| Included | Owner-occupied, plus all ADUs (from November 20, 2026), 1 to 200 units | New single-family, ADU and new mixed-use permits; all approved entitlement plans |
| Tenure known | Yes | No |
| ADUs | Included from November 20, 2026 (excluded before); "without ADUs" shown beside | Included |

The team needs to pick one population for the ranking (see [Decisions](#decisions-for-the-team)).

## Where we stand today

### Approval wait, from the APR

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

### Permit wait, from the APR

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

### Laguna Beach, from the city portal

Records applied January 2023 to October 2026, pulled November 10, 2026 [6]. Details in `docs/progress.md`.

| Metric | Portal | APR | Comparable? |
|---|---|---|---|
| Approval wait | 2.4 months (969 approved entitlements, all project types) | 2.3 months (56 batches) | Not the same projects. The portal figure includes entitlements for non-housing work. |
| Permit wait | 12.6 months for new single-family (23 permits); 8.3 months for all housing types including ADUs (118 permits) | 12.5 months (48 batches) | Not the same projects. The APR figure excludes ADUs. |

The two sources land close together on both metrics for the one city we can compare. That is
encouraging, not a confirmation: it is one city, and the samples differ.

### Yorba Linda, from the city portal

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

### What this adds up to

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

## What blocks each ranking

**Approval wait**

- **Few applications join.** Only 8.4% of stitched projects at 1-200 units have an application date.
  This is the main reason most jurisdictions can't be ranked.
- **Each city decides when an application is "complete".** Table A field 4 asks for the submitted
  date, or the date it was determined complete if it was incomplete at submittal [2]. Nothing records
  which one a city used.
- **Dates out of order.** Laguna Beach has 19 batches and Costa Mesa 12 left out because the
  entitlement date comes before the application date.
- **No one is shown as still waiting.** The still-waiting count is 0 for every city, because
  `stitch.py` only attaches applications to projects that already have a Table A2 row. An application
  with no approval yet is never counted, so this ranking can't see stalled applications.

**Permit wait**

- **Same-day and near-zero dates.** Fullerton reports 74% same-day and Anaheim 59%. San Juan
  Capistrano's median is 0.4 months. Today's check only catches exactly 0 months.
- **Many projects are still waiting.** Costa Mesa has more batches waiting (18) than finished (15).
  A median of finished projects is biased short.
- **Ministerial and discretionary projects are mixed.** Table A field 14 records which path a project
  took [2], and `extract.py` currently drops Table A's `PROJECT_TYPE`.
- **Impossible dates.** The latest entitlement date in the file is July 10, 2028.

**Both**

- **The APR can be 15 months old.** A permit issued in January 2026 may not appear until the report
  due April 1, 2027.
- **The data is self-reported and not verified by HCD** [1].

## What the portal checks changed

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

## How the two sources work together

1. **The APR is the base.** It covers every jurisdiction with one set of definitions, so the county
   ranking is built on it.
2. **Portals check the APR, city by city, and fill gaps.** Each portal city's ranked numbers are
   verified against its own permits (step 13). A portal has an applied date on every record and
   shows what is still waiting, so it can also make an unrankable city rankable, starting with the
   approval wait, where the APR is weakest.
3. **Never blend sources in one number.** Each ranked row is labeled `APR` or `City portal`. Where a
   city has both, show both and the difference.
4. **A portal number is ranked only when** its type lists have been reviewed by a planner, the city's
   terms of use have been checked by a person, and it has 10 or more records.
5. **Which Orange County cities have a public portal, and on which system, is unknown for 32 of 34.**
   We have used two: Laguna Beach on Tyler EnerGov and Yorba Linda on Accela Citizen Access. Each
   system needs its own fetcher. Listing the rest is the first task in Phase 2.

## Ranking rules

These apply to both rankings.

- **Rank in tiers.** Separate cities only when their intervals do. Choose the exact tier method in
  Phase 3.
- **A minimum of 10 batches or records.** Below that, the city is listed as "not enough data" and is
  never shown as fast.
- **Flagged cities sit outside the ranking.** Flags: a high same-day share, a median near zero, dates
  outside the reporting year, and future dates. Choose the thresholds in Phase 1.
- **Count what is still waiting.** Use a Kaplan-Meier estimate so stalled projects count. Label them
  "no further activity reported", because the APR has no cancellation data.
- **Split ministerial from discretionary if the data allows.** Check whether Table A's project type
  field joins well enough, given the low application join rate.
- **Show the evidence on every row:** count, interval, still-waiting count, flags, source (`APR` or
  `City portal`), latest data date, and a link to the source.
- **Word it carefully.** Say "longest reported wait", and put the city-versus-applicant caveat next to
  the ranking.
- **Give cities a way to respond.** A public page explains how to dispute a number. Corrections to APR
  data go through HCD's revised APR process [3].

## Keeping it current

| Question | Answer | Source |
|---|---|---|
| How often is the APR file published? | Weekly is the stated frequency. | data.ca.gov [1] |
| Does it really change weekly? | Unknown. We have two update dates, October 30 and November 6, 2026. | `docs/fields.md`; [1] |
| How often do cities report? | Once a year, for the previous calendar year, due April 1. | HCD instructions p. 1 [2] |
| Can old reports change? | Yes. Revised APRs for 2018 through 2024 are accepted. | HCD webinar slide 12 [3] |
| How current is a portal? | Unknown. Records carry a status, but we have not checked how quickly a city updates them. | [6] |

**Sources disagree:** the APR dataset's metadata gives its coverage as 2018 to 2022, but the file has
reporting years through 2025. Trust the file, and raise the mismatch with HCD.

```
Check APR metadata -> Changed? -> Download -> Validate -> Run pipeline -> Compare -> Publish
     no change: record "checked, no change" and stop
     validation fails: keep last good version and alert the team
```

**Finding new permits (team question, November 17, 2026).** A parcel lookup only finds parcels we
already know, so it checks; it does not discover. Three jobs, all through `lookup.py`:

| Job | What it finds | How often (to decide) | Platforms |
|---|---|---|---|
| Recent months (`--start --end`) | Permits applied recently, before any APR reports them | Monthly | EnerGov. Not Yorba Linda's Accela Building tab, which has no date filter: there, unknown whether the city publishes another permit feed. |
| Parcels (default) | Each parcel's full history, any year; checks the APR | After each APR release (due April 1), and for new parcels the recent pull turns up | All |
| Open parcels | Permits issued since the last check, on parcels with something still open (permit not issued, APR "still waiting") | Monthly or quarterly | All. Not built yet. |

Portal pulls run separately and re-request only recent months. For Laguna Beach the pace is one
request every 8 seconds; at 4 seconds the portal reset the connection after about 50 requests. Stop
on any block. How often to re-pull is a Phase 2 decision.

Publish two dates on the site: **last checked** and **data last changed**. "Updated this week" can't
imply "includes this week's permits".

## Phases

Each phase ends with a check, so we don't build more than the evidence supports.

| Phase | Work | Done when |
|---|---|---|
| **1. Fix the APR rankings** | Count applications that have no approval yet. Try to raise the application join rate. Keep Table A's project type field. Add near-zero, out-of-year and future-date flags with thresholds. Add tests. | Both tables above are regenerated with flags and still-waiting counts, and we know how many more cities became rankable. |
| **2. Portal coverage** | A person lists which of the 34 jurisdictions have a public permit portal and on which system, with a source and date, and checks each one's terms. Add a second Tyler EnerGov city. Make `portal_link.py` use merged sites and limit how far back an entitlement can link. | We know how many unrankable cities a portal could cover, and the scraper works for two cities. |
| **3. Ranking method** | Add Kaplan-Meier, tiers and the ministerial split. Have a planner review the metric definitions and the portal type lists. Join portal and APR records by parcel hash for Laguna Beach. | Rankings hold up when the method changes slightly, or the instability is shown. We have a measured APR-versus-portal difference for at least one city. |
| **4. Orange County site** | Two ranked tables, a methods page, a dispute page and a change log, on a scheduled job. | The site runs unattended for 4 weeks, and one failed validation is caught correctly. |
| **5. Validate with users** | Show it to a nonprofit and a city. | A real user says they would use it, and we know the error rate. |

**Done so far (November 10, 2026):** the APR pipeline produces both tables; the Laguna Beach portal
scraper, link and master file work (`docs/progress.md`).

## Decisions for the team

| Decision | Recommendation | Why |
|---|---|---|
| Which projects count? | **Decided November 20, 2026:** owner-occupied homes plus every ADU (any tenure), 1-200 units; a "without ADUs" figure beside each number | ADUs add homes. About 4 in 5 OC ADU rows are reported as rentals, so all are kept. `ASSUMPTION`: an ADU and the main house on one parcel are two projects. Switch: `INCLUDE_ADUS` in `stitch.py`, "Count ADUs" in the app. |
| One combined score or two rankings? | Two rankings, side by side | A city can be quick to approve and slow to permit. Laguna Beach is 2.3 months on approval and 12.5 on permits. |
| What counts as "applied" in a portal? | **Decided November 15, 2026:** submittal, marked `ASSUMPTION` | No city definition found. See [Step 2](#step-2-what-applied-means). Where a portal records a submittal-accepted step (Yorba Linda), use that. |
| First or last entitlement? | Last | It matches HCD's "completed entitlement". In the Laguna Beach portal data the first gives 9.9 months against 8.4. |
| How is portal data used? | As a cross-check and gap-filler, labeled, never blended | One city so far, with unreviewed type lists. |
| Is it a "worst cities" list? | Lead with the waits, and also show the fastest cities | Cities are more likely to engage, and it shows what's achievable. |
| Keep Yorba Linda as the demo's fast city? | **Decided November 17, 2026: yes.** | The team's call after the portal check and `docs/eda-yorba-linda-laguna-beach.md`. The caution on the 5.2 months stays next to the demo. |
| Who owns the definitions? | Name one person, and have a planner review | Someone has to keep these judgment calls current. |

## Out of scope for now

- **Build time and "complete".** The APR's occupancy date accepts a certificate of occupancy, final
  inspection, notice of completion or final permit, and no field says which was used [2][4].
  Huntington Beach reports 440 permit rows and no occupancy dates. Neither ranking in this plan ends at
  occupancy, so this does not block them. The earlier analysis is in this file's git history.
- **Statewide.** The APR file covers every county, so the APR side would extend. Portals would not
  without per-city work.

## Small fix to make next

`docs/fields.md` marks `NO_OTHER_FORMS_OF_READINESS` as "INFERRED, not confirmed". The Table A2 data
dictionary now confirms it is the number of units issued certificates of occupancy or other forms of
readiness. [4]

## Sources

Sources 1 to 4 checked November 7, 2026. Source 6 checked November 10, 2026. Source 7 checked November 15, 2026.

1. [APR dataset, data.ca.gov](https://data.ca.gov/dataset/housing-element-annual-progress-report-apr-data-by-jurisdiction-and-year): frequency, last updated date (November 6, 2026), coverage and self-reporting statement. Rights: "No restrictions on public use". License: "not specified".
2. [HCD APR Instructions](https://www.hcd.ca.gov/sites/default/files/docs/planning-and-community/housing-element-annual-progress-report-instructions.pdf) (PDF dated January 30, 2026): definitions on p. 5, Table A fields 4 and 14, and Table A2 fields 5, 8, 10 and 11. Gov. Code § 65400.
3. [HCD 2025 APR webinar slides](https://www.hcd.ca.gov/sites/default/files/docs/planning-and-community/2025-apr-webinar-slides.pdf) (PDF dated December 30, 2025): timeline on slide 4, revisions on slide 12.
4. [APR Table A2 data dictionary](https://publish.data.ca.gov/dataset/81b0841f-2802-403e-b48e-2ef4b751f77c/resource/354a375a-821d-4d4e-97ab-4d79c2925fce/download/annualprogressreport_tablea2_datadictionary-2.docx) (last updated October 1, 2026): `CO_ISSUE_DT1` and `NO_OTHER_FORMS_OF_READINESS`.
5. Orange County APR figures: computed from `data/sample/oc_tablea.csv` and `oc_tablea2.csv` with `pipeline.build(1, 200)`, using the data downloaded on November 7, 2026.
6. [Laguna Beach Citizen Self Service portal](https://lagunabeachca-energovweb.tylerhost.net/apps/selfservice) (Tyler EnerGov), checked November 10, 2026: public permit and plan search, no login. No `robots.txt` or terms of use found. Figures computed from `data/portal/laguna_beach_master.csv` with `portal_master.py`.
7. [Yorba Linda Accela Citizen Access portal](https://aca-prod.accela.com/YORBALINDA/Cap/CapHome.aspx?module=Building&TabName=Building), checked November 15, 2026: linked from the city's [Building page](https://www.yorbalindaca.gov/186/Building) as the "Accela Citizen Access online portal". Public record search, no login. No `robots.txt` (404). City website [Terms and Conditions](https://www.yorbalindaca.gov/124/Terms-and-Conditions) read the same day: silent on automated access; prohibit re-using, distributing or mirroring the City's web content without written permission. Figures computed from the local, uncommitted `data/portal/yorba_linda_*.csv`.
