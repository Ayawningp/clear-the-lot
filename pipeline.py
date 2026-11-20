"""End-to-end: committed OC sample -> projects -> per-city stage summaries.
Run `python pipeline.py` to print match rates and project counts."""
from pathlib import Path

import pandas as pd

from clean import clean_a, clean_a2
import json

import numpy as np

from stitch import (INCLUDE_ADUS, STALE_PENDING_QUANTILE, attach_applications, drop_same_day_rows,
                    match_rate, pending_applications, ranked_rows, stitch_by_kind)
from timelines import DAYS_PER_MONTH, batches, durations, pooled_baseline, summarize

ROOT = Path(__file__).parent
SAMPLE = ROOT / "data" / "sample"
DATA_PULLED = "2026-11-07"    # date the team downloaded the APR CSVs from data.ca.gov
PORTAL = ROOT / "data" / "portal"


def stale_cutoff(projects: pd.DataFrame, data_end: pd.Timestamp) -> dict:
    """{is_adu: (date, months)}. A Pending application filed before `date` is "status unknown"
    (STALE_PENDING_QUANTILE, an ASSUMPTION): that quantile of finished OC approval waits for the
    same kind of home (ADU or not), in batches, leaving out 0-month batches as pooled_baseline
    does (same-day dates look like a reporting convention). ADU approvals are quicker, so one
    cutoff for both would mark full homes stale too early."""
    out = {}
    for adu in (False, True):
        b = batches(durations(projects[projects["is_adu"] == adu]), by=("city",))
        v = b.loc[b["stage"] == "app_ent", "months"].dropna()
        v = v[v > 0]
        if len(v) >= 10:
            m = float(np.quantile(v, STALE_PENDING_QUANTILE))
            out[adu] = (data_end - pd.Timedelta(days=m * DAYS_PER_MONTH), m)
    return out


def portal_cities() -> dict:
    """Portal cities whose rows are committed (cities.json "publish_rows": true), so every clone
    gets the same answer. Cities pulled only locally (Yorba Linda, Seal Beach) are left out even
    when their files are on this machine."""
    f = PORTAL / "cities.json"
    if not f.exists():
        return {}
    out = {}
    for k, c in json.loads(f.read_text(encoding="utf-8")).items():
        if k.startswith("_") or c.get("publish_rows") is not True:
            continue
        if (PORTAL / f"{k}_permits.csv").exists():
            out[k] = c
    return out


def mark_portal_contradicted(pending: pd.DataFrame, cities: dict | None = None) -> pd.DataFrame:
    """A Pending application is "portal_contradicted" when the city's portal shows, on the same
    parcel (one-way hash) and on or after the application date, an approved entitlement or an
    issued housing permit. Housing types, dead statuses and entitlement types come from
    cities.json (ASSUMPTION lists, not yet reviewed by a planner). Returns a copy."""
    from portal_link import is_entitlement
    out = pending.copy()
    cities = portal_cities() if cities is None else cities
    for key, c in cities.items():
        name = c["name"].upper()
        mask = out["city"].str.upper() == name
        if not mask.any():
            continue
        dates = []
        permits = pd.read_csv(PORTAL / f"{key}_permits.csv", dtype=str).fillna("")
        permits = permits[permits.case_type.isin(c.get("housing_permit_types", []))
                          & ~permits.status.isin(c.get("permit_dead_statuses", []))]
        dates.append(permits[["apn_key"]].assign(d=pd.to_datetime(permits.issued, errors="coerce")))
        plans_f = PORTAL / f"{key}_plans.csv"
        if plans_f.exists() and c.get("entitlement_plan_type_prefixes"):
            plans = pd.read_csv(plans_f, dtype=str).fillna("")
            plans = plans[[is_entitlement(r, c) for r in plans.to_dict("records")]]
            dates.append(plans[["apn_key"]].assign(d=pd.to_datetime(plans.completed, errors="coerce")))
        d = pd.concat(dates).dropna()
        d = d[d.apn_key != ""]
        latest = d.groupby("apn_key")["d"].max()
        if latest.empty:
            continue
        hit = out.loc[mask, "apn_norm"].map(latest)
        contradicted = hit.notna() & (hit >= out.loc[mask, "app_date"])
        out.loc[contradicted[contradicted].index, "pending_status"] = "portal_contradicted"
    return out


def load_raw():
    a = pd.read_csv(SAMPLE / "oc_tablea.csv", dtype=str, keep_default_na=False)
    a2 = pd.read_csv(SAMPLE / "oc_tablea2.csv", dtype=str, keep_default_na=False)
    return a, a2


def build(min_units: int = 1, max_units: int = 10_000, include_adus: bool = INCLUDE_ADUS):
    a_raw, a2_raw = load_raw()
    a, a2 = clean_a(a_raw), clean_a2(a2_raw)
    latest_year = int(a2["year"].max())
    data_end = pd.Timestamp(f"{latest_year}-12-31")

    owned = ranked_rows(a2, include_adus)
    # Same-day rows in reports that look filled in are dropped before stitching (plan step 15).
    owned, same_day = drop_same_day_rows(owned)
    projects = attach_applications(stitch_by_kind(owned), a)
    # Applications with no approval yet (plan step 4), so the approval wait counts who waits.
    # Pending is split three ways (stitch.WAITING_STATUSES, revised 2026-11-20).
    stale = stale_cutoff(projects, data_end)
    pending = pending_applications(a, a2, first_id=int(projects["project_id"].max()) + 1,
                                   include_adus=include_adus,
                                   stale_before={k: d for k, (d, _) in stale.items()})
    pending = mark_portal_contradicted(pending)
    projects = pd.concat([projects, pending], ignore_index=True)
    projects["is_adu"] = projects["is_adu"].astype(bool)
    projects = projects[(projects["units"] >= min_units) & (projects["units"] <= max_units)]
    pull = pd.Timestamp(DATA_PULLED)
    summary = summarize(projects, data_end=data_end, pull_date=pull)
    # Like-for-like figure next to every ranked number: the same projects without ADUs.
    summary_no_adu = (summarize(projects[~projects["is_adu"]], data_end=data_end, pull_date=pull)
                      if include_adus else summary)
    # countywide pool: every OC approval batch, used as the "typical" baseline in receipts
    county = pooled_baseline(projects)
    summary_split = summarize(projects, data_end=data_end, by=("city", "streamlined"), pull_date=pull)
    return {
        "projects": projects,
        "summary": summary,
        "county": county,
        "summary_split": summary_split,
        "summary_no_adu": summary_no_adu,
        "include_adus": include_adus,
        "pending_by_status": pending["pending_status"].value_counts().to_dict(),
        "stale_pending_months": {("ADU" if k else "other"): round(m, 1) for k, (_, m) in stale.items()},
        "match": match_rate(projects[projects["match_method"] != "application_only"]),
        "pending_applications": len(pending),
        "same_day_reports": same_day[same_day["flagged"]],
        "same_day_rows_dropped": int(same_day.loc[same_day["flagged"], "same_day_rows"].sum()),
        "data_end": data_end,
        "latest_year": latest_year,
        "rows_a2": len(a2), "rows_owned": len(owned), "rows_a": len(a),
    }


if __name__ == "__main__":
    pd.set_option("display.width", 200, "display.max_rows", 200)
    r = build()
    p = r["projects"]
    print("A2 rows:", r["rows_a2"], " ranked rows (owner non-ADU + all ADU):", r["rows_owned"],
          " projects:", len(p), " ADU projects:", int(p["is_adu"].sum()))
    print("pending applications:", r["pending_applications"], r["pending_by_status"],
          " stale after (months, ASSUMPTION):", r["stale_pending_months"])
    print("match:", r["match"])
    print("app join rate:", round((p["app_date"].notna()).mean(), 3),
          " streamlined projects:", int(p["streamlined"].sum()))
    print("conflict rate:", round(p["conflict"].mean(), 3), " order issues:", int(p["order_issue"].sum()))
    print("\nunits per project:\n", p["units"].describe())
    s = r["summary"]
    piv = s.pivot_table(index="city", columns="stage", values="n", aggfunc="sum", fill_value=0)
    print("\nfinished durations per city/stage:\n", piv.sort_values("ent_bp", ascending=False))
