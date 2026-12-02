"""Link entitlement approvals to housing building permits on the same parcel, using the
rows energov.py pulled from a city's public permit portal.

Prototype, not legal or financial advice. A long wait here does not prove the city caused
it: the portal can't separate city delay from applicant delay.

Every rule below is an ASSUMPTION made by the team. None is a city or HCD definition.
  * Which plan types count as entitlements, which statuses count as approved, and which
    permit types count as housing: the lists in data/portal/cities.json.
  * "Entitlement date" = the plan record's `completed` date. What the city means by that
    date is unknown.
  * A permit is linked to every approved entitlement at the same SITE that completed on or
    before the permit was issued (or before today, if it has not been issued), and no more
    than MAX_LOOKBACK_DAYS before the building permit was applied for. A site is every address and parcel key that any record
    connects (site_keys(), shared with portal_master.py), so a lot before and after a split, or
    a house and its ADU address, stay together. Nothing in the search results says which
    entitlement belongs to which permit, so an unrelated earlier approval at the same site can
    be linked by mistake; the look-back limit keeps that from reaching back years.
  * Headline wait = LAST such entitlement -> permit issued, following HCD's "completed
    entitlement" (all approvals received). The FIRST entitlement date is kept too.

Run:  python portal_link.py --city laguna_beach
"""
import argparse
import csv
import datetime as dt
import statistics
from collections import defaultdict

from energov import PORTAL, ROOT, load_city, read_csv

# ASSUMPTION (team, 2026-11-17): an entitlement links to a permit only if it completed at most
# this many days before the building permit was APPLIED for. Anchored on the application, not
# on today, so a permit still waiting does not lose its approval as time passes. Chosen from
# the data, not from a city rule: in Laguna Beach's pull (applied 2023-01 to 2026-10), with no
# limit, approval -> permit application was 90 days at the median, 818 at the 99th percentile
# and 830 at most, so 3 years cuts nothing today and stops links reaching back further. How
# long a Laguna Beach entitlement stays valid is unknown; a planner should set this (step 9).
MAX_LOOKBACK_DAYS = 1096

OUT_FIELDS = ["permit_key", "permit_type", "site_key", "outcome", "n_entitlements",
              "entitlement_types", "ent_first", "ent_last", "permit_applied", "permit_issued",
              "days_last_ent_to_issue", "days_first_ent_to_issue", "days_waiting_so_far"]


def _d(s):
    return dt.date.fromisoformat(s) if s else None


def parcel(r: dict) -> str:
    """Parcel number hash, or the address hash when the portal has no parcel number."""
    return r["apn_key"] or r["addr_key"]


def site_keys(rows: list[dict]) -> dict:
    """Map every address key and parcel key to its site (connected group of keys)."""
    parent = {}

    def find(k):
        parent.setdefault(k, k)
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    for r in rows:
        keys = [k for k in (r["addr_key"], r["apn_key"]) if k]
        for k in keys:
            find(k)
        if len(keys) == 2:
            x, y = find(keys[0]), find(keys[1])
            if x != y:
                parent[max(x, y)] = min(x, y)  # smallest key is the root: stable across runs
    return {k: find(k) for k in parent}


def site_of(r: dict, root: dict) -> str:
    k = r["addr_key"] or r["apn_key"]
    return "S" + root[k] if k else ""


def linkable(completed: list[str], cutoff: str, applied: str) -> list[str]:
    """Approval dates that may link to a permit: on or before `cutoff` (its issued date, or
    today) and no more than MAX_LOOKBACK_DAYS before `applied` (its application date; the
    cutoff when that is blank). Sorted, oldest first."""
    anchor = dt.date.fromisoformat(applied or cutoff)
    earliest = (anchor - dt.timedelta(days=MAX_LOOKBACK_DAYS)).isoformat()
    return sorted(d for d in completed if earliest <= d <= cutoff)


def is_entitlement(r: dict, city: dict) -> bool:
    return (r["case_type"].startswith(tuple(city["entitlement_plan_type_prefixes"]))
            and r["work_class"] not in city["entitlement_exclude_work_classes"]
            and r["status"] in city["entitlement_approved_statuses"]
            and bool(r["completed"]))


def is_dead_permit(r: dict, city: dict) -> bool:
    """A permit that never counts: a status in `permit_dead_statuses`, or a status in
    `permit_dead_unless_issued_statuses` (Expired) with no issue date. An Expired permit that was
    issued still has a real issue date and belongs in the permit wait (planner checklist rows 26, 34
    and 38, adopted December 2, 2026)."""
    if r["status"] in city.get("permit_dead_statuses", []):
        return True
    return r["status"] in city.get("permit_dead_unless_issued_statuses", []) and not r["issued"]


def link(plans: list[dict], permits: list[dict], city: dict, today: dt.date) -> list[dict]:
    root = site_keys(plans + permits)
    ents = defaultdict(list)
    for r in plans:
        if is_entitlement(r, city) and site_of(r, root):
            ents[site_of(r, root)].append(r["completed"])
    out = []
    for p in permits:
        if p["case_type"] not in city["housing_permit_types"] or is_dead_permit(p, city):
            continue
        issued = _d(p["issued"])
        site = site_of(p, root)
        found = linkable(ents.get(site, []), p["issued"] or today.isoformat(), p["applied"])
        row = dict.fromkeys(OUT_FIELDS, "")
        row.update(permit_key=p["record_key"], permit_type=p["case_type"], site_key=site,
                   permit_applied=p["applied"], permit_issued=p["issued"], n_entitlements=len(found))
        if not found:
            row["outcome"] = "no entitlement found"
        else:
            first, last = _d(found[0]), _d(found[-1])
            types = {e["case_type"] for e in plans if is_entitlement(e, city)
                     and site_of(e, root) == site and e["completed"] in found}
            row.update(ent_first=first.isoformat(), ent_last=last.isoformat(),
                       entitlement_types="; ".join(sorted(types)))
            if issued:
                row.update(outcome="issued", days_last_ent_to_issue=(issued - last).days,
                           days_first_ent_to_issue=(issued - first).days)
            else:
                row.update(outcome="no permit issued yet", days_waiting_so_far=(today - last).days)
        out.append(row)
    return out


def summarize(rows: list[dict]) -> list[str]:
    lines = [f"{'permit type':44s} {'permits':>7s} {'linked+issued':>13s} {'median mo':>9s} "
             f"{'middle half (mo)':>17s} {'waiting':>7s} {'no ent.':>7s}"]
    groups = defaultdict(list)
    for r in rows:
        groups[r["permit_type"]].append(r)
        groups["ALL HOUSING TYPES"].append(r)
    for name, rs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        mo = sorted(r["days_last_ent_to_issue"] / 30.44 for r in rs if r["outcome"] == "issued")
        waiting = sum(r["outcome"] == "no permit issued yet" for r in rs)
        none = sum(r["outcome"] == "no entitlement found" for r in rs)
        if len(mo) >= 2:
            q = statistics.quantiles(mo, n=4, method="inclusive")
            med, mid = f"{statistics.median(mo):9.1f}", f"{q[0]:6.1f} to {q[2]:5.1f}"
        elif mo:
            med, mid = f"{mo[0]:9.1f}", "n/a"
        else:
            med, mid = "unknown", "n/a"
        lines.append(f"{name[:44]:44s} {len(rs):7d} {len(mo):13d} {med:>9s} {mid:>17s} {waiting:7d} {none:7d}")
    return lines


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--city", required=True)
    a = ap.parse_args()
    city = load_city(a.city)
    for k in ("entitlement_plan_type_prefixes", "entitlement_approved_statuses", "housing_permit_types"):
        if not city.get(k):
            raise SystemExit(f"cities.json: '{k}' is empty for {a.city}. Run energov.py --list-types and fill it.")
    plans = read_csv(PORTAL / f"{a.city}_plans.csv")
    permits = read_csv(PORTAL / f"{a.city}_permits.csv")
    rows = link(plans, permits, city, dt.date.today())
    out = PORTAL / f"{a.city}_ent_to_permit.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=OUT_FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"{city['name']}: entitlement -> building permit (ASSUMPTION-based link; see file header)")
    print(f"Plans {len(plans)}, permits {len(permits)}, housing permits considered {len(rows)}")
    print("\n".join(summarize(rows)))
    print(f"-> {out.relative_to(ROOT)}")
