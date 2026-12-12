# Plan: Orange County approval and permit wait rankings

**Status:** steps 1 to 16 done; the planner checklist's 38 rows decided (December 11, 2026).
**Goal set December 11:** quarterly rankings from the cities' own permit data, checked against the
APR. Next: a portal-based ranking for the cities already pulled, a quarterly refresh, more cities,
then counting open applications and tiers. See [Pick up here](#pick-up-here). Written November 7, 2026; last updated December
11, 2026.

> Prototype, not legal or financial advice. A long wait in this data does not prove the city caused
> it: neither source can separate city delay from applicant delay.

## Pick up here

State on **December 11, 2026**, for whoever opens this next. The hackathon ended on November 7,
2026: there is no deadline, and work continues at the owner's pace.

- **Code:** `main` has everything up to pull request #5. Change `main` only by pull request: work on
  a branch, push it, open a pull request; the owner or a reviewer merges.
- **Work in progress: the city trial** (branch `city-trial`, local, not pushed). Does the code work on
  the 14 other EnerGov and Accela cities? Three at a time, alphabetically. Round 1: Aliso Viejo works
  end to end; Brea's portal dates are placeholders; Huntington Beach works but has no new-home permit
  type; Anaheim, Costa Mesa and Fullerton on hold. Round 2 (La Habra, Laguna Hills, Lake Forest) was
  pulling when work paused; Laguna Niguel is on hold over its terms. Where it stopped, how to resume
  and the open decisions: `docs/progress.md`, "more cities, second round".
- **Tests:** 103 passed on December 11. The full suite takes about 3 to 4 minutes because
  `tests/test_sensitivity.py` reruns the pipeline; `pytest tests --ignore=tests/test_sensitivity.py`
  takes under a minute.
- **Setup:** `python -m venv .venv` and `pip install -r requirements.txt`. A venv cannot be moved:
  if the project folder moves, delete `.venv` and make it again.

**The goal** (set by the owner, December 11, 2026; see [Goal](#goal)): rank Orange County's 34
jurisdictions on the approval wait and the permit wait, **updated every quarter from the cities' own
permit data, and checked against the state's APR data**. Today it is the other way round: the
rankings are built from the APR, and three city portals check them. The planner review (steps 1 to 16,
the checklist's 38 rows) applies to the APR rules and to the three portal cities' type lists.

**Where things stand** (December 11, 2026; ADUs counted unless noted):

- **Approval wait:** 16 jurisdictions have 10+ finished batches; 8 are flagged, so **8 are ranked**:
  Buena Park 1.3 months, Placentia 1.5, San Clemente 1.5, Garden Grove 3.0, Westminster 3.6, Dana
  Point 4.4, Costa Mesa 5.6, Santa Ana 6.1. Full homes only: 8 ranked (Placentia 1.9 to Costa Mesa
  5.6).
- **Permit wait:** 14 with 10+ batches; 4 flagged, so **10 are ranked**: Westminster 3.1, Cypress
  3.8, Orange 5.1, Yorba Linda 6.6, Buena Park 7.4, Laguna Beach 8.1, San Clemente 8.6, Dana Point
  10.2, Costa Mesa 14.5, Anaheim 15.8. Full homes only: 8 ranked (Westminster 7.7 to Cypress 15.7).
- **The demo** (Yorba Linda against Laguna Beach, 6 homes): about $12.5k per home and a 1.9× gap
  counting ADUs; about $32k and 3.4× full homes only. Dollar inputs are `ASSUMPTION`.
- **Not ranked, shown beside the ranking:** a "without ADUs" figure on every number; ministerial
  and discretionary apart (2023 to 2025 reports); ADUs with no approval step, from application to
  permit, with Gov. Code § 66317's 60 days as a reference.
- **Pending applications:** 730 waiting, 949 status unknown (stale), 1 contradicted by a portal.
- **Portals:** all 34 jurisdictions inventoried in `cities.json` (13 EnerGov, 5 Accela, 3 eTRAKiT, 4
  CityTech, 3 OpenGov, 6 other, 1 unknown). Three pulled: Laguna Beach (rows committed), Yorba Linda
  and Seal Beach (rows local only). APR permit dates match the cities' own records in all three
  (`data/portal/verification.csv`).
- **Our rules for every city** (step 1): credit the city, no overload, no restricted assets. They are
  the team's rules, not any city's terms.

**Next, in recommended order** (revised for the goal, December 11; the owner decides). The owner
started with item 4, more cities, on December 11 (the city trial above):

1. **Decide what the portal-based ranking does where the portal falls short** (table below): cities
   with no public portal or a login-only one (4 CityTech, likely), cities whose portal has no dated
   approvals (Yorba Linda) or starts late (Seal Beach's planning records start August 2024).
2. **A portal-based ranking for the cities already pulled.** Compute both waits per city from the
   portal link and master files with the same rules as the APR ranking (batches, flags, 10 or more,
   still waiting), label it `City portal`, and check it against the APR by parcel. Laguna Beach is the
   only city with both waits today; Yorba Linda has the permit wait only, and Seal Beach too little.
3. **A quarterly refresh.** Re-pull each city's recent months (EnerGov) or parcels (Accela) at one
   request every 8 seconds, rebuild the link and master files, rerun the checks, and record "last
   checked" and "data last changed". A person runs it, or a schedule does; it only reads public
   pages. See [Keeping it current](#keeping-it-current).
4. **More cities, platform by platform:** the 14 other EnerGov and Accela cities first (for each:
   read its terms, confirm a public search, choose and review its type lists, then steps 12 to 14);
   then a fetcher for eTRAKiT (3 cities). Finish step 14 for Laguna Beach and Yorba Linda.
   **Started December 11, 2026** (the city trial): 10 cities looked at so far, 1 works end to end, 3 being
   pulled, the rest on hold or blocked; see `docs/progress.md`.
5. **A stale rule for abandoned records:** approved with no permit, or a permit never issued, after
   some time. It applies to portal records as much as the APR (599 APR projects; old unissued portal
   permits). Needed before step 6. `docs/discoveries.md`, December 8.
6. **Count open applications and rank in tiers** (Phase 3). `sensitivity.py` has a tested
   Kaplan-Meier median for the APR; the portal ranking needs the same.
7. **Team decisions on presentation and questions for the cities** (tables below).
8. **Then** the public site (two tables, a methods page, a dispute page, a change log) and showing it
   to a nonprofit and a city. The December 4, 2026 APR update can come in when the yearly check is
   rerun.

**Decisions waiting on the team:**

| Open item | Where it goes |
|---|---|
| **Cities with no usable portal** (no public search, login-only, or no dated approvals): show the APR figure labelled `APR`, or "unknown"? Today 4 CityTech portals look login-only, 6 "other" and 1 unknown are not checked, and Yorba Linda's portal has no dated approvals. | The portal-based ranking; `README.md` |
| **Which records count as an approval and as a housing permit in each new city?** The type lists so far are the team's choices for 3 cities, reviewed by the checklist; each new city needs its own and a review. | `cities.json`; a planner |
| **Publishing:** only Laguna Beach's rows may be committed. A portal-based ranking would publish city-level figures only (our rule since November 20). Whether each city's terms allow even that is a person's call, city by city (Yorba Linda's prohibit re-using web content without written permission). | `terms_notes` in `cities.json` |
| Abandoned but never closed: 599 APR projects approved with no permit (244 approved more than 36 months before the data end) and old unissued portal permits count as still waiting with no age limit. Add a stale rule like the Pending one (step 4)? Needed before counting open applications. See `docs/discoveries.md`, December 8. | `timelines.durations`; `portal_link.py` |
| Which demo version the pitch leads with: counting ADUs (Yorba Linda 6.6 vs Laguna Beach 8.1 months, about $12.5k per home, 1.9×) or full homes only (7.9 vs 12.4 months, about $32k, 3.4×). | `README.md` "The demo"; the app's "Count ADUs" switch default |
| Westminster and Santa Ana are 91% and 92% ADUs, and their permit waits change most without them (3.1 to 7.7 and 1.0 to 15.2 months). Owner reports both are tough on ADUs (ADUs removing parking); not confirmed. Show the without-ADU figure first for such cities, or rank ADUs apart? The ADU application → permit figure (December 11) is shown, not ranked. See `docs/discoveries.md`, December 8. | The app's ranking; `README.md` |
| May Yorba Linda rows be published? Its city website's terms prohibit re-using or distributing web content without written permission. | `terms_notes` for `yorba_linda` in `cities.json`; until then the rows stay out of git |

**Questions for the cities** (still unknown; draft the message, a person sends it):

| City | Question | Why it matters |
|---|---|---|
| Laguna Beach | Its discretionary approvals in the 2023 to 2025 reports are mostly reported the same day as the application (flagged near-zero). What date does it report? | The ministerial/discretionary figure (rows 6 and 11) |
| Laguna Beach, Anaheim | For ADUs with no planning step, the reported application date equals the permit date. Is the building permit application date recorded anywhere? | The ADU application → permit figure (row 14) |
| San Juan Capistrano | Which date was reported as the approval date in 2018 and 2019? | Row 12 (set aside December 11) |
| Seal Beach | When is a planning case's completion date stamped, and is "Other - Planning Applications" its zoning conformance review? | Rows 20 and 33 (answered by the checklist's source, not the City) |
| Seal Beach | Do the 2 mobile home park records install a new home? | Row 30 |
| Every portal city | Where are JADU building permits filed? | Rows 22 and 28 |
| Yorba Linda | May we publish its portal rows? | Publishing; see above |

**After any rule change:** `python pipeline.py`, `python apr_compare.py --city <city> --pipeline` for
`laguna_beach` and `yorba_linda` (Seal Beach is not rankable), `python sensitivity.py`. A rerun of
`portal_link.py` rewrites `days_waiting_so_far` with today's date; revert that file if no rule
touched it, so commits show only real changes.

**On this machine only, not in git** (a fresh clone will not have them):

- `data/portal/yorba_linda_permits.csv`, `_plans.csv`, `_steps.csv`: 388 permits, 150 planning
  records and their dated histories.
- `data/portal/seal_beach_*.csv`: 9,726 permits, 1,274 planning records, the link and master files.
- `data/portal/cache/`: per-month and per-record caches, so re-runs request nothing twice.
- `data/raw/<city>_tablea2.csv` (Laguna Beach, Yorba Linda): the cities' public APR Table A2 rows
  with un-hashed parcel numbers and addresses, from data.ca.gov. Needed for parcel and address
  lookups and for `apr_compare.py`'s default source.
- `needs-review/`: files set aside for the owner (the December 4 APR pull), with a note on each.

If they are gone: `python apr_compare.py --city yorba_linda --download` fetches the APR rows again,
and the parcel lookup (command in `docs/progress.md`) rebuilds Yorba Linda's permits in about 560
requests and 75 minutes. `python energov.py --city seal_beach --start 2023-01 --end 2026-10` rebuilds
Seal Beach's in about 176 requests and 25 minutes.

**History** (details in `docs/progress.md` and `docs/discoveries.md`):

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

## Goal

**Set by the owner, December 11, 2026:** rank Orange County's 34 jurisdictions on two waits, each
with its own ranking, **updated every quarter from the cities' own permit data, and checked against
the state's APR data**:

1. **Approval wait:** application → entitlement approval.
2. **Permit wait:** entitlement approval → building permit.

This reverses the roles the plan gave the two sources until December 11, when the APR was the base and
the portals checked it. Today's rankings, in the app and below, are still built from the APR; the
portals so far only check them. Moving the ranking onto portal data is the main work ahead (see
[Pick up here](#pick-up-here)).

Everything else (build time, occupancy, a statewide site) is out of scope until both rankings hold up
for Orange County.

## Next steps

The numbered steps of Phases 1 to 3, all done by December 11, 2026 except step 14 (partly done). They
are kept as the record of what was decided and when. **What comes next is in
[Pick up here](#pick-up-here).** The reasons are in [What blocks each ranking](#what-blocks-each-ranking)
and the full sequence is in [Phases](#phases).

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

## Checklist answers (December 2, 2026)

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

### Held rows: questions, answers and decisions (December 8 to 11, 2026)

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

> **Snapshot of November 17, 2026, kept for the record.** Rules changed after it (ADUs counted,
> Pending split, the checklist rules). Today's figures are in [Pick up here](#pick-up-here).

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

Revised December 11, 2026 for the owner's goal (see [Goal](#goal)). Until then the APR was the base.

1. **City permit data is the base.** Each city's portal is pulled every quarter; a portal has an
   applied date on every record and shows what is still waiting, which the APR does not.
2. **The APR checks it.** Each city's portal figures are compared with its APR rows by parcel (as
   `apr_compare.py` and `verification.csv` do today, the other way round). The APR is reported once
   a year (due April 1), so the check updates yearly, not quarterly.
3. **Where a city has no usable portal** (no public search, or no dated approvals), what to show is
   an open decision: the APR figure labelled `APR`, or "unknown". See
   [Pick up here](#pick-up-here).
4. **Never blend sources in one number.** Each ranked row is labeled `APR` or `City portal`. Where a
   city has both, show both and the difference.
5. **A portal number is ranked only when** its type lists have been reviewed by a planner, the city's
   terms of use have been checked by a person, and it has 10 or more records.
6. **Coverage today:** all 34 jurisdictions are inventoried in `cities.json` (step 11), 3 are pulled,
   and our two fetchers cover the platforms of 18 (13 Tyler EnerGov, 5 Accela). Each other system
   (eTRAKiT, CityTech, OpenGov, others) needs its own fetcher, and the 4 CityTech portals look
   login-only.

## Ranking rules

These apply to both rankings.

- **Rank in tiers.** Separate cities only when their intervals do. Choose the exact tier method in
  Phase 3.
- **A minimum of 10 batches or records.** Below that, the city is listed as "not enough data" and is
  never shown as fast.
- **Flagged cities sit outside the ranking.** Flags: a high same-day share, a median near zero, dates
  outside the reporting year, and future dates. Choose the thresholds in Phase 1.
- **Count what is still waiting.** Use a Kaplan-Meier estimate so stalled projects count. Label them
  "no further activity reported", because the APR has no cancellation data. Not built yet:
  `timelines.summarize` uses finished batches only. `sensitivity.py` has a tested Kaplan-Meier median;
  it reorders the approval wait (November 21, 2026, `docs/discoveries.md`).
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
| Does it really change weekly? | Unknown. We have three update dates: October 30, November 6 and December 4, 2026. | `docs/fields.md`; [1] |
| How often do cities report? | Once a year, for the previous calendar year, due April 1. | HCD instructions p. 1 [2] |
| Can old reports change? | Yes. Revised APRs for 2018 through 2024 are accepted. | HCD webinar slide 12 [3] |
| How current is a portal? | Unknown. Records carry a status, but we have not checked how quickly a city updates them. | [6] |
| How often do we update the ranking? | **Every quarter** (owner, December 11, 2026), from the portals. The APR check can only update yearly, after each April 1 report. | [Goal](#goal) |
| What does a quarterly pull cost? | Unknown until measured. Our estimate for Laguna Beach: about 20 requests for three new months (its first pull took about 270 requests for 46 months of plans and permits), at one every 8 seconds; records still open from earlier months may need re-checking on top. Accela cities are looked up by parcel instead. **ASSUMPTION**, an estimate. | `docs/progress.md` |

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

> Written for an APR-based ranking. With the goal set on December 11, 2026 (city permit data as the
> base, updated quarterly), Phase 2 and a quarterly refresh become the core; the order of work is in
> [Pick up here](#pick-up-here).

| Phase | Work | Done when | Status (December 11, 2026) |
|---|---|---|---|
| **1. Fix the APR rankings** | Count applications that have no approval yet. Try to raise the application join rate. Keep Table A's project type field. Add near-zero, out-of-year and future-date flags with thresholds. Add tests. | Both tables above are regenerated with flags and still-waiting counts, and we know how many more cities became rankable. | **Done** (November 17 to December 11, 2026). |
| **2. Portal coverage** | A person lists which of the 34 jurisdictions have a public permit portal and on which system, with a source and date, and checks each one's terms. Add a second Tyler EnerGov city. Make `portal_link.py` use merged sites and limit how far back an entitlement can link. | We know how many unrankable cities a portal could cover, and the scraper works for two cities. | **Mostly done:** all 34 inventoried, two EnerGov cities and one Accela city pulled. Open: step 14, more cities. |
| **3. Ranking method** | Add Kaplan-Meier, tiers and the ministerial split. Have a planner review the metric definitions and the portal type lists. Join portal and APR records by parcel hash for Laguna Beach. | Rankings hold up when the method changes slightly, or the instability is shown. We have a measured APR-versus-portal difference for at least one city. | **In progress:** planner review done; Laguna Beach join done; ministerial split shown as an extra figure. Open: Kaplan-Meier in the ranking, tiers. |
| **4. Orange County site** | Two ranked tables, a methods page, a dispute page and a change log, on a scheduled job. | The site runs unattended for 4 weeks, and one failed validation is caught correctly. | Not started. |
| **5. Validate with users** | Show it to a nonprofit and a city. | A real user says they would use it, and we know the error rate. | Not started. |

## Decisions for the team

| Decision | Recommendation | Why |
|---|---|---|
| Which projects count? | **Decided November 20, 2026:** owner-occupied homes plus every ADU (any tenure), 1-200 units; a "without ADUs" figure beside each number | ADUs add homes. About 4 in 5 OC ADU rows are reported as rentals, so all are kept. `ASSUMPTION`: an ADU and the main house on one parcel are two projects. Switch: `INCLUDE_ADUS` in `stitch.py`, "Count ADUs" in the app. |
| One combined score or two rankings? | Two rankings, side by side | A city can be quick to approve and slow to permit. Laguna Beach is 2.3 months on approval and 12.5 on permits. |
| What counts as "applied" in a portal? | **Decided November 15, 2026:** submittal, marked `ASSUMPTION` | No city definition found. See [Step 2](#step-2-what-applied-means). Where a portal records a submittal-accepted step (Yorba Linda), use that. |
| First or last entitlement? | Last | It matches HCD's "completed entitlement". In the Laguna Beach portal data the first gives 9.9 months against 8.4. |
| How is portal data used? | **Decided December 11, 2026 (owner): it is the base of the ranking, pulled quarterly; the APR checks it.** Until then: a cross-check and gap-filler, labeled, never blended. | See [Goal](#goal). |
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

## Sources

Sources 1 to 4 checked November 7, 2026. Source 6 checked November 10, 2026. Source 7 checked November 15, 2026.

1. [APR dataset, data.ca.gov](https://data.ca.gov/dataset/housing-element-annual-progress-report-apr-data-by-jurisdiction-and-year): frequency, last updated date (November 6, 2026), coverage and self-reporting statement. Rights: "No restrictions on public use". License: "not specified".
2. [HCD APR Instructions](https://www.hcd.ca.gov/sites/default/files/docs/planning-and-community/housing-element-annual-progress-report-instructions.pdf) (PDF dated January 30, 2026): definitions on p. 5, Table A fields 4 and 14, and Table A2 fields 5, 8, 10 and 11. Gov. Code § 65400.
3. [HCD 2025 APR webinar slides](https://www.hcd.ca.gov/sites/default/files/docs/planning-and-community/2025-apr-webinar-slides.pdf) (PDF dated December 30, 2025): timeline on slide 4, revisions on slide 12.
4. [APR Table A2 data dictionary](https://publish.data.ca.gov/dataset/81b0841f-2802-403e-b48e-2ef4b751f77c/resource/354a375a-821d-4d4e-97ab-4d79c2925fce/download/annualprogressreport_tablea2_datadictionary-2.docx) (last updated October 1, 2026): `CO_ISSUE_DT1` and `NO_OTHER_FORMS_OF_READINESS`.
5. Orange County APR figures: computed from `data/sample/oc_tablea.csv` and `oc_tablea2.csv` with `pipeline.build(1, 200)`, using the data downloaded on November 7, 2026.
6. [Laguna Beach Citizen Self Service portal](https://lagunabeachca-energovweb.tylerhost.net/apps/selfservice) (Tyler EnerGov), checked November 10, 2026: public permit and plan search, no login. No `robots.txt` or terms of use found. Figures computed from `data/portal/laguna_beach_master.csv` with `portal_master.py`.
7. [Yorba Linda Accela Citizen Access portal](https://aca-prod.accela.com/YORBALINDA/Cap/CapHome.aspx?module=Building&TabName=Building), checked November 15, 2026: linked from the city's [Building page](https://www.yorbalindaca.gov/186/Building) as the "Accela Citizen Access online portal". Public record search, no login. No `robots.txt` (404). City website [Terms and Conditions](https://www.yorbalindaca.gov/124/Terms-and-Conditions) read the same day: silent on automated access; prohibit re-using, distributing or mirroring the City's web content without written permission. Figures computed from the local, uncommitted `data/portal/yorba_linda_*.csv`.
8. "Planner review checklist: Orange County permit wait rankings", PDF dated December 1, 2026 (Mike
   Brown; answers by CrossBeam). Received by the owner; not in the repo. Its counts come from
   CrossBeam's copy of the portal records, not ours.
9. [HCD APR Instructions, 2026](https://www.hcd.ca.gov/sites/default/files/docs/planning-and-community/housing-element/2026-apr-instructions.pdf),
   read December 2, 2026: Definitions 4 and 8; Table A fields 1, 4, 13 and 14; Table A2 field 5.
10. [HCD APR Frequently Asked Questions](https://www.hcd.ca.gov/sites/default/files/docs/planning-and-community/housing-element/2026-apr-faq.pdf),
   dated November 2026, read December 2, 2026: section E question 1 (entitlement; jurisdictions
   without an entitlement process), Table A questions 11 and 12. The checklist cites a January 2026
   edition; we read the November 2026 one.
11. [Gov. Code § 66317 on Justia](https://law.justia.com/codes/california/code-gov/title-7/division-1/chapter-13/article-2/section-66317/):
   subdivisions (a)(3), (b), (c) and (d) as pasted by the owner from this page on December 11, 2026.
   Our fetches of this page and of the same section on leginfo.legislature.ca.gov were refused (HTTP
   403) the same day, so the code edition and amendment history are not confirmed. (a)(3): approve or
   deny an ADU within 60 days of a completed application when a dwelling already exists on the lot; may
   wait for the decision on a new house filed with it; tolled for an applicant's requested delay;
   deemed approved if not decided in 60 days. (d)(2): appeal decided within 60 business days.
