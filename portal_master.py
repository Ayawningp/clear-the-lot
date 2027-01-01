"""Merge a city's pulled plans and permits into one master CSV, grouped by site, so every
dated step at a property can be read top to bottom.

A site is every address key and parcel key that any record connects. If one record has
address A on parcel P and another has address B on parcel P, then A, B and P are one site.
This keeps a main house and its ADU address, or a lot before and after a split, together.
ASSUMPTION: a shared address or parcel means the same property. That can over-merge, for
example a large multi-unit parcel or a wrongly entered parcel number chaining sites
together; `site_addresses` and `site_parcels` show how many keys each site joined, so big
ones can be checked.

Housing only. The file keeps a record when BOTH are true:
  * its site has at least one housing record: a permit whose type is in `housing_permit_types`
    or a plan whose type starts with one of `housing_plan_type_prefixes` (cities.json);
  * the record itself is a housing permit or an entitlement-type plan (any status, so
    applications still in process stay visible).
Reroofs, electrical, plumbing, remodels, additions, plan checks and every record at a site with
no housing record are dropped. ASSUMPTION: this is the team's reading of "housing relevant".
Known gap: an entitlement for a new home whose building permit has not been applied for yet
looks the same as design review for a deck, so it is dropped until the permit appears. The
unfiltered records stay in the plans and permits CSVs.

One row per portal record. Rows are sorted by site, then by applied date. `site_seq` numbers
the records at a site in that order and `site_records` is how many it has in this file. All keys are
reversible codes (extract._hash), so the file stays git-ignored; no address or parcel number is stored. Records the portal lists with neither
an address nor a parcel keep a blank site key and sort last.

Durations (days; blank when a date is missing or the row is the wrong kind):
  * `days_apply_to_approval`: plans only, applied -> completed. `is_entitlement` says whether
    the plan counts as an approved entitlement under the lists in data/portal/cities.json.
  * `zpc_role`: for an approved zoning plan check, "approval" or "start" (portal_link.zpc_roles,
    planner checklist rows 23 and 27). A ZPC that is an approval counts as an approved entitlement.
  * `days_start_to_approval`: approved entitlements only, `approval_wait_start` -> completed. The
    start is the latest ZPC "start" on the site applied for at most the rule's window before the
    case, else the case's own application date.
  * `days_apply_to_issue`: permits only, applied -> issued; where the city has a
    `permit_start_rule` (portal_link.permit_starts; Costa Mesa), from `permit_wait_start`, the
    application record's date, to issued, and blank when no application record is found.
    `permit_start_type` names that record's type. The application record itself is then not a
    housing permit (`is_housing_permit` "no"), so a home is not counted twice.
  * `days_approval_to_permit`: housing permits only (`is_housing_permit`), from
    `approval_date` -> issued. `approval_date` is the LAST approved entitlement completed at
    the same site on or before the permit was issued (or before today if not yet issued).
ASSUMPTION: the same team-made rules as portal_link.py, which uses the same sites and the same
look-back limit (MAX_LOOKBACK_DAYS), so the two files give the same counts. An unrelated earlier
approval at the same site can be picked up by mistake.

Untyped permits (Garden Grove, owner's rule of December 15, 2026): when
data/portal/<city>_permits_untyped.csv exists (ggpermits.py --untyped), its rows join the permits.
Their case type is "Untyped" and their work class the APR's unit type; they count as housing
permits like a listed housing type (the city's dead statuses still apply). They are matched to the
APR by date, so apr_compare.py reads only <city>_permits.csv and never sees them.

Run:  python portal_master.py --city laguna_beach
"""
import argparse
import csv
import datetime as dt
from collections import Counter, defaultdict

from energov import PORTAL, ROOT, load_city, read_csv
from portal_link import approval_keys, is_dead_permit, linkable, permit_starts, site_keys, zpc_roles

UNTYPED_CASE = "Untyped"   # ggpermits.UNTYPED_CASE: an untyped permit on the APR date


def is_housing_type(case_type: str, city: dict) -> bool:
    return case_type in city["housing_permit_types"] or case_type == UNTYPED_CASE


FIELDS = ["site_key", "site_seq", "site_records", "site_addresses", "site_parcels", "addr_key",
          "apn_key", "module", "case_type", "work_class", "status", "applied", "completed",
          "issued", "finaled", "expires", "is_entitlement", "days_apply_to_approval",
          "zpc_role", "approval_wait_start", "days_start_to_approval",
          "is_housing_permit", "permit_wait_start", "permit_start_type", "days_apply_to_issue", "approval_date",
          "days_approval_to_permit", "record_key"]


def _days(start: str, end: str):
    if not start or not end:
        return ""
    return (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days


def add_durations(rows: list[dict], city: dict, today: dt.date) -> None:
    """Fill the duration columns in place. Rows must already carry `site_key`."""
    approvals = defaultdict(list)  # site -> completed dates of approved entitlements
    plans = [r for r in rows if r["module"] == "plans"]
    root = site_keys(rows)
    roles = zpc_roles(plans, city, root)
    pstarts, pused = permit_starts([r for r in rows if r["module"] == "permits"], city, root)
    rule_types = set(city.get("permit_start_rule", {}).get("permit_types", []))
    approved = approval_keys(plans, city, root)
    # ZPC starts by site, for the approval wait of the discretionary case that follows (rows 23, 27)
    starts = defaultdict(list)
    for r in plans:
        if roles.get(r["record_key"]) == "start" and r["site_key"]:
            starts[r["site_key"]].append(r["applied"])
    window = int(city.get("zpc_rule", {}).get("followup_window_days", 0))
    for r in rows:
        plan = r["module"] == "plans"
        ent = plan and r["record_key"] in approved
        r["is_entitlement"] = ("yes" if ent else "no") if plan else ""
        r["zpc_role"] = roles.get(r["record_key"], "") if plan else ""
        r["days_apply_to_approval"] = _days(r["applied"], r["completed"]) if plan else ""
        # Approval wait start: the latest ZPC start on the site applied for at most `window` days
        # before this case, else the case's own application date.
        r["approval_wait_start"] = r["days_start_to_approval"] = ""
        if ent and roles.get(r["record_key"]) != "approval" and r["applied"]:
            a = dt.date.fromisoformat(r["applied"])
            prior = [s for s in starts.get(r["site_key"], [])
                     if a - dt.timedelta(days=window) <= dt.date.fromisoformat(s) <= a]
            r["approval_wait_start"] = max(prior) if prior else r["applied"]
            r["days_start_to_approval"] = _days(r["approval_wait_start"], r["completed"])
        elif ent:
            r["approval_wait_start"] = r["applied"]
            r["days_start_to_approval"] = _days(r["applied"], r["completed"])
        start, stype = pstarts.get(r["record_key"], ("", ""))
        r["permit_wait_start"], r["permit_start_type"] = start, stype
        if plan:
            r["days_apply_to_issue"] = ""
        elif r["case_type"] in rule_types:
            r["days_apply_to_issue"] = _days(start, r["issued"]) if start else ""
        else:
            r["days_apply_to_issue"] = _days(r["applied"], r["issued"])
        housing = (not plan and is_housing_type(r["case_type"], city) and not is_dead_permit(r, city)
                   and r["record_key"] not in pused)
        r["is_housing_permit"] = "" if plan else ("yes" if housing else "no")
        if ent and r["site_key"]:
            approvals[r["site_key"]].append(r["completed"])
    for r in rows:
        r["approval_date"] = r["days_approval_to_permit"] = ""
        if r["is_housing_permit"] != "yes":
            continue
        before = linkable(approvals.get(r["site_key"], []), r["issued"] or today.isoformat(), r["applied"])
        if before:
            r["approval_date"] = max(before)
            r["days_approval_to_permit"] = _days(r["approval_date"], r["issued"])


def housing_only(rows: list[dict], city: dict) -> list[dict]:
    """Keep housing permits and entitlement-type plans at sites that have a housing record."""
    plan_housing = tuple(city.get("housing_plan_type_prefixes", []))
    ent_prefixes = tuple(city.get("entitlement_plan_type_prefixes", []))  # none: a permit-only city
    skip_classes = set(city.get("entitlement_exclude_work_classes", []))

    def housing_record(r):
        if r["module"] == "permits":
            return is_housing_type(r["case_type"], city)
        return bool(plan_housing) and r["case_type"].startswith(plan_housing)

    def keep(r):
        if r["module"] == "permits":
            return is_housing_type(r["case_type"], city)
        if r.get("zpc_role"):   # a ZPC that is an approval or a start (rows 23, 27)
            return True
        return r["case_type"].startswith(ent_prefixes) and r["work_class"] not in skip_classes

    sites = {r["site_key"] for r in rows if r["site_key"] and housing_record(r)}
    return [r for r in rows if r["site_key"] in sites and keep(r)]


def build(plans: list[dict], permits: list[dict], city: dict, today: dt.date) -> list[dict]:
    rows = plans + permits
    root = site_keys(rows)
    addrs, parcels, counts = defaultdict(set), defaultdict(set), Counter()
    for r in rows:
        r["site_key"] = "S" + root[r["addr_key"] or r["apn_key"]] if (r["addr_key"] or r["apn_key"]) else ""
        counts[r["site_key"]] += 1
        if r["addr_key"]:
            addrs[r["site_key"]].add(r["addr_key"])
        if r["apn_key"]:
            parcels[r["site_key"]].add(r["apn_key"])
    add_durations(rows, city, today)
    rows = housing_only(rows, city)
    counts = Counter(r["site_key"] for r in rows)
    rows.sort(key=lambda r: (r["site_key"] == "", r["site_key"], r["applied"], r["module"]))
    out, seq, prev = [], 0, None
    for r in rows:
        s = r["site_key"]
        seq = seq + 1 if s == prev else 1
        prev = s
        out.append({**{k: r.get(k, "") for k in FIELDS}, "site_seq": seq, "site_records": counts[s],
                    "site_addresses": len(addrs[s]) if s else "", "site_parcels": len(parcels[s]) if s else ""})
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--city", required=True)
    a = ap.parse_args()
    city = load_city(a.city)
    permits = read_csv(PORTAL / f"{a.city}_permits.csv")
    untyped = PORTAL / f"{a.city}_permits_untyped.csv"
    if untyped.exists():
        extra = read_csv(untyped)
        print(f"Adding {len(extra)} untyped permits counted on the APR date ({untyped.name}).")
        permits += extra
    plans_f = PORTAL / f"{a.city}_plans.csv"
    rows = build(read_csv(plans_f) if plans_f.exists() else [], permits, city, dt.date.today())
    out = PORTAL / f"{a.city}_master.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    keyed = [r for r in rows if r["site_key"]]
    sites = {r["site_key"]: r for r in keyed}
    both = ({r["site_key"] for r in keyed if r["module"] == "plans"}
            & {r["site_key"] for r in keyed if r["module"] == "permits"})
    merged = [r for r in sites.values() if r["site_addresses"] > 1 or r["site_parcels"] > 1]
    big = max(sites.values(), key=lambda r: r["site_addresses"] + r["site_parcels"])
    print(f"{city['name']}: {len(rows)} housing records at {len(sites)} sites "
          f"({len(both)} have both a plan and a permit; {len(rows) - len(keyed)} records have no key)")
    print(f"{len(merged)} sites join more than one address or parcel; the largest joins "
          f"{big['site_addresses']} addresses and {big['site_parcels']} parcels ({big['site_records']} records)")
    print(f"-> {out.relative_to(ROOT)}")
