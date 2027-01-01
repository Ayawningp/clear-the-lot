# Delay Receipt

> For a nonprofit project manager choosing between two Orange County cities: shows how long each city's approvals really take, from the state's own records, and what that waiting adds to the funding gap per home.

**Team:** <!-- TODO: team name -->
**Members:** Ashton Peng (builder) · toshi (data pipeline) · <!-- TODO: presenter and other members -->
**Lane:** 2 Clear it
**Built at:** Claude Impact Lab: UCI × SoCal Affordable Housing, November 7, 2026. The hackathon is over; the project is still being improved.

> Prototype, not legal or financial advice.

**Goal** (owner, December 11, 2026): rank Orange County's 34 jurisdictions on the approval wait and the permit wait, **updated every quarter from the cities' own permit data, and checked against the state's APR data**. Today the app's figures still come from the APR, with three city portals as the check; moving the ranking onto portal data is the main work ahead ([docs/plan.md](docs/plan.md), "Pick up here").

## The real user

A nonprofit project manager with a small affordable *ownership* project that could go in one of two Orange County cities (event scenario C02, a made-up user). Nobody can give them a realistic approval timeline, and the cost of delay shows up later as a fundraising emergency. The family's purchase price is fixed, so every extra month of waiting lands directly on the funding gap.

**Before:** they choose a city on reputation and anecdotes.
**After:** a side-by-side receipt for each city. It shows the median months per approval stage (with sample size and uncertainty), the dollar cost of that waiting per home, and how much the waiting multiplies the funding gap.

**The demo:** Yorba Linda against Laguna Beach, APR data through 2025. The app's "Count ADUs" switch (on by default since the team decided ADUs count, November 20, 2026) gives two versions. Dollar figures are **ASSUMPTION**; the months are real.

| | Count ADUs (default) | Full homes only |
|---|---|---|
| Approval → building permit, Yorba Linda | **6.6 months** (118 batches) | **7.9 months** (19) |
| Approval → building permit, Laguna Beach | **8.1 months** (152) | **12.4 months** (46) |
| Complete application → approval | both flagged near-zero (ADU approvals are mostly reported same-day) | 2.7 and 2.3 months |
| Waiting cost of choosing Laguna Beach, 6 homes | about **$12.5k per home**, gap 1.9× | about **$32k per home**, gap 3.4× |

Figures as of December 11, 2026. Counting ADUs, the permit waits moved by 0.1 month on December 11, when same-day ADU rows were recoded as "no approval step" (planner checklist row 14).

> **Open for the team:** which version the pitch leads with.

> **How the figures were checked (November 17 and 20, 2026).** Both cities' permit waits were checked against each city's own permit portal (`data/portal/verification.csv`). Counting ADUs: Laguna Beach 92 of 182 permits found, 64 with the same date, 8.0 months on APR dates and 8.6 with the city's; Yorba Linda 89 of 131 found, 77 with the same date, 6.5 and 6.9. Full homes only: Laguna Beach 44 of 54 permits found, 38 with the same date; 12.5 months on APR dates, 12.9 on the city's. Yorba Linda: 16 of 20 found, 14 with the same date; 7.9 months as ranked, 8.8 on the found permits (APR dates) and 11.7 (city dates). Yorba Linda's figure was 5.2 months until the same-day report flag (plan step 15) dropped 11 rows from its 2020 report that gave approval, permit and occupancy on the same day. **The team decided on November 17, 2026 to keep Yorba Linda as the demo's fast city.** The full comparison (November 17, 2026) is summarized in `docs/progress.md` ("Yorba Linda vs Laguna Beach, exploratory analysis"); `python eda.py` prints current figures.

Why it matters: in the event's worked example, a 10-month slip raised total cost about 18% ($454k → $535k) but grew the gap about **7x** (about $13.6k → about $95k). Figures from the event's synthetic example deal. **ASSUMPTION.**

## What we built

A Streamlit app with four tabs, running on real state data for every Orange County city:

| Tab | What it shows |
|---|---|
| **Timelines** | For each city and approval stage: median months, 90% confidence interval, number of approvals, sample-size label, projects still waiting, and applications whose status is unknown. With ADUs counted, a "Without ADUs" column sits beside each median. Overall project count, match rate and data date. |
| **Receipt** | An itemized receipt for the slower of your two cities, priced against the faster one's schedule (e.g. "Approval to building permit: 4.5 months longer × $8,100"), with the gap multiplier as the headline (Laguna Beach vs Yorba Linda: 1.9× counting ADUs, 3.4× full homes only). Shown per home and per project. Assumptions are editable in the sidebar. |
| **Compare** | Two cities side by side (Yorba Linda vs Laguna Beach: about $12k per home in waiting costs counting ADUs, about $32k full homes only; **ASSUMPTION** dollar inputs), plus a Claude-written board memo. |
| **Limitations** | What the data can't tell you, what is real versus assumed, data dates, and links to sources. |

**Demo video:** <!-- TODO: link, or "uploaded on the hub" -->
**Live demo:** <!-- TODO: link, optional -->

### How it works

**1. Extracting the data.** The team downloaded the full statewide APR Table A and A2 files from data.ca.gov once (November 7, 2026). `extract.py` keeps only Orange County rows and the columns we use. Before anything is committed, APNs and street addresses are replaced by codes used only to match rows, and project names, notes, geocoded addresses and city permit numbers are dropped. **The codes are not anonymous** (see [Data and privacy](#data-and-privacy) below). The app never calls the API. Since December 8, 2026 the Table A sample also keeps `PROJECT_TYPE` (ministerial or discretionary, HCD Table A field 14), which Orange County cities filled in only from their 2023 reports on; blank means not reported. It was added through the data.ca.gov API because the full download was no longer on hand. The dataset was updated on data.ca.gov on December 4, 2026; our Table A2 sample stays at the November 7 version (the update added one duplicate Orange County row; see `docs/fields.md`).

**2. Stitching yearly reports into projects.** Each yearly APR report only includes the dates that happened in that reporting year. A project approved in 2021, permitted in 2023 and finished in 2025 appears in three different reports. `clean.py` and `stitch.py` combine those rows into one project:

1. **Clean:** reduce APNs to digits only; uppercase addresses and standardize suffixes; parse dates.
2. **Filter first:** owner-tenure homes, plus every ADU whatever its tenure (team decision, November 20, 2026: ADUs add homes). ADU rows are stitched apart from other rows, so an ADU and the main house on one parcel are two projects (`ASSUMPTION`). Other rentals never enter.
3. **Match, within a city, in order:** same APN → prior APN to current APN → same normalized address (only when a row has no APN). The rule used is stored in `match_method`.
4. **One date per stage:** if rows disagree on a stage's date, we keep the earliest and set a `conflict` flag. One APN often carries several permits (one per home), so most conflicts are phased permits, not bad data.
5. **Order check:** a later stage dated before an earlier one is flagged and excluded. Durations are never negative.

**Result, with ADUs (November 20, 2026):** 53,578 Orange County A2 rows → 48,571 rows → **21,150 projects**, 33.7% linked across two or more years. **Full homes only, as first built:** 53,578 Orange County A2 rows → 33,160 ownership, non-ADU rows → **11,871 projects**. **28.6%** of them (3,394) were linked across two or more reporting years: 4,032 by APN, 5 by prior APN and 986 by address; 6,848 are single rows. The app's default 1–200 unit filter shows 11,832 projects and a 28% match rate.

**3. Timeline statistics** (`timelines.py`).

- Months for each stage: complete application → entitlement, entitlement → building permit, building permit → occupancy, and entitlement → occupancy end to end.
- **What the two ranked waits measure** (planner checklist rows 1 and 2, December 8, 2026; shown in the app and listed in the board memo's limitations):
  - **Approval wait** starts when the city found the application *complete*, not when it was first filed. HCD's [APR Instructions, 2026](https://www.hcd.ca.gov/sites/default/files/docs/planning-and-community/housing-element/2026-apr-instructions.pdf), Definition 4: "'Application submitted' means an application submittal that has been determined complete by the jurisdiction" (read December 2, 2026). Time before completeness is not counted. The portal approval wait (`apr_compare.py`) still starts at submittal (an `ASSUMPTION`, plan step 2): no portal file has a completeness date, so checklist row 5 was closed as not possible (December 11, 2026).
  - **Permit wait** ends when the building permit is issued. The APR has no building-permit application date, so the wait includes the applicant's time preparing construction plans as well as the city's review of them.
- **Approval batches, not parcels:** parcels in one city that share the same stage start date count once, so a 300-lot subdivision is one data point, not 300. In the permit wait, tract lots permitted on the same day also count once when they share a parent parcel, even if they were approved on different days (planner checklist row 9, December 8, 2026; **ASSUMPTION** that a shared parent parcel marks one tract, since parcel numbers are hashed). It changes no figure in today's data.
- **Laguna Beach zoning plan checks (ZPCs)** (planner checklist rows 23 and 27, December 11, 2026): in the portal check, a ZPC counts as the approval when no discretionary case (Design Review, coastal development permit, variance, use permit; not exemptions or waivers) is filed on the parcel within **365 days** after it (**ASSUMPTION**: the window is the team's choice), and as the start of that case's approval wait otherwise. It changes the portal figures only (Laguna's portal approval → permit median 9.9 → 8.4 months), not the APR rankings.
- **ADUs with no approval step, application to building permit** (checklist row 14, December 11, 2026): an extra table in the app, not the ranking. Gov. Code § 66317(a)(3)'s 60 days is shown as a reference, not a pass/fail line (text as given on Justia; edition not confirmed). Anaheim and Laguna Beach are flagged near-zero: their ADU application date is the permit date.
- **Ministerial and discretionary apart** (planner checklist rows 6 and 11, December 11, 2026): an extra table in the app, not the ranking, from Table A field 14 (`PROJECT_TYPE`), which the reports fill only from 2023. Few discretionary projects are reported (238 of about 22,700), so most cities show "unknown" for them.
- **Yorba Linda's portal check counts ADUs and houses together** (checklist row 35, December 11, 2026): the type checked may hold both, and splitting them would need record descriptions, which are never saved. The ranking uses the APR, which separates ADUs.
- **Median with a 90% bootstrap confidence interval** for each city and stage.
- **Sample-size labels:**

| Approval batches | Label | Median shown? |
|---|---|---|
| < 10 | Insufficient evidence | No |
| 10–19 | Preliminary | Yes, labeled |
| 20–29 | Moderate | Yes |
| 30+ | More reliable | Yes |

- **Still waiting:** projects that reached a stage but have no next-stage date by the end of 2025. These are labeled "no further activity reported," because the APR doesn't record cancellations. A median over finished projects alone is biased short, since the slowest projects drop out of it.
- **Same-day dates:** some cities report the same date for two stages. Stages where most dates are same-day are flagged ⚠ and left out of receipts.

**4. Receipt math** (`receipt.py`). The receipt charges only the months the slower city takes **beyond the faster city's schedule**, step by step, using only steps where both cities have 10+ approval batches. G0 is the gap on the faster city's schedule. A step where the slower city is quicker shows as a negative line. Permit → occupancy is mostly construction time, so it is off by default. (`receipt.py` can also price a city against the countywide median; `timelines.pooled_baseline` computes it.)

| Symbol | Meaning | Default |
|---|---|---|
| `c` | Monthly carrying cost per home once the construction loan is drawn | $8.1k **ASSUMPTION** |
| `c0` | Monthly carrying cost per home before the loan is drawn | $8.1k (same as `c` until the user enters their own) **ASSUMPTION** |
| `G0` | Gap per home on the faster city's schedule | $13.6k **ASSUMPTION** |
| `units` | Homes in the project | 6 (user input) |

```
delay cost        = Σ over stages ((months_s − typical_s) × c_s),   c_s ∈ {c0, c}
gap after delay   = G0 + delay cost
gap multiplier    = (G0 + delay cost) / G0
city difference   = (months_B − months_A) × c        (per home)
```

How the defaults were derived: the worked example ends with a $95k gap after a 10-month slip that grew it about 7x. That puts the gap before the slip at about $95k / 7 ≈ $13.6k, and the slip's added cost at about $81.4k, or about $8.1k per month. "About 7x" is rounded, so these are uncertain.

## How Claude is used

- **Building it:** Claude helped write the build spec, the pipeline, the tests and the Streamlit screens. The offline tests were written first and define "working."
- **Inside the tool:** on the Compare tab, Claude (`claude-sonnet-5-5`) writes a one-page board memo comparing the two cities. It works only from a JSON object of numbers the pipeline computed: medians, intervals, counts, labels, still-waiting counts, match rate, receipt figures, the assumptions used, and the limitations. The prompt forbids any number not in the input, requires "unknown" for missing fields, and requires every assumption to be named as one.
- **What a person checks:** a guard compares every number in the memo against the input. If any number fails, the app shows "Number check FAILED" and lists the numbers. If the API call fails, the app says so and shows a backup memo instead.

## Try it

Runs offline from the committed Orange County sample (about 7 MB). You need Python and git (tested with Python 3.14). No API key is needed, except to generate a new memo.

```bash
git clone https://github.com/Ayawningp/clear-the-lot.git
cd clear-the-lot
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # optional: add your own ANTHROPIC_API_KEY to generate memos
python -m pytest -q           # offline tests
python pipeline.py            # optional: print match rates and counts per city
streamlit run app.py
```

Environment variables: `ANTHROPIC_API_KEY` (optional, memo only). It goes in your local `.env`, which git ignores. No keys are in this repo.

To rebuild the sample from scratch, download the full Table A and A2 CSVs from data.ca.gov into `data/raw/tablea.csv` and `data/raw/tablea2.csv` (git-ignored, too big for GitHub) and run `python extract.py`. Without the full files, `python extract.py --from-api` fetches only Orange County's rows and kept columns through the documented data.ca.gov API (about 14 requests, 8 seconds apart). Either way the result reflects the dataset as it is today, so compare it with the committed sample before committing (`git diff --stat data/sample`).

Test output (Python 3.14.10, Windows, fresh install, December 13, 2026):

```
$ python -m pytest -q
103 passed
```

The tests cover ADUs counted and kept apart from the main house, the three-way Pending split, portal fetchers and inventory guards, cross-year and prior-APN linking, cities not linking to each other, address fallback, conflicting dates, out-of-order stages, sample-size labels, still-waiting counts, approval batches, tract permits joined by parent parcel, old dates dropped, renter/ADU exclusion, the receipt math against the worked example, the baseline, ASSUMPTION tags on every dollar figure, the memo number guard (with a mocked Claude client, no network), and the sensitivity check's rule switches and Kaplan-Meier median.

### Files

```
extract.py        statewide APR downloads → OC sample, with addresses and APNs hashed
clean.py          normalize APNs, addresses, dates
stitch.py         one row per project with stage dates, match_method, conflict and order flags;
                  pending applications with no approval yet
timelines.py      approval batches, medians, 90% bootstrap CIs, labels, still-waiting,
                  reporting flags, baseline
receipt.py        delay cost vs a baseline schedule, gap, multiplier, ASSUMPTION tags
memo.py           Claude board memo + number guard + backup fallback
pipeline.py       end to end: sample → projects → per-city summaries
app.py            Streamlit: Timelines, Receipt, Compare, Limitations
lookup.py         one command for any portal city: parcel lookup from APR rows, or recent months
energov.py        Tyler EnerGov portal fetcher (Laguna Beach, Seal Beach): month and parcel modes
accela.py         Accela Citizen Access fetcher (Yorba Linda): date, parcel and address modes
etrakit.py        CentralSquare eTRAKiT fetcher (San Clemente): planning by date or number year, permits by number
ggpermits.py      Garden Grove's own permit search, looked up by APR address
portal_link.py    portal approvals linked to housing permits by site, with a look-back limit
portal_master.py  one file per city: every housing record grouped by site
city_waits.py     city-level waits from those files, overall and by housing type (counts and medians, never a record)
public_download.py the public download: waits by city and the state's permit records, allow-listed columns only
apr_compare.py    APR dates checked against a city's own portal (--pipeline: the ranked wait)
eda.py            Yorba Linda vs Laguna Beach exploratory analysis, outliers
eda_portals.py    every pulled portal city against the APR: counts, medians, matched dates, outliers
sensitivity.py    reruns the rankings with one checklist rule off at a time and compares the city order
sensitivity_check.ipynb  the same check (imports sensitivity.py) with its gates, results and notes; last run December 11, 2026
pending_check.py  APR Pending applications checked against the portals (checklist row 16)
same_day_check.py APR same-day rows checked against the portals (checklist row 14)
tests/            offline tests with hand-made fixtures (quick suite: 125, December 16, 2026)
data/sample/      OC rows from APR Tables A and A2 (hashed, committed)
data/portal/cities.json   every OC jurisdiction's permit portal, terms notes and type lists
data/portal/verification.csv   APR vs portal checks per city (aggregates only)
data/portal/pending_check.csv  Pending label vs portal outcome per city (aggregates only)
data/portal/same_day_check.csv same-day rows vs portal dates per city (aggregates only)
docs/fields.md    exact APR field names and how the data is shaped
.env.example      ANTHROPIC_API_KEY= (name only)
```

## Sources and assumptions

| Item | Source or assumption | Date checked |
|---|---|---|
| APR Table A2: per-project entitlement, permit and occupancy dates; APN; address; unit type; tenure; unit counts | [data.ca.gov](https://data.ca.gov/dataset/housing-element-annual-progress-report-apr-data-by-jurisdiction-and-year), resource `fe505d9b-8c36-42ba-ba30-08bc4f34e022`, 927,011 rows statewide, 53,578 in Orange County, reporting years 2018–2025 | Downloaded Nov 7, 2026 |
| APR Table A: per-application submitted date, outcome, SB 35 flag | [data.ca.gov](https://data.ca.gov/dataset/housing-element-annual-progress-report-apr-data-by-jurisdiction-and-year), resource `c78b769d-cc02-4050-91ef-79ded665b5a8`, 358,228 rows statewide, 14,348 in Orange County | Downloaded Nov 7, 2026 |
| Dates appear only in the reporting year they happen | [HCD APR instructions](https://www.hcd.ca.gov/sites/default/files/docs/planning-and-community/housing-element-annual-progress-report-instructions.pdf) | Nov 7, 2026 |
| Exact field names | [docs/fields.md](docs/fields.md) | Nov 7, 2026 |
| Gap at a typical pace `G0` ≈ $13.6k per home | ASSUMPTION, derived from the event's synthetic example deal ([`synthetic-example-deal.json`](https://github.com/travcjohnson/claude-impact-lab-uci/blob/main/lanes/3-fund-it/data/synthetic-example-deal.json) in the event repo) | Nov 7, 2026 |
| Carrying cost `c` ≈ $8.1k per home per month | ASSUMPTION, derived from the same synthetic deal | Nov 7, 2026 |
| Pre-loan carrying cost `c0` | ASSUMPTION, no source; defaults to `c` | n/a |

Every number we made up is labelled ASSUMPTION here and in the tool.

**Cities:** all 34 Orange County jurisdictions, including unincorporated Orange County. Many have too few ownership projects for a median; the app says "Insufficient evidence" for those.
**Demo pair:** Yorba Linda and Laguna Beach, picked because both have 20+ approval batches for application → entitlement and entitlement → building permit (full homes only; counting ADUs, both approval waits are flagged near-zero), and both have a public permit portal to check against.

### Rules applied to the APR data

Each was a team decision or a planner checklist row; thresholds are `ASSUMPTION`s.

- **Same-day report flag (November 17, 2026, plan step 15):** a city's report year is flagged when at least 5 of its rows that carry two stage dates give two stages on the same day, and they are at least 25% of those rows (**ASSUMPTION**). Only those rows are dropped, before stitching; the rest of the city's data stays. It flags 9 Orange County reports (Fullerton 2021, 2022, 2024, 2025; Yorba Linda 2020; Garden Grove 2023; Anaheim 2025; San Juan Capistrano 2018; Fountain Valley 2019) and drops 192 rows. That count predates ADUs: with ADUs counted (since November 20) it flags 22 reports. Since December 11, 2026 (checklist row 14) an ADU row whose approval and permit share a date is recoded as "no approval step" (its approval date is blanked, in every city: 3,195 rows) instead of dropped, so the rule drops 248 rows. Reports are still flagged on the rows as reported (**ASSUMPTION** that same-day ADU dates mean no approval step, per HCD's APR FAQ section E question 1; not confirmed with any city).
- **Reporting flags and still-waiting counts (November 17, 2026):** a city-stage is flagged, and left out of the ranking, when half or more of its finished batches are same-day, its median is under 1 month, or 5% or more of its projects carry a date after the report year that listed it or after the data pull. All three thresholds are **ASSUMPTION**s set by the team. The app uses the same flags. Pending applications with no approval yet count as still waiting on the approval wait; since November 20, 2026 only recent ones do (see "Where it gets things wrong"). Placentia's permit wait is newly flagged for dates after the report year.
- **Old dates dropped (December 8, 2026, planner checklist row 13):** a wait whose start date is more than 10 years before the first report that listed the project is dropped and counted (`old_dates` in the summary; **ASSUMPTION**: 10 years). It drops 11 San Juan Capistrano homes in its 2021 report with approvals dated 1961 or 2002 (permit waits of about 19 and 60 years) and one 2002 approval in Laguna Beach (8.0 months unchanged, 156 to 155 batches). No ranking changes. Whether those dates are the original tract approvals is unknown.
- **ADUs filed with a new house (December 8, 2026, planner checklist row 7):** an ADU that shares its parcel and an application or approval date with a house is flagged (`adu_with_house`; 50 ADUs), not dropped. Their permit wait is 11.7 months (7 finished) against 3.9 for other ADUs: the city may hold the ADU until it decides the house (Gov. Code § 66317 per the checklist, unverified).
- **Dates after the report year dropped (December 8, 2026, planner checklist row 13):** a wait whose start or end date falls after the year of the report that listed it is now dropped from the median, not only counted toward the flag (`late_dates` in the summary). The 5% flag is unchanged. 507 waits dropped (110 without ADUs), mostly building permit → occupancy in Fullerton (202). No city enters or leaves a ranking. Placentia and San Clemente now tie for 2nd on the approval wait (1.53 months each; Placentia was 1.54). Laguna Beach's demo permit wait stays 8.0 months (155 batches); full homes only it is 12.4 (46), was 12.5 (48).
- **Planner review (plan step 9, done December 11, 2026):** a [checklist of 38 judgment calls](https://claude.ai/artifact/CtELtj8W7r7uzwwZ6QtgvY) (the two waits, which projects count, data-quality rules, linking, each portal city's type lists) came back on December 1, 2026 with CrossBeam's answers. On December 2 the team adopted 23 rows, held 13 for reasons given in `docs/discoveries.md`, and left 2 for a City (see `docs/progress.md`, "Archive: finished plan steps and checklist answers"). By December 8, 2026 every adopted row was coded or checked except row 35 (Expired permits, tract batching, old and late dates, wait labels, ADUs filed with a house, same-kind portal contradictions); the rankings held. The held rows await the owner's decisions, with recommendations (all adopted December 11; `docs/progress.md`, "Decisions made"), and answers on rows 12, 20, 29 and 33 came back on December 11, 2026 (from the checklist's source, not the cities; checked against our data where possible, see `docs/discoveries.md`). One matters for the figures: **San Juan Capistrano's APR approval dates are mostly not entitlements** (per-permit dates in 2018–19, placeholder dates in 2020–21, blank since 2022), so its 0.5-month permit wait is not a real wait. **Since December 11, 2026 (owner's decision, row 12) none of San Juan Capistrano's APR approval dates is used:** its approval wait, permit wait and approval → move-in show "unknown" with the flag "approval dates not entitlements". It was unranked before too, so no ranking changed. Rules not yet confirmed remain **ASSUMPTION**s in the figures shown. A sensitivity check (November 21, 2026, `python sensitivity.py`) shows which ones can move cities: the same-day rule (row 14) and stale Pending (row 16); results are in the checklist.

## What is real and what is mocked

| Part | Status |
|---|---|
| Stage dates, approval counts, still-waiting counts, match rate | **real**, from APR Tables A and A2 |
| Medians, 90% intervals, sample-size labels, countywide baseline | working, tested, on real data |
| Receipt math and gap multiplier | working, tested; dollar inputs are ASSUMPTION |
| Carrying cost and baseline gap | **assumed** (from the event's synthetic deal) |
| Claude board memo and number guard | guard working and tested offline; a live memo needs an API key |
| Backup memo shown if the API fails | not saved yet (`data/sample/memo_backup.md`) <!-- TODO: save one good memo --> |
| Streamlined (SB 35) vs regular split | not possible: only 2 ownership projects carry an SB 35 flag |

## Where it gets things wrong

- **Only about a third of projects link across years** (33.7% counting ADUs, 28.4% full homes only). The rest are single rows, so many projects only ever show one stage. Medians come from the projects that did link, which may not be typical.
- The data **can't separate city-caused delay from developer-caused delay.**
- **"Pending" may only mean no one updated the record.** A Pending application filed longer ago than 9 in 10 finished approvals took (19.0 months full homes, 9.5 ADUs; `ASSUMPTION`), or that the city's portal shows as approved or permitted (a housing record of the same kind, since December 8), is counted as "status unknown", not still waiting. With ADUs, December 8, 2026: 721 waiting, 958 status unknown, 1 contradicted by the Laguna Beach portal (November 20: 744, 932 and 4).
- Project complexity is only partly controlled (owner tenure except ADUs, ADUs shown with and without, unit-count range). Approval batches are a proxy for a project, not an exact one.
- The APR has **no cancellation data**, so stalled projects are reported as "no further activity reported," not as cancelled.
- Only projects whose earlier stage was reported in 2018 or later can be timed, which leaves out some of the longest timelines.
- Some cities report the same date for two stages; those stages are flagged and left out of receipts.
- **Anaheim's permit wait is not like for like.** The same-day rule drops all 1,856 of its ADU rows, so its ranked 15.8 months (the slowest) comes from non-ADU homes only, while other cities' figures include ADUs. Kept, it is 0 months and flagged. Since December 11, 2026 (checklist row 14) every city's same-day ADU rows count as "no approval step" and leave the permit wait, so this is now like for like.
- **Medians count finished applications only.** Counting open ones (Kaplan-Meier, tested in `sensitivity.py`, not in the app) reorders the approval wait; how much depends on whether old Pending records are real.
- Cities with fewer than 10 approval batches show "Insufficient evidence" instead of a median. That is unknown, not fast. Huntington Beach is one of them.
- A step where the slower city is quicker counts as a **negative** line (full homes only, Laguna Beach is 0.4 months faster than Yorba Linda from application to approval), which partly offsets its longer permit step.
- All dollar figures come from **one synthetic deal**. Don't use them for a real budget.

## Next steps

The full list, in recommended order, is "Pick up here" at the top of [docs/plan.md](docs/plan.md).
In short (December 11, 2026, for the quarterly, portal-based goal):

- **Decide** what to show where a city's portal falls short: no public search, a login-only portal,
  or no dated approvals (the APR figure, labelled, or "unknown").
- **Build** a portal-based ranking for the three cities already pulled, checked against the APR by
  parcel, and a quarterly refresh that re-pulls recent records at one request every 8 seconds.
- **Add cities**, platform by platform (the city trial, under way since December 11, 2026 on branch
  `city-trial`): status by city in `docs/progress.md`, "Where the city trial stands".
- **Then** a stale rule for abandoned records, counting open applications (Kaplan-Meier), tiers, the
  public site, and showing it to a nonprofit and a city.
- **Use it today:** a nonprofit could use the Timelines tab as-is to set expectations with its board,
  replacing the synthetic dollar inputs with its own carrying cost and gap.

## City permit portals (checks the APR; not part of the app's numbers yet)

`energov.py` pulls plan (entitlement) and permit records from a city's public Tyler EnerGov Citizen Self Service search, one month at a time, and `portal_link.py` links entitlement approvals to housing building permits on the same parcel. Cities are configured in `data/portal/cities.json`.

- **Source:** Laguna Beach public portal, <https://lagunabeachca-energovweb.tylerhost.net/apps/selfservice>, checked November 10, 2026. No login, no `robots.txt`, no terms on the portal. The link was confirmed from the city's website in a browser and the city's [legal notices](https://www.lagunabeachcity.net/government/departments/city-attorney/legal-website-notices) read on November 20, 2026: they say nothing against automated access or re-use.
- **Our rules for every city** (team decision, November 20, 2026; not any city's terms): credit the city as the source; no server overload (one request every 8 seconds, 10 since December 11, 2026; cache; stop on any block); no logos, seals, proprietary map software or personal records. No city's rows are committed (owner decision, December 31, 2026): every pulled record stays on the machine that pulled it, and only city-level figures are committed. The commands below need your own pull first (`energov.py`).
- **Pulled:** records applied January 2023 to October 2026: 9,825 plans and 9,483 permits, in about 270 requests. At one request every 4 seconds the portal reset the connection after about 50 requests; at one every 8 seconds the rest completed.
- **Run:** `python energov.py --city laguna_beach --start 2023-01 --end 2026-10 --list-types`, then `python portal_link.py --city laguna_beach`. Finished months are cached, so re-runs do not re-request them.
- **Master file:** `python portal_master.py --city laguna_beach` merges plans and permits into `data/portal/laguna_beach_master.csv`, one timeline per site, housing records only (1,119 records at 453 sites; new-home and ADU permits plus entitlement plans at those sites). ASSUMPTION: a site is every address and parcel that any record connects; a few large merged sites may be wrong. Full write-up in `docs/progress.md`.
- **ASSUMPTION:** which plan types count as entitlements, which statuses count as approved, and which permit types count as housing are the team's choices from the portal's type names, not city or HCD definitions (see `assumption_note` in `cities.json`). The entitlement date is the plan record's `completed` date; what the city means by it is unknown. Nothing in the search results says which entitlement belongs to which permit, so the link is by parcel and can pick up an unrelated approval.
- **Where it gets things wrong:** 168 of 493 housing permits in the current link file (`data/portal/laguna_beach_ent_to_permit.csv`, rerun December 11, 2026 with zoning plan checks counted; 220 before, 236 of 452 in the first pull) found no entitlement (cause unknown: possibly approved before 2023, ministerial, or a parcel mismatch). Medians cover only permits already issued, so they are biased short. Not comparable to the APR numbers without review.
- **Expired permits (December 2, 2026, checklist rows 26, 34, 38):** an Expired permit that was issued keeps its issue date and counts; one never issued is dead (`permit_dead_unless_issued_statuses` in `cities.json`). No figure changed: Laguna Beach's 4 Expired housing permits were already counted, Seal Beach has none, and Yorba Linda's 2 issued ones change no match.
- **Privacy:** parcel numbers and addresses are turned into codes the same way as the APR sample. The codes can be reversed, so treat the rows as if they held addresses: they are git-ignored. Permit numbers, project names and descriptions are never saved.
- **Portal contradictions need the same kind of home (December 8, 2026, row 17):** a Pending application counts as contradicted by the portal only for an issued housing permit or approved housing planning case of the same kind (ADU or not; ADU types recognised by name, **ASSUMPTION**). A Design Review alone no longer counts, since it may be for a remodel. Laguna Beach: 4 contradicted before, 1 now; no figure changed.
- **APR against a city's own records, Laguna Beach (November 17, 2026):** `apr_compare.py --city laguna_beach --source sample` joins the committed APR sample to the Laguna Beach portal pull by parcel hash. Permits: 207 matched, 149 with the same date; for 39 the APR permit date equals the portal's *application* date instead. Approvals: 129 matched, 40 the same date, 66 within 30 days.
- **Third city, Seal Beach (November 20, 2026, plan step 8):** the Laguna Beach EnerGov fetcher worked unchanged. Rows are kept out of git under the city's archived terms (all rights reserved); only aggregates are in the repo. Too little data to rank Seal Beach (its portal's planning records start August 2024), but the state report's permit dates matched the city's for 10 of 11 permits. Details in `docs/progress.md`.
- **Portal inventory (November 20, 2026):** every Orange County jurisdiction is in `data/portal/cities.json` with its permit system: 13 Tyler EnerGov, 5 Accela, 3 eTRAKiT, 4 CityTech, 3 OpenGov, 6 other, 1 unknown. Found by web search, checked by a team member on each city's website. New entries cannot be pulled until someone confirms a public search and reads the city's terms (`python lookup.py --list`).
- **Second city, second system (November 15, 2026):** `accela.py` pulls the same columns from an Accela Citizen Access portal, tested on Yorba Linda (<https://aca-prod.accela.com/YORBALINDA>, linked from the city's [Building page](https://www.yorbalindaca.gov/186/Building), checked November 15, 2026). Its planning records are not kept current, so it gives no approval wait; its building permits carry a dated step history. For 69 permits found in both sources, the APR's permit date equals the portal's issue date to the day for 63 (65 of 71 after the address search, November 17, 2026). Those are almost all ADUs. Yorba Linda's demo figure was checked against the portal; see "The demo" above. `apr_compare.py --city yorba_linda --pipeline` reprints that check from local files. Yorba Linda rows are **not committed**: the city website's terms prohibit re-using or distributing its web content without written permission, and whether that covers permit records is a person's call. Details in `docs/plan.md` and `docs/progress.md`.
- **More cities (the city trial, December 11 to 15, 2026):** the same columns now come from two more
  fetchers: `etrakit.py` (CentralSquare eTRAKiT; San Clemente) and `ggpermits.py` (Garden Grove's own
  permit search, looked up by APR address), besides `energov.py` and `accela.py`. Seventeen cities
  pulled. In San Clemente 78 of 79 matched APR permit dates equal the portal's issue date, in Garden
  Grove 956 of 958 (December 15); with its untyped permits added, Garden Grove holds 0.94 of the
  APR's 2024–25 permits. Costa Mesa added December 15 (174 of 179 dates equal). Rows stay on the machine that pulled them, and only city-level figures are
  published (owner decision, December 14, 2026). Status by city: `docs/progress.md`, "Where the city
  trial stands" (which cities can still be pulled: the December 15 check there); the legal footing for pulling public portals: `docs/background.md`.
- **Team knowledge lives in `docs/`:** `plan.md` (what is next and the open decisions), `progress.md` (what was built), `discoveries.md` (what we learned) and `closed-ideas.md` (what we dropped and why).

### Adding another city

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
   - `ggcity` (Garden Grove's own search): `ggpermits.py`, by APR address, `--list-types` first;
     `--blank-sample N` tests whether permits with no work type are the APR's housing permits;
     `--untyped` opens them all at unmatched APR addresses and counts those issued on the APR date
     (`garden_grove_permits_untyped.csv`; `portal_master.py` adds it, `apr_compare.py` does not).
   - Irvine's legacy permit search: `irvine.py`, by type code and application-date window (the
     portal caps a search at 25 records, so windows are split; `--window-days 7` for busy types whose
     month-wide search times out); `irvine_type_codes` in `cities.json`.
   - Anything else needs a new fetcher that writes the same CSV columns (`FIELDS` in `energov.py`).
4. **Fill the type, status and step lists** from what prints, mark them `ASSUMPTION`, and write down
   why. Check that the planning records are kept current before counting on an approval wait.
5. **Compare with the APR** for that city by parcel hash before trusting either source.

Tested on four cities end to end (Laguna Beach, Seal Beach, Aliso Viejo on EnerGov; Yorba Linda on
Accela) and on samples from two more Accela cities (Brea, Huntington Beach). The link and master
scripts have been run on Laguna Beach and Aliso Viejo.

### Files on this machine only

Not in git, so a fresh clone will not have them (moved from `docs/plan.md`, December 12, 2026):

- `data/portal/yorba_linda_permits.csv`, `_plans.csv`, `_steps.csv`: 388 permits, 150 planning
  records and their dated histories.
- `data/portal/seal_beach_*.csv`: 9,726 permits, 1,274 planning records, the link and master files.
- The city trial's rows (`data/portal/<city>_*.csv` for Aliso Viejo, Brea, Fullerton, Garden Grove,
  Huntington Beach, La Habra, Laguna Hills, Laguna Niguel, Lake Forest, Mission Viejo, San Clemente,
  Tustin and Westminster; listed in `.gitignore`).
- `data/portal/cache/`: per-month and per-record caches, so re-runs request nothing twice.
- `data/raw/<city>_tablea2.csv` (Laguna Beach, Yorba Linda, and the trial cities that use them:
  Anaheim, Brea, Garden Grove, Huntington Beach, San Clemente): the cities' public APR Table A2 rows
  with un-hashed parcel numbers and addresses, from data.ca.gov. Needed for parcel and address
  lookups and for `apr_compare.py`'s default source.
- `needs-review/`: files set aside for the owner (the December 4 APR pull), with a note on each.

If they are gone: `python apr_compare.py --city yorba_linda --download` fetches the APR rows again,
and the parcel lookup (command in `docs/progress.md`) rebuilds Yorba Linda's permits in about 560
requests and 75 minutes. `python energov.py --city seal_beach --start 2023-01 --end 2026-10` rebuilds
Seal Beach's in about 176 requests and 25 minutes. Each trial city's pull command is in
`docs/progress.md` (about 130 to 240 requests each at 10 seconds).

## Data and privacy

This project uses only public data. It contains no personal information about real tenants, buyers or residents. The APR includes project addresses and parcel numbers, so before anything is committed we replace APNs and street addresses with codes and drop project names, notes, geocoded addresses and city permit numbers. **These codes are not anonymous:** a parcel number has 8 digits, so trying every one turns a code back into its parcel number in seconds (checked December 31, 2026). They stay in the state sample because rows are matched on them, and the state publishes the same parcel numbers and addresses itself. The tool shows only counts and city-level results, never individual projects. It does not file applications or contact any city or person.

## License

MIT, see the [LICENSE](LICENSE) file in this repo.
