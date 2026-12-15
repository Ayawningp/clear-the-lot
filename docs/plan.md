# Plan: Orange County approval and permit wait rankings

**Status:** steps 1 to 16 done; the planner checklist's 38 rows decided (December 11, 2026); the city
trial under way on branch `city-trial` (December 12; last updated December 14).
**Goal set December 11:** quarterly rankings from the cities' own permit data, checked against the
APR. See [Pick up here](#pick-up-here). Written November 7, 2026; last updated December 14, 2026.
Finished steps, the checklist answers and the November snapshots moved to `docs/progress.md`, "From
the plan: finished steps and answers", on December 12.

> Prototype, not legal or financial advice. A long wait in this data does not prove the city caused
> it: neither source can separate city delay from applicant delay.

## Pick up here

State on **December 14, 2026**, for whoever opens this next. The hackathon ended on November 7,
2026: there is no deadline, and work continues at the owner's pace.

- **Code:** `main` has everything up to pull request #5. Change `main` only by pull request: work on
  a branch, push it, open a pull request; the owner or a reviewer merges.
- **Work in progress: the city trial** (branch `city-trial`, pushed to GitHub, no pull request yet). Does the code work on
  the 14 other EnerGov and Accela cities? All 14 tried by December 12, 2026: Aliso Viejo works end to
  end; La Habra, Laguna Hills, Laguna Niguel, Lake Forest and Tustin are pulled and their type lists
  chosen (December 12; not reviewed by a planner), but none links enough approvals to rank. On
  December 13 Westminster and Fullerton were pulled and their type lists drafted (both link 10 or
  more permits for some types); Mission Viejo's public portal holds only legacy records to September
  2023; Santa Ana needs a login. On December 14 Huntington Beach's "Residential Combo" was adopted
  for the APR check only, an eTRAKiT fetcher was fixed and San Clemente's full pull started, and a
  fetcher for Garden Grove's own search (`ggpermits.py`, by APR address) started its pull. Brea,
  Anaheim and Costa Mesa are still blocked; Newport Beach's robots.txt disallows Claude. Where it
  stopped, the next steps and the decisions waiting: `docs/progress.md`, "Where the city trial
  stands".
- **Tests:** 103 passed on December 11; the quick suite 115 passed on December 14. The full suite takes about 3 to 4 minutes because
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
   **Started December 11, 2026** (the city trial): all 14 tried; 6 run end to end (none rankable
   from the portal yet), 8 blocked; see `docs/progress.md`, "Where the city trial stands".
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
| **Publishing:** only Laguna Beach's rows may be committed. A portal-based ranking would publish city-level figures only (our rule since November 20). Whether each city's terms allow even that is a person's call, city by city (Yorba Linda's prohibit re-using web content without written permission). **Owner, December 13, 2026:** pull no-login portals despite written-permission wording and accept the risk; see `docs/background.md`, "Pulling public permit portals: the legal footing". **Decided December 14, 2026 (owner):** publish city-level figures (medians, counts) for every pulled city; record-level rows stay private (out of git) everywhere except Laguna Beach. | `terms_notes` in `cities.json` |
| Abandoned but never closed: 599 APR projects approved with no permit (244 approved more than 36 months before the data end) and old unissued portal permits count as still waiting with no age limit. Add a stale rule like the Pending one (step 4)? Needed before counting open applications. See `docs/discoveries.md`, December 8. | `timelines.durations`; `portal_link.py` |
| Which demo version the pitch leads with: counting ADUs (Yorba Linda 6.6 vs Laguna Beach 8.1 months, about $12.5k per home, 1.9×) or full homes only (7.9 vs 12.4 months, about $32k, 3.4×). | `README.md` "The demo"; the app's "Count ADUs" switch default |
| Westminster and Santa Ana are 91% and 92% ADUs, and their permit waits change most without them (3.1 to 7.7 and 1.0 to 15.2 months). Owner reports both are tough on ADUs (ADUs removing parking); not confirmed. Show the without-ADU figure first for such cities, or rank ADUs apart? The ADU application → permit figure (December 11) is shown, not ranked. See `docs/discoveries.md`, December 8. | The app's ranking; `README.md` |
| Is it a "worst cities" list? Recommendation: Lead with the waits, and also show the fastest cities. Cities are more likely to engage, and it shows what's achievable. | A team decision |
| Who owns the definitions? Recommendation: Name one person, and have a planner review. Someone has to keep these judgment calls current. | A team decision |
| ~~May Yorba Linda rows be published?~~ **Decided December 14, 2026 (owner):** no; its rows stay private, and only its city-level figures are published (see Publishing above). | `terms_notes` for `yorba_linda` in `cities.json` |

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

**Files on this machine only** (not in git; a fresh clone will not have them): listed, with how to
rebuild each, in `README.md`, "Files on this machine only".

**History:** what was done and when is in `docs/progress.md` (dated entries, and "From the plan" for
the step-by-step record); what it taught us is in `docs/discoveries.md`.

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

## Finished steps

Steps 1 to 16 (Phases 1 to 3) were done between November 10 and December 11, 2026, except step 14.
The table of what each found, the planner checklist's answers (38 rows, all decided by December 11)
and the write-ups of steps 1, 2 and 10 are in `docs/progress.md`, "From the plan: finished steps and
answers".

**Step 14, still open:** record what each portal holds in `cities.json` (record families kept current,
earliest year held, whether it has approval dates). Filled for Seal Beach (`earliest_records`); finish
it for Laguna Beach and Yorba Linda from the step 13 checks, and for each city the trial adds. For each
new portal city: read its terms, confirm a public search, then steps 12 to 14 (in `docs/progress.md`).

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
city means by those dates is unknown. We treat "applied" as submittal (`docs/progress.md`, "Step 2: what applied means").

**Which projects count.** The two sources do not cover the same projects today:

| | APR | Portal (Laguna Beach) |
|---|---|---|
| Included | Owner-occupied, plus all ADUs (from November 20, 2026), 1 to 200 units | New single-family, ADU and new mixed-use permits; all approved entitlement plans |
| Tenure known | Yes | No |
| ADUs | Included from November 20, 2026 (excluded before); "without ADUs" shown beside | Included |

**Decided November 20, 2026:** owner-occupied homes plus every ADU (any tenure), 1 to 200 units, with a
"without ADUs" figure beside each number (`INCLUDE_ADUS` in `stitch.py`).

## What still limits the rankings

The open items from the November 17 list (the full list, with what was fixed, is in
`docs/progress.md`, "What blocked each ranking"):

- **Few APR applications join.** Only 7.4% of stitched projects at 1 to 200 units have an
  application date full homes only, 35.6% counting ADUs (December 11). This is the main reason most
  jurisdictions cannot be ranked on the approval wait. Portal data, which has an applied date on
  every record, is the way round it.
- **Dates out of order.** Batches whose approval date comes before the application date are left out
  (Laguna Beach 19 and Costa Mesa 12 on November 17).
- **Many projects are still waiting.** A median of finished projects is biased short (Costa Mesa had
  more batches waiting than finished). Counting open applications is next step 6.
- **The APR can be 15 months old.** A permit issued in January 2026 may not appear until the report
  due April 1, 2027.
- **The APR is self-reported and not verified by HCD** [1].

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
6. **Coverage today:** all 34 jurisdictions are inventoried in `cities.json` (step 11). 3 are pulled
   on `main`, and 6 more on the `city-trial` branch (December 12); our two fetchers cover the platforms
   of 18 (13 Tyler EnerGov, 5 Accela). Each other system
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
