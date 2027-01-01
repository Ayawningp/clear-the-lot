"""Check a city's APR dates against the same projects in its own permit portal.

Prototype. Reads the portal pull (data/portal/<city>_permits.csv and _plans.csv) and the
city's APR Table A2 rows from one of two places:
  * --source raw (default): data/raw/<city>_tablea2.csv, un-hashed, from --download. Ignored
    by git. Needed for the Yorba Linda address search.
  * --source sample: the committed data/sample/oc_tablea2.csv, where APN and STREET_ADDRESS are
    already reversible codes. Nothing to download (plan step 6, Laguna Beach).
Either way the join runs on reversible codes, so nothing un-hashed is written out: on the street
address when `accela.py --addresses-from` searched that address (cache/<city>/address_hits.csv),
otherwise on the parcel hash both pipelines use. Address first, because new tract homes sit in
the APR under a parcel number from before the lots were split (plan step 10).

Two checks:
  * Permits: each APR building permit date (BP_ISSUE_DT1) against the portal housing permit at
    the same address or on the same parcel with the nearest issue date.
  * Approvals (only for cities whose cities.json lists entitlement types): each APR approval
    date (ENT_APPROVE_DT1) against the approved portal entitlement on the same parcel with the
    nearest completed date. Yorba Linda's portal has no dated approvals, so it is skipped.
ASSUMPTION (team, 2026-11-15): nearest within MAX_GAP_DAYS is the same record. A parcel with
several records close together could pair the wrong two.

Run:
  python apr_compare.py --city yorba_linda --download     # fetch the APR rows, then compare
  python apr_compare.py --city yorba_linda                # compare only
  python apr_compare.py --city laguna_beach --source sample
  python apr_compare.py --city yorba_linda --pipeline      # check the ranked permit wait itself
Source: data.ca.gov APR Table A2, resource fe505d9b-8c36-42ba-ba30-08bc4f34e022 (the same
resource extract.py documents). Checked 2026-11-15.
"""
import argparse
import csv
import json
import urllib.parse
import urllib.request

import pandas as pd

from accela import addr_search_key
from clean import norm_apn
from energov import PORTAL, ROOT, load_city
from extract import _hash
from portal_link import approval_keys, is_dead_permit

RAW = ROOT / "data" / "raw"
SAMPLE = ROOT / "data" / "sample" / "oc_tablea2.csv"
A2_RESOURCE = "fe505d9b-8c36-42ba-ba30-08bc4f34e022"
API = "https://data.ca.gov/api/3/action/datastore_search?"
MAX_GAP_DAYS = 400
MIN_YEAR = 2023


def download(city_key: str, city: dict) -> None:
    """One city's rows through the documented data.ca.gov API: a few small requests."""
    rows, offset = [], 0
    while True:
        q = urllib.parse.urlencode({"resource_id": A2_RESOURCE, "limit": 1000, "offset": offset,
                                    "filters": json.dumps({"JURIS_NAME": city["name"].upper()})})
        req = urllib.request.Request(API + q, headers={"User-Agent": "research prototype"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            batch = json.load(resp)["result"]["records"]
        rows += batch
        offset += len(batch)
        if len(batch) < 1000:
            break
    if not rows:
        raise SystemExit(f"No APR rows for JURIS_NAME = {city['name'].upper()}.")
    RAW.mkdir(parents=True, exist_ok=True)
    with open(RAW / f"{city_key}_tablea2.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} APR Table A2 rows -> data/raw/{city_key}_tablea2.csv (not committed)")


def load_apr(city_key: str, source: str) -> pd.DataFrame:
    """The city's APR rows with apn_key and addr_key (reversible codes) and parsed dates."""
    if source == "sample":
        apr = pd.read_csv(SAMPLE, dtype=str, keep_default_na=False)
        apr = apr[apr.JURIS_NAME.str.strip().str.upper() == load_city(city_key)["name"].upper()].copy()
        apr["apn_key"], apr["addr_key"] = apr.APN, apr.STREET_ADDRESS  # already hashed
    else:
        apr = pd.read_csv(RAW / f"{city_key}_tablea2.csv", dtype=str).fillna("")
        apr["apn_key"] = apr.APN.map(lambda a: _hash(norm_apn(a), digits_only=True))
        apr["addr_key"] = apr.STREET_ADDRESS.map(addr_search_key)
    apr = apr[(apr.apn_key != "") | (apr.addr_key != "")]
    for col in ("BP_ISSUE_DT1", "ENT_APPROVE_DT1"):
        apr[col] = pd.to_datetime(apr[col].str[:10], errors="coerce")
    return apr


def nearest(candidates: pd.DataFrame, col: str, date) -> pd.Series | None:
    c = candidates[candidates[col].notna()]
    if c.empty:
        return None
    c = c.assign(gap=(c[col] - date).dt.days.abs()).sort_values("gap").iloc[0]
    return c if c.gap <= MAX_GAP_DAYS else None


def check_types(city: dict) -> list[str]:
    """Permit types the APR check pairs with: the housing types plus `apr_check_permit_types`."""
    return list(city.get("housing_permit_types", [])) + list(city.get("apr_check_permit_types", []))


def compare(city_key: str, source: str = "raw") -> pd.DataFrame:
    portal = pd.read_csv(PORTAL / f"{city_key}_permits.csv", dtype=str).fillna("")
    city = load_city(city_key)
    # Housing permits only (types and dead statuses from cities.json): an APR permit must not
    # pair with a reroof or a fence on the same parcel. `apr_check_permit_types` adds types used
    # for this check only, never for the portal ranking (Huntington Beach's 'Residential Combo'
    # mixes ADUs and houses with remodels; owner decision, 2026-12-14).
    portal = portal[portal.case_type.isin(check_types(city))
                    & ~portal.apply(lambda r: is_dead_permit(r, city), axis=1)]
    portal = portal[(portal.apn_key != "") | (portal.addr_key != "")]
    for col in ("applied", "issued"):
        portal[col] = pd.to_datetime(portal[col], errors="coerce")
    apr = load_apr(city_key, source)
    hits_f = PORTAL / "cache" / city_key / "address_hits.csv"
    hits = (pd.read_csv(hits_f, dtype=str) if hits_f.exists()
            else pd.DataFrame(columns=["search_addr_key", "record_key"]))
    by_addr = hits.groupby("search_addr_key").record_key.apply(set).to_dict()
    permits = apr[apr.BP_ISSUE_DT1.notna() & (apr.YEAR.astype(int) >= MIN_YEAR)]
    # Tract homes share a parcel number and a permit date, so the address is part of the key.
    permits = permits.drop_duplicates(["apn_key", "addr_key", "BP_ISSUE_DT1"])
    out = []
    for _, r in permits.iterrows():
        best = None
        for joined, c in (("address", portal[portal.record_key.isin(by_addr.get(r.addr_key, set()))]),
                          ("parcel", portal[(portal.apn_key != "") & (portal.apn_key == r.apn_key)])):
            best = nearest(c, "issued", r.BP_ISSUE_DT1)
            if best is not None:
                break
        if best is None:
            continue
        c = best
        # Last approval the APR lists on the parcel on or before its permit date.
        ent = apr[(apr.apn_key == r.apn_key) & (apr.ENT_APPROVE_DT1 <= r.BP_ISSUE_DT1)].ENT_APPROVE_DT1.max()
        out.append({"record_key": c.record_key, "joined_on": joined, "unit_cat": r.UNIT_CAT,
                    "tenure": r.TENURE, "apr_approved": ent, "apr_permit": r.BP_ISSUE_DT1,
                    "portal_applied": c.applied, "portal_issued": c.issued})
    m = pd.DataFrame(out, columns=["record_key", "joined_on", "unit_cat", "tenure", "apr_approved",
                                   "apr_permit", "portal_applied", "portal_issued"]).drop_duplicates("record_key")
    months = lambda days: round(days.median() / 30.44, 1)
    diff = (m.apr_permit - m.portal_issued).dt.days
    print(f"PERMITS. APR permit dates since {MIN_YEAR}: {len(permits)}; with a portal permit on the "
          f"parcel: {permits.apn_key.isin(portal.apn_key).sum()}; matched: {len(m)}")
    if len(m):
        print(f"  by unit type: {m.unit_cat.value_counts().to_dict()}; "
              f"joined on: {m.joined_on.value_counts().to_dict()}")
        print(f"  APR permit date = portal issue date: {(diff == 0).sum()} of {len(m)} "
              f"(within 7 days: {(diff.abs() <= 7).sum()}; within 30: {(diff.abs() <= 30).sum()})")
        print(f"  APR permit date = portal applied date: {((m.apr_permit - m.portal_applied).dt.days == 0).sum()}")
        e = m[m.apr_approved.notna()]
        print(f"  with an APR approval date: {len(e)}")
        if len(e):
            print(f"    approval -> permit, APR dates:        {months((e.apr_permit - e.apr_approved).dt.days)} months")
            print(f"    approval -> permit, portal issue:     {months((e.portal_issued - e.apr_approved).dt.days)} months")
            print(f"    approval -> building application:     {months((e.portal_applied - e.apr_approved).dt.days)} months")
            print(f"    building application -> issue:        {months((e.portal_issued - e.portal_applied).dt.days)} months")
    path = PORTAL / "cache" / city_key / "apr_compare.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    m.to_csv(path, index=False)
    print(f"-> {path.relative_to(ROOT)} (not committed)")
    compare_approvals(city_key, apr)
    return m


def compare_approvals(city_key: str, apr: pd.DataFrame) -> pd.DataFrame | None:
    """APR approval dates against the portal's approved entitlement plans on the same parcel."""
    city = load_city(city_key)
    plans_f = PORTAL / f"{city_key}_plans.csv"
    if not city.get("entitlement_plan_type_prefixes") or not plans_f.exists():
        print("APPROVALS. Skipped: no entitlement types for this city in cities.json.")
        return None
    plans = pd.read_csv(plans_f, dtype=str).fillna("")
    approved = approval_keys(plans.to_dict("records"), city)
    ent = plans.record_key.isin(approved)
    plans = plans[ent & (plans.apn_key != "")]
    plans = plans.assign(completed=pd.to_datetime(plans.completed, errors="coerce"),
                         applied=pd.to_datetime(plans.applied, errors="coerce"))
    ents = apr[apr.ENT_APPROVE_DT1.notna() & (apr.ENT_APPROVE_DT1 >= f"{MIN_YEAR}-01-01")]
    ents = ents.drop_duplicates(["apn_key", "ENT_APPROVE_DT1"])
    out = []
    for _, r in ents.iterrows():
        c = nearest(plans[plans.apn_key == r.apn_key], "completed", r.ENT_APPROVE_DT1)
        if c is not None:
            out.append({"record_key": c.record_key, "case_type": c.case_type, "unit_cat": r.UNIT_CAT,
                        "apr_approved": r.ENT_APPROVE_DT1, "portal_completed": c.completed,
                        "portal_applied": c.applied})
    m = pd.DataFrame(out, columns=["record_key", "case_type", "unit_cat", "apr_approved",
                                   "portal_completed", "portal_applied"])
    print(f"APPROVALS. APR approval dates since {MIN_YEAR}: {len(ents)}; with an approved portal "
          f"entitlement on the parcel: {ents.apn_key.isin(plans.apn_key).sum()}; matched: {len(m)}")
    if len(m):
        # Only here: with no matches the columns are empty objects, not dates (Laguna Hills).
        diff = (m.apr_approved - m.portal_completed).dt.days
        print(f"  by unit type: {m.unit_cat.value_counts().to_dict()}")
        print(f"  APR approval date = portal completed date: {(diff == 0).sum()} of {len(m)} "
              f"(within 7 days: {(diff.abs() <= 7).sum()}; within 30: {(diff.abs() <= 30).sum()})")
        print(f"  APR minus portal, days: median {diff.median():.0f}, middle half "
              f"{diff.quantile(.25):.0f} to {diff.quantile(.75):.0f}")
        print(f"  matched portal types: {m.case_type.str.split(' - ').str[0].value_counts().to_dict()}")
    path = PORTAL / "cache" / city_key / "apr_compare_approvals.csv"
    m.to_csv(path, index=False)
    print(f"-> {path.relative_to(ROOT)} (not committed)")
    return m


def check_pipeline(city_key: str, include_adus: bool | None = None) -> pd.DataFrame:
    """Check the permit wait the ranking actually uses (pipeline.build(1, 200), approval ->
    building permit) against the portal: for each of the city's projects in that stage, the
    portal housing permit on the same parcel with the issue date nearest the APR permit date.
    Recomputes the batch median with the portal's issue date where one matched. Joins on the
    parcel hash only; the committed sample is already hashed."""
    import numpy as np
    from pipeline import build
    from timelines import DAYS_PER_MONTH, batches, durations

    city = load_city(city_key)
    portal = pd.read_csv(PORTAL / f"{city_key}_permits.csv", dtype=str).fillna("")
    portal = portal[portal.case_type.isin(check_types(city)) & (portal.apn_key != "")]
    portal = portal.assign(issued=pd.to_datetime(portal.issued, errors="coerce"),
                           applied=pd.to_datetime(portal.applied, errors="coerce"))
    from stitch import INCLUDE_ADUS
    include_adus = INCLUDE_ADUS if include_adus is None else include_adus
    projects = build(1, 200, include_adus=include_adus)["projects"]
    projects = projects[projects.city == city["name"].upper()]
    d = durations(projects)
    d = d[d.stage == "ent_bp"].merge(projects[["project_id", "apn_norm", "bp_date", "unit_cat"]],
                                     on="project_id")
    rows = []
    for _, r in d.iterrows():
        on_parcel = portal[portal.apn_key == r.apn_norm]
        row = {"project_id": r.project_id, "unit_cat": r.unit_cat, "start_date": r.start_date,
               "apr_permit": r.bp_date, "apr_months": r.months, "still_waiting": r.still_waiting,
               "portal_permits_on_parcel": len(on_parcel), "portal_issued": pd.NaT,
               "portal_applied": pd.NaT}
        if pd.notna(r.bp_date):
            c = nearest(on_parcel, "issued", r.bp_date)
        else:  # APR shows no permit: did the portal issue one after the approval?
            later = on_parcel[on_parcel.issued >= r.start_date]
            c = later.sort_values("issued").iloc[0] if len(later) else None
        if c is not None:
            row.update(portal_issued=c.issued, portal_applied=c.applied, status=c.status)
        rows.append(row)
    m = pd.DataFrame(rows)
    m["portal_months"] = (m.portal_issued - m.start_date).dt.days / DAYS_PER_MONTH
    fin = m[m.apr_months.notna()]
    hit = fin[fin.portal_issued.notna()]
    diff = (hit.apr_permit - hit.portal_issued).dt.days
    print(f"{city['name']}, approval -> building permit, as ranked "
          f"({'owner non-ADU + all ADUs' if include_adus else 'owner, non-ADU'}, 1-200 units):")
    if city.get("portal_check_label"):
        print(f"  portal permits: {city['portal_check_label']}")
    print(f"  finished projects: {len(fin)}; portal housing permit on the parcel: "
          f"{(fin.portal_permits_on_parcel > 0).sum()}; matched within {MAX_GAP_DAYS} days: {len(hit)}")
    if len(hit):
        print(f"  APR permit date = portal issue date: {(diff == 0).sum()} of {len(hit)} "
              f"(within 7 days: {(diff.abs() <= 7).sum()}); by permit year: "
              f"{hit.apr_permit.dt.year.value_counts().sort_index().to_dict()}")
        print(f"  APR permit date = portal applied date: {((hit.apr_permit - hit.portal_applied).dt.days == 0).sum()}")
    # Same batching as the ranking, with the portal issue date swapped in where it matched.
    swap = fin.assign(months=fin.portal_months.where(fin.portal_issued.notna(), fin.apr_months),
                      stage="ent_bp", city=city["name"].upper(), order_excluded=False)
    for label, frame in (("APR dates", fin.assign(months=fin.apr_months, stage="ent_bp",
                                                  city=city["name"].upper(), order_excluded=False)),
                         ("portal issue date where matched", swap)):
        b = batches(frame)
        v = b.months.dropna()
        print(f"  median, {label}: {np.median(v):.1f} months ({len(v)} batches)")
    if len(hit):
        hb = batches(hit.assign(months=hit.apr_months, stage="ent_bp", city="x", order_excluded=False)).months
        pb = batches(hit.assign(months=hit.portal_months, stage="ent_bp", city="x", order_excluded=False)).months
        print(f"  matched projects only: APR {np.median(hb):.1f} vs portal {np.median(pb):.1f} months "
              f"({len(hb)} batches)")
    w = m[m.still_waiting]
    print(f"  APR 'still waiting' projects: {len(w)}; portal shows a housing permit issued after the "
          f"approval for {w.portal_issued.notna().sum()}")
    path = PORTAL / "cache" / city_key / "pipeline_check.csv"
    m.drop(columns=["project_id"]).to_csv(path, index=False)
    print(f"-> {path.relative_to(ROOT)} (not committed)")

    # Approval dates, where the portal has dated approvals (Laguna Beach yes, Yorba Linda no).
    ent_same = ent_matched = ent_checked = None
    plans_f = PORTAL / f"{city_key}_plans.csv"
    if city.get("entitlement_plan_type_prefixes") and plans_f.exists():
        plans = pd.read_csv(plans_f, dtype=str).fillna("")
        ok = plans.record_key.isin(approval_keys(plans.to_dict("records"), city))
        plans = plans[ok & (plans.apn_key != "")].assign(
            completed=lambda x: pd.to_datetime(x.completed, errors="coerce"))
        ents = projects[projects.ent_date.notna() & (projects.apn_norm != "")]
        diffs = []
        for _, r in ents.iterrows():
            c = nearest(plans[plans.apn_key == r.apn_norm], "completed", r.ent_date)
            if c is not None:
                diffs.append((r.ent_date - c.completed).days)
        diffs = pd.Series(diffs, dtype=float)
        ent_checked, ent_matched, ent_same = len(ents), len(diffs), int((diffs == 0).sum())
        print(f"  APPROVALS, ranked projects with an APR approval date: {len(ents)}; matched to an approved "
              f"portal entitlement within {MAX_GAP_DAYS} days: {len(diffs)}; same day: {ent_same}; "
              f"within 30 days: {int((diffs.abs() <= 30).sum())}")
    else:
        print("  APPROVALS: not checked (the portal has no dated approvals for this city).")

    # Step 13: one summary row per city, aggregates only, so it can be published.
    summary = {"city": city["name"], "includes_adus": include_adus, "checked_on": pd.Timestamp.today().date().isoformat(),
               "permit_wait_finished": len(fin), "permits_found_in_portal": len(hit),
               "permit_dates_same_day": int((diff == 0).sum()) if len(hit) else 0,
               "median_ranked_apr": round(float(np.median(batches(fin.assign(
                   months=fin.apr_months, stage="s", city="x", order_excluded=False)).months.dropna())), 1),
               "median_found_apr": round(float(np.median(hb)), 1) if len(hit) else None,
               "median_found_portal": round(float(np.median(pb)), 1) if len(hit) else None,
               "apr_still_waiting": len(w), "still_waiting_with_portal_permit": int(w.portal_issued.notna().sum()),
               "approvals_checked": ent_checked, "approvals_found": ent_matched, "approval_dates_same_day": ent_same}
    vf = PORTAL / "verification.csv"
    table = pd.read_csv(vf, dtype=str) if vf.exists() else pd.DataFrame()
    if len(table) and "includes_adus" not in table:
        table.insert(1, "includes_adus", "False")  # rows checked before ADUs counted (2026-11-17)
    same = ((table.city == city["name"]) & (table.includes_adus == str(include_adus))) if len(table) else None
    table = pd.concat([table[~same] if len(table) else table, pd.DataFrame([summary]).astype(str)],
                      ignore_index=True)
    table.to_csv(vf, index=False)
    print(f"-> {vf.relative_to(ROOT)} (one row per city; aggregates only)")
    return m


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--city", required=True)
    p.add_argument("--source", choices=["raw", "sample"], default="raw",
                   help="raw: data/raw/<city>_tablea2.csv (un-hashed); sample: the committed hashed sample")
    p.add_argument("--download", action="store_true", help="fetch the city's APR rows first (raw only)")
    p.add_argument("--pipeline", action="store_true", help="check the ranked permit wait itself")
    p.add_argument("--no-adus", action="store_true", help="with --pipeline: rank without ADUs")
    a = p.parse_args()
    if a.pipeline:
        check_pipeline(a.city, include_adus=False if a.no_adus else None)
        raise SystemExit
    if a.download:
        download(a.city, load_city(a.city))
    compare(a.city, a.source)
