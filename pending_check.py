"""Check the stale-Pending rule (planner checklist row 16) against the cities' own portals.

Prototype. Reads only files already on disk; sends no request to any portal.

pipeline.py splits each APR "Pending" application into "waiting" or "status_unknown" by age
(STALE_PENDING_QUANTILE, an ASSUMPTION). Here every Pending application in a portal city is looked
up, by parcel hash, in that city's portal pull, and given one portal outcome:

  moved_on     an approved entitlement (completed date) or an issued housing permit on the parcel,
               on or after the application date. The APR's "Pending" is out of date.
  in_process   a housing permit or entitlement plan on the parcel applied on or after the
               application date, none of them approved or issued yet. Consistent with waiting.
  no_record    nothing in the pull on the parcel after the application date. Not evidence either
               way: the pull may not reach that far back, or that parcel was never looked up.

A good age cutoff puts most "moved_on" rows in "status_unknown" and few in "waiting".

Uses every portal pull on this machine, including those whose rows stay out of git (Yorba Linda,
Seal Beach). Prints and writes aggregates only (data/portal/pending_check.csv): no parcel, address
or record number.

ASSUMPTION: type lists, dead statuses and entitlement rules come from cities.json and are not yet
reviewed by a planner. Yorba Linda's Accela pull has no entitlement rule, so only permits count there.

Run: python pending_check.py
"""
import json

import pandas as pd

from clean import clean_a, clean_a2
from pipeline import PORTAL, load_raw, stale_cutoff
from portal_link import is_entitlement
from stitch import (INCLUDE_ADUS, attach_applications, drop_same_day_rows, pending_applications,
                    ranked_rows, stitch_by_kind)

OUT = PORTAL / "pending_check.csv"
# ASSUMPTION: plan statuses containing these words are not live applications (seen in the pulls:
# "VOID", "Void"). The team's reading of the status names, not a city definition.
DEAD_PLAN = r"void|withdr|cancel|denied|expired"


def pending_rows(include_adus: bool = INCLUDE_ADUS) -> pd.DataFrame:
    """The Pending applications exactly as pipeline.build() makes them, before the portal step."""
    a_raw, a2_raw = load_raw()
    a, a2 = clean_a(a_raw), clean_a2(a2_raw)
    data_end = pd.Timestamp(f"{int(a2['year'].max())}-12-31")
    owned, _ = drop_same_day_rows(ranked_rows(a2, include_adus))
    projects = attach_applications(stitch_by_kind(owned), a)
    stale = stale_cutoff(projects, data_end)
    return pending_applications(a, a2, first_id=0, include_adus=include_adus,
                                stale_before={k: d for k, (d, _) in stale.items()})


def portal_events(key: str, c: dict) -> pd.DataFrame:
    """One row per portal record on a parcel: apn_key, applied, finished (approval or issue date, or NaT)."""
    frames = []
    permits = pd.read_csv(PORTAL / f"{key}_permits.csv", dtype=str).fillna("")
    permits = permits[permits.case_type.isin(c.get("housing_permit_types", []))
                      & ~permits.status.isin(c.get("permit_dead_statuses", []))]
    frames.append(pd.DataFrame({"apn_key": permits.apn_key, "kind": "permit",
                                "applied": pd.to_datetime(permits.applied, errors="coerce"),
                                "finished": pd.to_datetime(permits.issued, errors="coerce")}))
    plans_f = PORTAL / f"{key}_plans.csv"
    if plans_f.exists() and c.get("entitlement_plan_type_prefixes"):
        plans = pd.read_csv(plans_f, dtype=str).fillna("")
        # Entitlement plans of any status (an open one counts as in process); approved as portal_link.
        plans = plans[plans.case_type.str.startswith(tuple(c["entitlement_plan_type_prefixes"]))
                      & ~plans.work_class.isin(c.get("entitlement_exclude_work_classes", []))
                      & ~plans.status.str.contains(DEAD_PLAN, case=False, regex=True)]
        approved = [is_entitlement(r, c) for r in plans.to_dict("records")]
        frames.append(pd.DataFrame({"apn_key": plans.apn_key, "kind": "entitlement",
                                    "applied": pd.to_datetime(plans.applied, errors="coerce"),
                                    "finished": pd.to_datetime(plans.completed, errors="coerce").where(approved)}))
    e = pd.concat(frames, ignore_index=True)
    return e[e.apn_key != ""]


def outcome(app_date, ev: pd.DataFrame) -> tuple[str, float]:
    """(outcome, months from application to the first portal approval or issue, if moved_on)."""
    if ev.empty:
        return "no_record", float("nan")
    done = ev.loc[ev.finished >= app_date, "finished"]
    if not done.empty:
        return "moved_on", (done.min() - app_date).days / 30.4375
    if ((ev.applied >= app_date) | ev.applied.isna() & ev.finished.isna()).any():
        return "in_process", float("nan")
    return "no_record", float("nan")


def main():
    cities = {k: v for k, v in json.loads((PORTAL / "cities.json").read_text(encoding="utf-8")).items()
              if not k.startswith("_") and (PORTAL / f"{k}_permits.csv").exists()}
    pend = pending_rows()
    rows = []
    for key, c in cities.items():
        p = pend[pend.city.str.upper() == c["name"].upper()]
        if p.empty:
            print(f"{c['name']}: no Pending applications in the APR sample.")
            continue
        ev = portal_events(key, c)
        by_apn = dict(tuple(ev.groupby("apn_key")))
        any_record = set(ev.apn_key)
        for r in p.itertuples():
            o, m = outcome(r.app_date, by_apn.get(r.apn_norm, ev.iloc[0:0]))
            rows.append({"city": c["name"], "is_adu": r.is_adu, "label": r.pending_status, "outcome": o,
                         "months_to_portal": m, "app_year": r.app_date.year,
                         "parcel_in_pull": r.apn_norm in any_record})
    d = pd.DataFrame(rows)
    if d.empty:
        print("No Pending applications in any portal city.")
        return

    print("Pending applications in portal cities: our label (by age) against the city's portal.\n")
    for (city, adu), g in d.groupby(["city", "is_adu"]):
        print(f"{city}, {'ADUs' if adu else 'full homes'}: {len(g)} Pending; "
              f"parcel has any housing record in the pull: {g.parcel_in_pull.sum()}")
        t = pd.crosstab(g.label, g.outcome).reindex(columns=["moved_on", "in_process", "no_record"], fill_value=0)
        print(t.to_string(), "\n")
        mv = g[g.outcome == "moved_on"]
        for lab, h in mv.groupby("label"):
            print(f"  moved_on, labelled {lab}: months from APR application to portal approval/issue, "
                  f"median {h.months_to_portal.median():.1f} (n={len(h)}); application years "
                  f"{int(h.app_year.min())}-{int(h.app_year.max())}")
        print()

    agg = (d.groupby(["city", "is_adu", "label", "outcome"])
             .agg(n=("outcome", "size"), median_months_to_portal=("months_to_portal", "median"))
             .reset_index())
    agg["checked_on"] = pd.Timestamp.today().date().isoformat()
    agg.to_csv(OUT, index=False)
    print(f"Aggregates -> {OUT.relative_to(PORTAL.parent.parent)}")


if __name__ == "__main__":
    main()
