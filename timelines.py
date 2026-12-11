"""Months per stage, medians with 90% bootstrap intervals, sample-size labels, still-waiting counts."""
import numpy as np
import pandas as pd

DAYS_PER_MONTH = 30.4375
STAGE_DEFS = [
    # key, start, end, label
    ("app_ent", "app_date", "ent_date", "Complete application → entitlement"),
    ("ent_bp", "ent_date", "bp_date", "Entitlement → building permit"),
    ("bp_co", "bp_date", "co_date", "Building permit → occupancy"),
    ("ent_co", "ent_date", "co_date", "Entitlement → occupancy (end to end)"),
]
# Extra figure, not ranked (checklist row 14, 2026-12-11): ADUs with no approval step, from the
# complete application (for an ADU with no planning step, Table A reports the building permit
# application: HCD APR FAQ, Table A question 12) to the building permit issued.
ADU_STAGE_DEFS = [("app_bp", "app_date", "bp_date", "Complete application → building permit (ADU, no approval step)")]
STAGE_LABELS = {k: lab for k, _, _, lab in STAGE_DEFS + ADU_STAGE_DEFS}
HCD_INSTRUCTIONS_2026 = ("https://www.hcd.ca.gov/sites/default/files/docs/planning-and-community/"
                         "housing-element/2026-apr-instructions.pdf")
# What each wait measures, shown wherever the waits are (planner checklist rows 1 and 2, adopted
# 2026-12-02). Row 1: HCD APR Instructions 2026, Definition 4 ("'Application submitted' means an
# application submittal that has been determined complete by the jurisdiction"), read 2026-12-02.
# Row 2: Table A2 has no building-permit application date, only the issue date.
STAGE_NOTES = {
    "app_ent": ("The approval wait starts when the city found the application complete, not when it "
                "was first filed (HCD APR Instructions 2026, Definition 4). Time spent before the "
                "application was complete is not counted."),
    "ent_bp": ("The permit wait ends when the building permit is issued. The reports have no date for "
               "applying for the permit, so this wait includes the applicant's time preparing "
               "construction plans as well as the city's review of them."),
}
N_DRAWS = 2000
SEED = 20261107
CI_LEVEL = 90

# Reporting flags (plan step 5). A flagged city-stage sits outside the ranking.
# Every threshold is an ASSUMPTION chosen by the team on 2026-11-17, not an HCD rule.
SAME_DAY_FLAG = 0.5        # share of finished batches with 0 months; same cut-off app.py used
NEAR_ZERO_MONTHS = 1.0     # median below this: catches San Juan Capistrano's 0.4 (permit wait)
SUSPECT_DATE_SHARE = 0.05  # share of the stage's parcels with a date after its report year or
                           # after the data pull; below this a few typos do not flag a city

# Planner checklist row 9 (adopted 2026-12-02, coded 2026-12-08): in the permit wait, finished
# non-ADU projects permitted on the same day on lots of one tract count as one batch. APNs are
# hashed, so a tract is known only by a shared parent parcel (PRIOR_APN). ASSUMPTION: same city,
# same permit date and same parent parcel = one tract. Same permit date alone was tested and
# rejected: it merged unrelated projects (docs/discoveries.md, December 8, 2026).
TRACT_BATCHES = True
# Checklist row 13 (adopted 2026-12-02), old dates: a stage that starts more than this many years
# before the first report year that listed the project is dropped, like a future date, and counted.
# ASSUMPTION (team, 2026-12-08): 10 years. Catches San Juan Capistrano's 1961 and 2002 approvals on
# homes in its 2021 report and one 2002 approval in Laguna Beach; the next oldest approval date in
# the sample is 2014. None = off.
# Checklist row 13 (adopted 2026-12-02, coded 2026-12-08): a wait whose start or end date falls
# after the report year that listed it is dropped, not only flagged; the 5% flag stays. A report
# cannot hold a date after its own year. False = only flag, as before.
DROP_LATE_DATES = True
OLD_DATE_YEARS = 10


def sample_label(n: int) -> str:
    if n < 10:
        return "Insufficient evidence"
    if n < 20:
        return "Preliminary"
    if n < 30:
        return "Moderate"
    return "More reliable"


STAGE_ORDER = ["app_date", "ent_date", "bp_date", "co_date"]


def durations(projects: pd.DataFrame, pull_date: pd.Timestamp | None = None, stages=None) -> pd.DataFrame:
    """Long table: one row per project (parcel) per stage it entered.
    months is NaN when the project is still waiting or the dates are out of order;
    durations are never negative. A project counts as still waiting only if it has no
    end date AND no later-stage date (a project with a CO is not waiting for a permit).
    suspect_date: the start or end date sits after the report year that listed it, or after
    `pull_date`. A date after `pull_date` cannot be real, so that duration is dropped.
    late_date: the start or end date sits after the report year that listed it; with
    DROP_LATE_DATES that duration is dropped too (checklist row 13).
    old_date: the start date is more than OLD_DATE_YEARS before the project's first report year;
    that duration is dropped too (checklist row 13)."""
    rows = []
    for key, start, end, _ in (STAGE_DEFS if stages is None else stages):
        if start not in projects or end not in projects:
            continue
        p = projects[projects[start].notna()]
        if p.empty:
            continue
        days = (p[end] - p[start]).dt.days
        out_of_order = (days < 0).fillna(False)
        later = [c for c in STAGE_ORDER[STAGE_ORDER.index(end) + 1:] if c in p]
        has_later = p[later].notna().any(axis=1) if later else pd.Series(False, index=p.index)
        missing_end = p[end].isna()
        waiting = missing_end & ~has_later
        # A Pending application that is stale or contradicted by the portal is "status unknown",
        # not still waiting (stitch.WAITING_STATUSES, revised 2026-11-20).
        unknown = pd.Series(False, index=p.index)
        if "pending_status" in p:
            unknown = waiting & p["pending_status"].isin(["status_unknown", "portal_contradicted"])
        waiting = waiting & ~unknown
        future = pd.Series(False, index=p.index)
        if pull_date is not None:
            future = ((p[start] > pull_date) | (p[end] > pull_date)).fillna(False)
        late = pd.Series(False, index=p.index)
        for c in (start, end):
            col = f"late_{c.replace('_date', '')}"
            if col in p:
                late |= p[col].fillna(False).astype(bool)
        suspect = future | late
        old = pd.Series(False, index=p.index)
        if OLD_DATE_YEARS is not None and "first_year" in p:
            first = pd.to_numeric(p["first_year"], errors="coerce")
            old = (p[start].dt.year < first - OLD_DATE_YEARS).fillna(False).astype(bool)
        dropped = future | old | (late if DROP_LATE_DATES else False)
        months = (days / DAYS_PER_MONTH).where(~out_of_order & ~missing_end & ~dropped)
        rows.append(pd.DataFrame({
            "project_id": p["project_id"].values,
            "city": p["city"].values,
            "streamlined": p["streamlined"].values if "streamlined" in p else False,
            "is_adu": p["is_adu"].fillna(False).astype(bool).values if "is_adu" in p else False,
            "project_type": p["project_type"].fillna("").values if "project_type" in p else "",
            "prior_apn": p["prior_apn_norm"].fillna("").values if "prior_apn_norm" in p else "",
            "stage": key,
            "start_date": p[start].values,
            "end_date": p[end].values,
            "old_date": old.values,
            "late_date": late.values,
            "months": months.values,
            "still_waiting": waiting.values,
            "status_unknown": unknown.values,
            "order_excluded": out_of_order.values,
            "suspect_date": suspect.values,
            "future_date": future.values,
        }))
    if not rows:
        return pd.DataFrame(columns=["project_id", "city", "streamlined", "is_adu", "project_type", "prior_apn", "stage",
                                     "start_date", "end_date", "old_date", "late_date", "months", "still_waiting", "status_unknown", "order_excluded", "suspect_date",
                                     "future_date"])
    d = pd.concat(rows, ignore_index=True)
    assert (d["months"].dropna() >= 0).all()
    return d


def batches(d: pd.DataFrame, by=("city",)) -> pd.DataFrame:
    """Collapse parcels into approval batches: same group, same stage, same stage start date.
    Large subdivisions file hundreds of parcels approved on one day; counting each parcel
    would overstate the evidence. Batch duration = median of its finished parcels.
    With TRACT_BATCHES, permit-wait batches are also joined when finished non-ADU projects share a
    permit date and a parent parcel (checklist row 9); the batch keeps its earliest start date."""
    keys = list(by) + ["stage", "start_date"]
    if "status_unknown" not in d:
        d = d.assign(status_unknown=False)
    d = d.reset_index(drop=True)
    batch_id = d.groupby(keys, sort=False, dropna=False).ngroup().to_numpy()
    if TRACT_BATCHES and {"end_date", "prior_apn", "is_adu"} <= set(d.columns):
        batch_id = _join_tracts(d, list(by), batch_id)
    g = d.assign(_batch=batch_id).groupby("_batch", sort=False)
    b = pd.DataFrame({k: g[k].first() for k in list(by) + ["stage"]})
    b["start_date"] = g["start_date"].min()
    b = b.assign(
        months=g["months"].median(),
        parcels=g.size(),
        any_finished=g["months"].count() > 0,
        all_waiting=g["still_waiting"].all(),
        all_unknown=g["status_unknown"].all(),
        any_order=g["order_excluded"].any(),
    ).reset_index(drop=True)
    b["still_waiting"] = b["all_waiting"] & ~b["any_finished"]
    b["status_unknown"] = b["all_unknown"] & ~b["any_finished"]
    return b


def _join_tracts(d: pd.DataFrame, by: list, batch_id: np.ndarray) -> np.ndarray:
    """Union start-date batches whose finished non-ADU permit-wait projects share a permit date
    and a parent parcel within one group (checklist row 9)."""
    tract = ((d["stage"] == "ent_bp") & ~d["is_adu"].astype(bool) & d["months"].notna()
             & d["end_date"].notna() & d["prior_apn"].fillna("").astype(str).ne(""))
    if not tract.any():
        return batch_id
    parent = list(range(int(batch_id.max()) + 1))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    t = d[tract].assign(_batch=batch_id[tract.to_numpy()])
    for _, grp in t.groupby(by + ["end_date", "prior_apn"], sort=False):
        ids = grp["_batch"].unique()
        for other in ids[1:]:
            parent[find(int(other))] = find(int(ids[0]))
    return np.array([find(int(i)) for i in batch_id])


def bootstrap_ci(values, n_draws=N_DRAWS, seed=SEED, level=CI_LEVEL):
    v = np.asarray(values, dtype=float)
    if len(v) == 0:
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    meds = np.median(rng.choice(v, size=(n_draws, len(v)), replace=True), axis=1)
    lo = (100 - level) / 2
    return float(np.percentile(meds, lo)), float(np.percentile(meds, 100 - lo))


def pooled_baseline(projects: pd.DataFrame) -> dict:
    """Countywide 'typical' months per stage: median over all OC approval batches (batched within
    each city first). Batches of 0 months are dropped from the pool, since same-day dates look
    like a reporting convention. Returns {stage: {"median": m, "n": batches}}."""
    b = batches(durations(projects), by=("city",))
    out = {}
    for stage, g in b.groupby("stage"):
        v = g["months"].dropna()
        v = v[v > 0]
        out[stage] = {"median": float(np.median(v)) if len(v) >= 10 else np.nan, "n": int(len(v))}
    return out


def flags_for(median: float, same_day_share: float, suspect_share: float, n: int) -> list[str]:
    """Reporting flags for one city-stage. Empty list = rankable on data quality."""
    out = []
    if n and same_day_share >= SAME_DAY_FLAG:
        out.append("high same-day share")
    if n >= 10 and median < NEAR_ZERO_MONTHS:
        out.append("near-zero median")
    if suspect_share >= SUSPECT_DATE_SHARE:
        out.append("dates after report year or in the future")
    return out


def summarize(projects: pd.DataFrame, data_end: pd.Timestamp, by=("city",),
              pull_date: pd.Timestamp | None = None, stages=None) -> pd.DataFrame:
    """Per group and stage, counted in approval batches (see batches()):
    n finished batches, median (hidden when n < 10), 90% CI, label, still-waiting batches
    (no further activity reported by data_end), order-excluded parcels, parcel count."""
    d = durations(projects, pull_date, stages)
    by = list(by)
    suspect_by = d.groupby(by + ["stage"])["suspect_date"].sum()
    future_by = d.groupby(by + ["stage"])["future_date"].sum()
    old_by = d.groupby(by + ["stage"])["old_date"].sum()
    late_by = d.groupby(by + ["stage"])["late_date"].sum()
    entered_by = d.groupby(by + ["stage"]).size()
    b = batches(d, by=by)
    order_by = d.groupby(by + ["stage"])["order_excluded"].sum()
    parcels_by = d.groupby(by + ["stage"])["months"].count()
    waiting_parcels_by = d.groupby(by + ["stage"])["still_waiting"].sum()
    out = []
    for keys, grp in b.groupby(by + ["stage"], sort=True):
        keys = keys if isinstance(keys, tuple) else (keys,)
        done = grp["months"].dropna().to_numpy()
        n = len(done)
        label = sample_label(n)
        if n >= 10:
            med = float(np.median(done))
            lo, hi = bootstrap_ci(done)
        else:
            med = lo = hi = np.nan
        rec = dict(zip(by + ["stage"], keys))
        same_day = float((done == 0).mean()) if n else np.nan
        suspect = int(suspect_by.get(keys, 0))
        suspect_share = suspect / int(entered_by.get(keys, 1))
        flags = flags_for(med, same_day, suspect_share, n)
        rec.update({
            "same_day_share": same_day,
            "suspect_dates": suspect,
            "future_dates": int(future_by.get(keys, 0)),
            "old_dates": int(old_by.get(keys, 0)),
            "late_dates": int(late_by.get(keys, 0)),
            "suspect_share": suspect_share,
            "flags": "; ".join(flags),
            "flagged": bool(flags),
            "stage_label": STAGE_LABELS[rec["stage"]],
            "n": n, "median": med, "ci_low": lo, "ci_high": hi, "label": label,
            "still_waiting": int(grp["still_waiting"].sum()),
            "status_unknown": int(grp["status_unknown"].sum()),
            "order_excluded": int(order_by.get(keys, 0)),
            "parcels_finished": int(parcels_by.get(keys, 0)),
            "parcels_still_waiting": int(waiting_parcels_by.get(keys, 0)),
            "data_end": data_end.date().isoformat(),
        })
        out.append(rec)
    return pd.DataFrame(out)
