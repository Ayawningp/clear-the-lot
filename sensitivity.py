"""Sensitivity check for the planner review checklist (rules 6, 8, 11, 12, 14 and 16).

Each version turns one rule off and reruns pipeline.build(1, 200) unchanged otherwise, then
compares the city order with the published baseline. Rules are switched off by setting module
values for the length of one run and restoring them after, so pipeline.py, stitch.py and
timelines.py are not edited.

V5a / V5b replace the finished-only median of the approval wait with a Kaplan-Meier median, so
applications with no approval yet count as open. Batches are the pipeline's own (same city, stage
and start date). An open case is censored at Dec 31 of the last report year that listed it as
Pending (APR status is a year-end snapshot), or at data_end for any other open case.

Prototype for a methods discussion, not legal or planning advice.
"""
from contextlib import contextmanager
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import pipeline
import stitch
import timelines
from timelines import CI_LEVEL, DAYS_PER_MONTH, N_DRAWS, SEED, durations

STAGES = ("app_ent", "ent_bp")
MIN_N = 10
MOVE = 3  # ASSUMPTION (this check): a move of 3+ places among cities ranked in both is reported

VARIANTS = {
    "baseline": "Published rules, pipeline.build(1, 200)",
    "V1_rule11_off": "Rule 11 off: no flag for a high same-day share",
    "V2_rule12_off": "Rule 12 off: no flag for a median under 1 month",
    "V3_rule14_off": "Rule 14 off: same-day rows of flagged report years are kept",
    "V4_rules11_12_14_off": "Rules 11, 12 and 14 off together",
    "V5a_km": "Approval wait as a Kaplan-Meier median; 'waiting' Pending cases count as open",
    "V5b_km_rule16_off": "As V5a, and stale Pending cases also count as open (rule 16 off)",
    "V6_rentals": "Rule 6 off: rentals of every type included",
    "V7_rentals_no_cap": "Rules 6 and 8 off: rentals included and no 200-unit cap",
    "V8_rule9_off": "Rule 9 off: tract permits issued the same day are not joined into one batch",
    "V9_old_dates_kept": "Rule 13 old-date part off: dates over 10 years before the report are kept",
    "V10_late_dates_kept": "Rule 13 drop off: waits with a date after their report year are kept (still flagged)",
    "V11_no_approval_recode_off": "Checklist row 14 recode off: same-day ADU rows keep their approval date",
}


def all_tenure_rows(df: pd.DataFrame, include_adus: bool = True) -> pd.DataFrame:
    """Replacement for stitch.ranked_rows with no tenure filter (rule 6 off)."""
    return df.copy() if include_adus else df[df["UNIT_CAT"] != "ADU"].copy()


@contextmanager
def patched(settings):
    """settings: [(module, attribute, value)]. Restored on exit, even after an error."""
    saved = [(m, a, getattr(m, a)) for m, a, _ in settings]
    try:
        for m, a, v in settings:
            setattr(m, a, v)
        yield
    finally:
        for m, a, v in saved:
            setattr(m, a, v)


def _settings(name):
    off11 = [(timelines, "SAME_DAY_FLAG", np.inf)]
    off12 = [(timelines, "NEAR_ZERO_MONTHS", -np.inf)]
    off14 = [(stitch, "SAME_DAY_MIN_ROWS", 10 ** 12)]
    rent = [(pipeline, "ranked_rows", all_tenure_rows), (stitch, "ranked_rows", all_tenure_rows)]
    return {
        "baseline": ([], 200), "V1_rule11_off": (off11, 200), "V2_rule12_off": (off12, 200),
        "V3_rule14_off": (off14, 200), "V4_rules11_12_14_off": (off11 + off12 + off14, 200),
        "V6_rentals": (rent, 200), "V7_rentals_no_cap": (rent, 10 ** 9),
        "V8_rule9_off": ([(timelines, "TRACT_BATCHES", False)], 200),
        "V9_old_dates_kept": ([(timelines, "OLD_DATE_YEARS", None)], 200),
        "V10_late_dates_kept": ([(timelines, "DROP_LATE_DATES", False)], 200),
        "V11_no_approval_recode_off": ([(stitch, "ADU_SAME_DAY_NO_APPROVAL", False)], 200),
    }[name]


def _build(name):
    settings, max_units = _settings(name)
    seen = {}
    orig_drop = stitch.drop_same_day_rows

    def counting_drop(df, **kw):
        seen["rows_before_drop"] = len(df)
        return orig_drop(df, **kw)

    with patched(settings + [(pipeline, "drop_same_day_rows", counting_drop)]):
        r = pipeline.build(1, max_units)
    s = r["summary"].copy()
    s["median_reached"] = True
    return {"summary": s, "projects": r["projects"], "data_end": r["data_end"],
            "rows_owned": r["rows_owned"], "rows_before_drop": seen["rows_before_drop"],
            "same_day_rows_dropped": r["same_day_rows_dropped"],
            "pending_by_status": r["pending_by_status"]}


# ---------- Kaplan-Meier ----------
def km_median(t, e):
    """Kaplan-Meier median of times t with event flags e (False = censored).
    Events sort before censorings at the same time. When the curve sits exactly at 0.5 the
    median is the midpoint to the next event time (same convention as R's survfit), so with no
    censoring it equals np.median. Returns (median, reached); not reached -> (nan, False)."""
    t, e = np.asarray(t, float), np.asarray(e, bool)
    if len(t) == 0:
        return np.nan, False
    order = np.lexsort((~e, t))
    t, e = t[order], e[order]
    at_risk = len(t) - np.arange(len(t))
    s = np.cumprod(np.where(e, 1.0 - 1.0 / at_risk, 1.0))
    ev_t = t[e]
    if len(ev_t) == 0:
        return np.nan, False
    s_ev = s[e]
    uniq, last = np.unique(ev_t[::-1], return_index=True)  # last row of each event time
    s_u = s_ev[::-1][last]
    hit = np.nonzero(s_u <= 0.5 + 1e-9)[0]
    if len(hit) == 0:
        return np.nan, False
    i = hit[0]
    if abs(s_u[i] - 0.5) < 1e-9 and i + 1 < len(uniq):
        return float((uniq[i] + uniq[i + 1]) / 2), True
    return float(uniq[i]), True


def _km_ci(t, e, n_draws=N_DRAWS, seed=SEED, level=CI_LEVEL):
    """Bootstrap interval of the KM median over batches. Not reached counts as +inf; the
    percentile uses the inverted-CDF method so an infinite draw is never interpolated."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(t), size=(n_draws, len(t)))
    meds = np.array([km_median(t[i], e[i])[0] for i in idx])
    meds = np.where(np.isnan(meds), np.inf, meds)
    lo = (100 - level) / 2
    return (float(np.percentile(meds, lo, method="inverted_cdf")),
            float(np.percentile(meds, 100 - lo, method="inverted_cdf")))


def censor_months(projects: pd.DataFrame, data_end: pd.Timestamp) -> pd.Series:
    """Months from application to the last date the case is known to be open, by project_id:
    Dec 31 of last_year for an application-only (Pending) project, otherwise data_end."""
    end = pd.Series(data_end, index=projects.index)
    pend = projects["match_method"] == "application_only"
    end[pend] = pd.to_datetime(projects.loc[pend, "last_year"].astype(int).astype(str) + "-12-31")
    months = (end - projects["app_date"]).dt.days / DAYS_PER_MONTH
    return pd.Series(months.to_numpy(), index=projects["project_id"].to_numpy())


def km_batches(projects, data_end, pull_date, include_stale):
    """Approval-wait batches as (city, months, event). A batch with a finished parcel is an event
    at the median of its finished parcels (as timelines.batches). A batch with only open parcels
    is censored at the median of their censor times. Other batches are left out, as now."""
    d = durations(projects, pull_date)
    d = d[d["stage"] == "app_ent"].copy()
    status = projects.set_index("project_id")["pending_status"] if "pending_status" in projects else None
    open_ = d["still_waiting"].astype(bool)
    if include_stale and status is not None:
        stale = d["project_id"].map(status).eq("status_unknown").to_numpy()
        open_ = open_ | (d["status_unknown"].astype(bool) & stale)
    d["open"] = open_
    d["cens"] = d["project_id"].map(censor_months(projects, data_end)).where(d["open"])
    g = d.groupby(["city", "start_date"], sort=False, dropna=False)
    b = pd.DataFrame({"fin": g["months"].median(), "any_fin": g["months"].count() > 0,
                      "all_open": g["open"].all(), "cens": g["cens"].median()}).reset_index()
    ev = b[b["any_fin"]].assign(months=lambda x: x["fin"], event=True)
    ce = b[~b["any_fin"] & b["all_open"]].assign(months=lambda x: x["cens"], event=False)
    bad = int((ce["months"] < 0).sum())  # application dated after the year that listed it
    ce = ce[ce["months"] >= 0]
    return pd.concat([ev, ce])[["city", "months", "event"]], bad


def _km_variant(include_stale):
    base = _run("baseline")
    b, bad = km_batches(base["projects"], base["data_end"], pd.Timestamp(pipeline.DATA_PULLED),
                        include_stale)
    s = base["summary"].copy()
    s["censored_batches"] = 0
    for i in s.index[(s["stage"] == "app_ent") & (s["n"] >= MIN_N)]:
        c = b[b["city"] == s.at[i, "city"]]
        t, e = c["months"].to_numpy(float), c["event"].to_numpy(bool)
        assert int(e.sum()) == s.at[i, "n"], "event batches must match the published n"
        m, reached = km_median(t, e)
        lo, hi = _km_ci(t, e)
        s.loc[i, ["median", "ci_low", "ci_high"]] = [m, lo, hi]
        s.at[i, "median_reached"] = reached
        s.at[i, "censored_batches"] = int((~e).sum())
    return {**base, "summary": s, "negative_censor_batches": bad}


@lru_cache(maxsize=None)
def _run(name):
    if name == "V5a_km":
        return _km_variant(include_stale=False)
    if name == "V5b_km_rule16_off":
        return _km_variant(include_stale=True)
    return _build(name)


def run_variant(name, fresh=False):
    if name not in VARIANTS:
        raise KeyError(name)
    if fresh:
        _run.cache_clear()
    return _run(name)


# ---------- comparison ----------
def ranking(summary: pd.DataFrame, stage: str) -> pd.DataFrame:
    """Cities ranked on one stage: 10+ finished batches and no flag. 1 = shortest median.
    A KM median that is not reached sorts after every reached one."""
    s = summary[(summary["stage"] == stage) & (summary["n"] >= MIN_N) & ~summary["flagged"]].copy()
    s["_key"] = s["median"].fillna(np.inf)
    s = s.sort_values(["_key", "city"])
    s["rank"] = s["_key"].rank(method="min").astype(int)
    return s.drop(columns="_key").reset_index(drop=True)


def compare_rankings(base: pd.DataFrame, var: pd.DataFrame, stage: str, move: int = MOVE) -> dict:
    """Cities entering or leaving the ranking, and, among cities ranked in both, Spearman's rho
    and the cities whose place (re-ranked within that common set) moves by `move` or more."""
    rb, rv = ranking(base, stage), ranking(var, stage)
    cb, cv = set(rb["city"]), set(rv["city"])
    common = sorted(cb & cv)
    cols = ["city", "median", "ci_low", "ci_high"]
    m = rb[rb["city"].isin(common)][cols].merge(rv[rv["city"].isin(common)][cols], on="city",
                                                suffixes=("_base", "_var"))
    for k in ("base", "var"):
        m[f"rank_{k}"] = m[f"median_{k}"].fillna(np.inf).rank(method="min").astype(int)
    m["shift"] = m["rank_var"] - m["rank_base"]
    m["intervals_overlap"] = (m["ci_low_base"] <= m["ci_high_var"]) & (m["ci_low_var"] <= m["ci_high_base"])
    rho = float(spearmanr(m["rank_base"], m["rank_var"]).statistic) if len(m) >= 3 else np.nan
    movers = m[m["shift"].abs() >= move].sort_values("shift").reset_index(drop=True)
    return {"stage": stage, "ranked_base": len(rb), "ranked_var": len(rv), "common": len(common),
            "entered": sorted(cv - cb), "left": sorted(cb - cv), "spearman": rho,
            "movers": movers, "table": m}


def compare_all():
    base = run_variant("baseline")["summary"]
    out = {}
    for name in VARIANTS:
        if name == "baseline":
            continue
        v = run_variant(name)["summary"]
        out[name] = {st: compare_rankings(base, v, st) for st in STAGES}
    return out


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    for name, res in compare_all().items():
        print(f"\n== {name}: {VARIANTS[name]}")
        for st, c in res.items():
            print(f"  {st}: ranked {c['ranked_base']} -> {c['ranked_var']}, common {c['common']}, "
                  f"rho {c['spearman']:.2f}, entered {c['entered']}, left {c['left']}")
            if len(c["movers"]):
                print(c["movers"][["city", "rank_base", "rank_var", "median_base", "median_var",
                                   "intervals_overlap"]].to_string(index=False))
