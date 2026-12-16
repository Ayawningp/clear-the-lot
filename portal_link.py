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
    prefixes = tuple(city.get("entitlement_plan_type_prefixes", []))   # none: a permit-only city
    return (bool(prefixes) and r["case_type"].startswith(prefixes)
            and r["work_class"] not in city.get("entitlement_exclude_work_classes", [])
            and r["status"] in city.get("entitlement_approved_statuses", [])
            and bool(r["completed"]))


def is_zpc(r: dict, city: dict) -> bool:
    z = city.get("zpc_rule")
    return bool(z) and r["case_type"].startswith(z["case_type_prefix"]) and r["work_class"].strip() == z["work_class"]


def zpc_roles(plans: list[dict], city: dict, root: dict | None = None) -> dict:
    """Planner checklist rows 23 and 27 (adopted 2026-12-11; plan step 16): an approved zoning plan
    check (ZPC) is the APPROVAL when no discretionary case (`zpc_rule.followup_prefixes`, excluded
    work classes left out, as row 24) is applied for at the same site within
    `zpc_rule.followup_window_days` after the ZPC was applied for; otherwise it is the START of that
    case's approval wait. Returns {record_key: "approval" | "start"} for approved ZPCs.
    ASSUMPTION: the window (365 days, team 2026-12-11) and the follow-on types."""
    z = city.get("zpc_rule")
    if not z:
        return {}
    root = root if root is not None else site_keys(plans)
    window = dt.timedelta(days=int(z["followup_window_days"]))
    skip = set(city.get("entitlement_exclude_work_classes", []))
    follow = defaultdict(list)
    for r in plans:
        if (r["case_type"].startswith(tuple(z["followup_prefixes"])) and r["work_class"] not in skip
                and r["applied"] and site_of(r, root)):
            follow[site_of(r, root)].append(_d(r["applied"]))
    roles = {}
    for r in plans:
        if not (is_zpc(r, city) and r["status"] in city.get("entitlement_approved_statuses", [])
                and r["applied"] and site_of(r, root)):
            continue
        a = _d(r["applied"])
        if any(a <= f <= a + window for f in follow[site_of(r, root)]):
            roles[r["record_key"]] = "start"
        elif r["completed"]:
            roles[r["record_key"]] = "approval"
    return roles


def approval_keys(plans: list[dict], city: dict, root: dict | None = None) -> set:
    """Record keys of every plan counted as an approved entitlement: is_entitlement(), plus ZPCs
    whose role is "approval" (zpc_roles)."""
    keys = {r["record_key"] for r in plans if is_entitlement(r, city)}
    return keys | {k for k, v in zpc_roles(plans, city, root).items() if v == "approval"}


def is_dead_permit(r: dict, city: dict) -> bool:
    """A permit that never counts: a status in `permit_dead_statuses`, or a status in
    `permit_dead_unless_issued_statuses` (Expired) with no issue date. An Expired permit that was
    issued still has a real issue date and belongs in the permit wait (planner checklist rows 26, 34
    and 38, adopted December 2, 2026)."""
    if r["status"] in city.get("permit_dead_statuses", []):
        return True
    return r["status"] in city.get("permit_dead_unless_issued_statuses", []) and not r["issued"]


def permit_starts(permits: list[dict], city: dict, root: dict | None = None) -> tuple[dict, set]:
    """Where a city files the application for a home in one record and creates the building
    permit only near issue (Costa Mesa: an "Accessory Dwelling Unit (ADU)" record, then a "New
    Single Family Dwelling" permit), the permit's wait starts at that application record.

    `permit_start_rule` in cities.json: `permit_types` (the permits that take a start),
    `start_type_prefixes` (the application records) and `lookback_days`. For each live permit of
    those types, the start is the LATEST live application record at the same site applied on or
    before the permit, at most `lookback_days` earlier. Returns ({permit key: (start date, start
    type)}, {keys of the application records used}). A used record is the same home's
    application, so it is not counted again as a housing permit. A permit with no start found
    gets no permit wait (unknown), since its own applied date is near its issue date.
    ASSUMPTION (owner decision 2026-12-15 to measure from the application record; the matching
    rule is Claude's draft, not a city definition): one earlier application at the same site
    belongs to the permit; on a lot with several homes the wrong one can be picked."""
    rule = city.get("permit_start_rule")
    if not rule:
        return {}, set()
    root = root if root is not None else site_keys(permits)
    prefixes, window = tuple(rule["start_type_prefixes"]), int(rule["lookback_days"])
    by_site = defaultdict(list)
    for r in permits:
        if r["case_type"].startswith(prefixes) and r["applied"] and not is_dead_permit(r, city) and site_of(r, root):
            by_site[site_of(r, root)].append(r)
    starts, used = {}, set()
    for p in sorted(permits, key=lambda r: r["applied"]):
        if p["case_type"] not in rule["permit_types"] or is_dead_permit(p, city) or not p["applied"]:
            continue
        a = _d(p["applied"])
        cands = [r for r in by_site.get(site_of(p, root), []) if r["record_key"] not in used
                 and 0 <= (a - _d(r["applied"])).days <= window]
        if cands:
            best = max(cands, key=lambda r: r["applied"])
            starts[p["record_key"]] = (best["applied"], best["case_type"])
            used.add(best["record_key"])
    return starts, used


def link(plans: list[dict], permits: list[dict], city: dict, today: dt.date) -> list[dict]:
    root = site_keys(plans + permits)
    approved = approval_keys(plans, city, root)
    ents = defaultdict(list)
    for r in plans:
        if r["record_key"] in approved and site_of(r, root):
            ents[site_of(r, root)].append(r["completed"])
    _, used = permit_starts(permits, city, root)
    out = []
    for p in permits:
        if p["case_type"] not in city["housing_permit_types"] or is_dead_permit(p, city) or p["record_key"] in used:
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
            types = {e["case_type"] for e in plans if e["record_key"] in approved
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
