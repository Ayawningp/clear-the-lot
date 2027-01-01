"""End-to-end: committed OC sample -> projects -> per-city stage summaries.
Run `python pipeline.py` to print match rates and project counts."""
from pathlib import Path

import pandas as pd

from clean import clean_a, clean_a2
import json

import numpy as np

from stitch import (INCLUDE_ADUS, PROJECT_TYPES, STALE_PENDING_QUANTILE, attach_applications, drop_same_day_rows,
                    flag_adu_with_house, match_rate, recode_no_approval_step, pending_applications, ranked_rows, stitch_by_kind)
from timelines import ADU_STAGE_DEFS, DAYS_PER_MONTH, batches, durations, pooled_baseline, summarize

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


# Words that mark a portal record type as an ADU. ASSUMPTION (team, 2026-12-08), from Laguna Beach's
# type names ("Residential - ADU Attached", "Accessory Dwelling Units (ADUs) and Junior ...",
# "Second Residential Unit"). Case-sensitive, so "Addition" is not an ADU.
ADU_TYPE_WORDS = ("ADU", "Accessory Dwelling", "Second Residential Unit")


def is_adu_type(case_type: str) -> bool:
    return any(w in case_type for w in ADU_TYPE_WORDS)


def mark_portal_contradicted(pending: pd.DataFrame, cities: dict | None = None) -> pd.DataFrame:
    """A Pending application is "portal_contradicted" when the city's portal shows, on the same
    parcel (reversible code) and on or after the application date, a housing record of the same kind
    (ADU or not): an issued housing permit, or an approved housing planning case
    (`housing_plan_type_prefixes`). A general approval such as a Design Review does not count: it
    may be for another project on the parcel, such as a remodel (planner checklist row 17, adopted
    2026-12-02). Type lists come from cities.json (ASSUMPTION lists). Returns a copy."""
    from portal_link import is_dead_permit, is_entitlement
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
                          & ~pd.Series([is_dead_permit(r, c) for r in permits.to_dict("records")],
                                       index=permits.index, dtype=bool)]
        dates.append(permits[["apn_key", "case_type"]].assign(d=pd.to_datetime(permits.issued, errors="coerce")))
        plans_f = PORTAL / f"{key}_plans.csv"
        housing_plans = tuple(c.get("housing_plan_type_prefixes", []))
        if plans_f.exists() and c.get("entitlement_plan_type_prefixes") and housing_plans:
            plans = pd.read_csv(plans_f, dtype=str).fillna("")
            plans = plans[[is_entitlement(r, c) and r["case_type"].startswith(housing_plans)
                           for r in plans.to_dict("records")]]
            dates.append(plans[["apn_key", "case_type"]].assign(d=pd.to_datetime(plans.completed, errors="coerce")))
        d = pd.concat(dates).dropna(subset=["d"])
        d = d[d.apn_key != ""]
        if d.empty:
            continue
        d["is_adu"] = d["case_type"].map(is_adu_type)
        latest = d.groupby(["apn_key", "is_adu"])["d"].max()
        sub = out.loc[mask]
        kind = sub["is_adu"] if "is_adu" in sub else pd.Series(False, index=sub.index)
        hit = pd.Series([latest.get((a, bool(k)), pd.NaT) for a, k in zip(sub["apn_norm"], kind)],
                        index=sub.index)
        contradicted = hit.notna() & (hit >= sub["app_date"])
        out.loc[contradicted[contradicted].index, "pending_status"] = "portal_contradicted"
    return out


def load_raw():
    a = pd.read_csv(SAMPLE / "oc_tablea.csv", dtype=str, keep_default_na=False)
    a2 = pd.read_csv(SAMPLE / "oc_tablea2.csv", dtype=str, keep_default_na=False)
    return a, a2


# Cities whose APR approval dates are not entitlements, so none is used (planner checklist row 12,
# team decision 2026-12-11, option a). Every wait that starts or ends at an approval shows as unknown
# with this flag. Source: answer received 2026-12-11 from the checklist's source (not the City),
# checked in our sample: 2018-19 dates fall a median 4 and 16 days before the permit, 2020-21 are
# placeholders (2020-01-01 on all 15 ADUs, 1961-07-01 on all 8 mobile homes), none since 2022
# (docs/discoveries.md, December 11, 2026).
APR_APPROVALS_NOT_ENTITLEMENTS = {
    "SAN JUAN CAPISTRANO": "approval dates not entitlements",
}
APPROVAL_STAGES = ("app_ent", "ent_bp", "ent_co")


def drop_unreliable_approvals(rows: pd.DataFrame) -> pd.DataFrame:
    """Blank the approval date on Table A2 rows of APR_APPROVALS_NOT_ENTITLEMENTS cities."""
    out = rows.copy()
    out.loc[out["city"].isin(APR_APPROVALS_NOT_ENTITLEMENTS), "ent_date"] = pd.NaT
    return out


def flag_unreliable_approvals(summary: pd.DataFrame, by=("city",)) -> pd.DataFrame:
    """Flag every approval stage of those cities, adding an n = 0 row where the stage has no
    projects left, so the city shows "unknown" with the reason instead of no row at all."""
    s = summary.copy()
    from timelines import STAGE_LABELS
    add = []
    for city, reason in APR_APPROVALS_NOT_ENTITLEMENTS.items():
        for stage in APPROVAL_STAGES:
            hit = (s["city"] == city) & (s["stage"] == stage)
            if hit.any():
                s.loc[hit, "flags"] = s.loc[hit, "flags"].map(lambda f: "; ".join(x for x in (f, reason) if x))
                s.loc[hit, "flagged"] = True
            elif list(by) == ["city"] and (s["city"] == city).any():
                rec = {c: (0 if pd.api.types.is_numeric_dtype(s[c]) else "") for c in s.columns}
                rec.update({"city": city, "stage": stage, "stage_label": STAGE_LABELS[stage], "n": 0,
                            "median": np.nan, "ci_low": np.nan, "ci_high": np.nan, "same_day_share": np.nan,
                            "label": "Insufficient evidence", "flags": reason, "flagged": True})
                if "data_end" in s and len(s):
                    rec["data_end"] = s["data_end"].iloc[0]
                add.append(rec)
    if add:
        s = pd.concat([s, pd.DataFrame(add)], ignore_index=True).sort_values(list(by) + ["stage"]).reset_index(drop=True)
    return s


def build(min_units: int = 1, max_units: int = 10_000, include_adus: bool = INCLUDE_ADUS):
    a_raw, a2_raw = load_raw()
    a, a2 = clean_a(a_raw), clean_a2(a2_raw)
    latest_year = int(a2["year"].max())
    data_end = pd.Timestamp(f"{latest_year}-12-31")

    owned = ranked_rows(a2, include_adus)
    # Same-day rows in reports that look filled in are dropped before stitching (plan step 15).
    # Checklist row 14: same-day ADU rows had no approval step. Reports are still flagged on the
    # rows as reported, so a filled-in report keeps its flag.
    recoded, no_approval_rows = recode_no_approval_step(owned)
    owned, same_day = drop_same_day_rows(recoded, flag_on=owned)
    owned = drop_unreliable_approvals(owned)   # checklist row 12
    projects = flag_adu_with_house(attach_applications(stitch_by_kind(owned), a))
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
    summary = flag_unreliable_approvals(summarize(projects, data_end=data_end, pull_date=pull))
    # Like-for-like figure next to every ranked number: the same projects without ADUs.
    summary_no_adu = (flag_unreliable_approvals(summarize(projects[~projects["is_adu"]], data_end=data_end,
                                                          pull_date=pull))
                      if include_adus else summary)
    # countywide pool: every OC approval batch, used as the "typical" baseline in receipts
    county = pooled_baseline(projects)
    summary_split = flag_unreliable_approvals(
        summarize(projects, data_end=data_end, by=("city", "streamlined"), pull_date=pull), by=("city", "streamlined"))
    # Extra figure, not the ranking (checklist rows 6 and 11): ministerial and discretionary apart,
    # for projects whose 2023-2025 Table A rows give one type (stitch.PROJECT_TYPE_FROM_YEAR).
    typed = projects[projects["project_type"].isin(PROJECT_TYPES)]
    summary_project_type = flag_unreliable_approvals(
        summarize(typed, data_end=data_end, by=("city", "project_type"), pull_date=pull),
        by=("city", "project_type"))
    # Extra figure, not the ranking (checklist row 14): ADUs with a permit and no approval date
    # (recoded same-day rows, or none reported), complete application -> building permit.
    no_step = projects[projects["is_adu"] & projects["ent_date"].isna() & projects["bp_date"].notna()]
    summary_adu_no_approval = summarize(no_step, data_end=data_end, pull_date=pull, stages=ADU_STAGE_DEFS)
    return {
        "projects": projects,
        "summary": summary,
        "county": county,
        "summary_split": summary_split,
        "summary_no_adu": summary_no_adu,
        "summary_project_type": summary_project_type,
        "summary_adu_no_approval": summary_adu_no_approval,
        "project_type_counts": projects["project_type"].replace("", "none").value_counts().to_dict(),
        "include_adus": include_adus,
        "pending_by_status": pending["pending_status"].value_counts().to_dict(),
        "stale_pending_months": {("ADU" if k else "other"): round(m, 1) for k, (_, m) in stale.items()},
        "match": match_rate(projects[projects["match_method"] != "application_only"]),
        "pending_applications": len(pending),
        # ADUs filed with a new house on the same parcel (checklist row 7): flagged, not dropped.
        "adus_with_house": int(projects["adu_with_house"].fillna(False).astype(bool).sum()),
        "same_day_reports": same_day[same_day["flagged"]],
        "adu_no_approval_step_rows": no_approval_rows,
        "same_day_rows_dropped": len(recoded) - len(owned),   # recoded rows are not dropped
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
