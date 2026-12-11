"""Check the same-day rule (planner checklist row 14) against the cities' own portals.

Prototype. Reads only files already on disk; sends no request to any portal.

stitch.drop_same_day_rows() drops APR rows that give two stages on the same day (approval and
permit, or permit and occupancy) in reports where such rows are common (thresholds are an
ASSUMPTION). Here every same-day row in a portal city, dropped or not, is joined by parcel hash to
the housing permit in that city's portal pull whose issue date is nearest the APR permit date
(within apr_compare.MAX_GAP_DAYS, the same join as apr_compare.py), and the portal's dates are read:

  approval = permit rows: the portal permit's applied and issued dates. If the permit was applied
      for months before the APR's "approval" date, review time existed and the APR's approval
      date is not when the project started waiting on the city. Where the portal has entitlement
      plans (Laguna Beach, Seal Beach), the latest approved one on the parcel before the permit
      is shown too.
  permit = occupancy rows: the portal permit's issued and finaled dates.

Prints and writes aggregates only (data/portal/same_day_check.csv): no parcel, address or record
number. Uses every portal pull on this machine, including those whose rows stay out of git.

ASSUMPTION: housing types and dead statuses come from cities.json, not yet reviewed by a planner.
Whether an ADU's approval can lawfully be the building permit itself is for the planner (row 14);
this check only shows what the portal dates say.

Run: python same_day_check.py
"""
import json

import pandas as pd

from apr_compare import MAX_GAP_DAYS
from clean import clean_a2
from pipeline import PORTAL, load_raw
from portal_link import is_entitlement
from stitch import INCLUDE_ADUS, _same_day, ranked_rows, same_day_reports

OUT = PORTAL / "same_day_check.csv"
MONTH = 30.4375


def portal_permits(key: str, c: dict) -> pd.DataFrame:
    p = pd.read_csv(PORTAL / f"{key}_permits.csv", dtype=str).fillna("")
    p = p[p.case_type.isin(c.get("housing_permit_types", []))
          & ~p.status.isin(c.get("permit_dead_statuses", [])) & (p.apn_key != "")]
    for col in ("applied", "issued", "finaled"):
        p[col] = pd.to_datetime(p[col], errors="coerce")
    return p


def portal_approvals(key: str, c: dict) -> pd.Series:
    """apn_key -> sorted list of approved entitlement dates (EnerGov cities with a type list)."""
    f = PORTAL / f"{key}_plans.csv"
    if not f.exists() or not c.get("entitlement_plan_type_prefixes"):
        return pd.Series(dtype=object)
    p = pd.read_csv(f, dtype=str).fillna("")
    ok = pd.Series([is_entitlement(r, c) for r in p.to_dict("records")], index=p.index, dtype=bool)
    p = p[ok & (p.apn_key != "")]
    return p.assign(d=pd.to_datetime(p.completed, errors="coerce")).dropna(subset=["d"]) \
            .groupby("apn_key")["d"].apply(sorted)


def main():
    cities = {k: v for k, v in json.loads((PORTAL / "cities.json").read_text(encoding="utf-8")).items()
              if not k.startswith("_") and (PORTAL / f"{k}_permits.csv").exists()}
    _, a2 = load_raw()
    rows = ranked_rows(clean_a2(a2), INCLUDE_ADUS)
    flagged = same_day_reports(rows)
    flagged = set(map(tuple, flagged.loc[flagged.flagged, ["city", "year"]].to_numpy()))
    _, same = _same_day(rows)
    sd = rows[same].copy()
    sd["kind"] = (sd.ent_date == sd.bp_date).map({True: "approval=permit", False: "permit=occupancy"})
    sd["dropped"] = [(c, y) in flagged for c, y in zip(sd.city, sd.year)]

    out = []
    for key, c in cities.items():
        s = sd[sd.city.str.upper() == c["name"].upper()]
        if s.empty:
            continue
        permits, approvals = portal_permits(key, c), portal_approvals(key, c)
        for r in s.itertuples():
            rec = {"city": c["name"], "year": r.year, "dropped": r.dropped, "kind": r.kind,
                   "is_adu": r.UNIT_CAT == "ADU", "found": False}
            cand = permits[permits.apn_key == r.apn_norm].dropna(subset=["issued"])
            if not cand.empty:
                gap = (cand.issued - r.bp_date).dt.days.abs()
                if gap.min() <= MAX_GAP_DAYS:
                    p = cand.loc[gap.idxmin()]
                    rec.update(found=True, issue_diff_days=(p.issued - r.bp_date).days,
                               applied_to_issued_m=(p.issued - p.applied).days / MONTH,
                               applied_before_apr_approval_m=(r.ent_date - p.applied).days / MONTH
                               if r.kind == "approval=permit" else float("nan"),
                               issued_to_finaled_m=(p.finaled - p.issued).days / MONTH)
                    ents = [d for d in approvals.get(r.apn_norm, []) if d <= p.issued]
                    if r.kind == "approval=permit" and ents:
                        rec["portal_approval_before_issue_m"] = (p.issued - ents[-1]).days / MONTH
            out.append(rec)
    d = pd.DataFrame(out)
    if d.empty:
        print("No same-day rows in any portal city.")
        return
    for col in ("issue_diff_days", "applied_to_issued_m", "applied_before_apr_approval_m",
                "issued_to_finaled_m", "portal_approval_before_issue_m"):
        if col not in d:
            d[col] = float("nan")

    def summary(g):
        f = g[g.found]
        return pd.Series({
            "rows": len(g), "found_in_portal": len(f),
            "permit_date_same": int((f.issue_diff_days == 0).sum()),
            "permit_date_within_7d": int((f.issue_diff_days.abs() <= 7).sum()),
            "median_applied_to_issued_m": f.applied_to_issued_m.median(),
            "applied_1m_plus_before_apr_approval": int((f.applied_before_apr_approval_m >= 1).sum()),
            "median_applied_before_apr_approval_m": f.applied_before_apr_approval_m.median(),
            "with_portal_approval": int(f.portal_approval_before_issue_m.notna().sum()),
            "median_portal_approval_to_issue_m": f.portal_approval_before_issue_m.median(),
            "median_issued_to_finaled_m": f.issued_to_finaled_m.median(),
            "finaled_same_day": int((f.issued_to_finaled_m == 0).sum()),
        })

    agg = d.groupby(["city", "dropped", "kind", "is_adu"]).apply(summary, include_groups=False).reset_index()
    agg["checked_on"] = pd.Timestamp.today().date().isoformat()
    pd.set_option("display.width", 250)
    print("APR same-day rows in portal cities, against the city's own permit records.\n")
    print(agg.drop(columns="checked_on").round(1).to_string(index=False))
    agg.round(2).to_csv(OUT, index=False)
    print(f"\nAggregates -> {OUT.relative_to(PORTAL.parent.parent)}")


if __name__ == "__main__":
    main()
