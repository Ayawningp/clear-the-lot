"""Plan step 7: portal_link.py and portal_master.py link the same way. Made-up rows. No network."""
import datetime as dt

import portal_link
import portal_master

CITY = {"entitlement_plan_type_prefixes": ["Planning"], "entitlement_exclude_work_classes": [],
        "entitlement_approved_statuses": ["Approved"], "housing_permit_types": ["New Home"],
        "permit_dead_statuses": ["Void"]}
TODAY = dt.date(2026, 11, 17)


def rec(module, key, addr, apn, applied, completed="", issued="", case="", status="Approved"):
    return {"record_key": key, "module": module, "addr_key": addr, "apn_key": apn,
            "case_type": case or ("Planning Review" if module == "plans" else "New Home"),
            "work_class": "", "status": status, "applied": applied, "completed": completed,
            "issued": issued, "finaled": "", "expires": "", "apply_month": applied[:7]}


def test_lot_split_links_through_the_site():
    # Approval filed under the old parcel; permit filed under a new address on the same parcel
    # in one record and only the new parcel in another: the site joins them.
    plans = [rec("plans", "p1", "HADDR1", "111", "2024-01-01", completed="2024-03-01")]
    permits = [rec("permits", "b0", "HADDR2", "111", "2024-04-01", issued="2024-05-01", case="Fence"),
               rec("permits", "b1", "HADDR2", "", "2024-06-01", issued="2024-09-01")]
    (row,) = portal_link.link(plans, permits, CITY, TODAY)
    assert row["outcome"] == "issued" and row["ent_last"] == "2024-03-01"


def test_lookback_limit():
    # Counted back from the permit APPLICATION date, not from today.
    old = (dt.date(2024, 11, 1) - dt.timedelta(days=portal_link.MAX_LOOKBACK_DAYS + 1)).isoformat()
    plans = [rec("plans", "p1", "HADDR1", "111", old, completed=old)]
    permits = [rec("permits", "b1", "HADDR1", "111", "2024-11-01", issued="2025-01-01")]
    (row,) = portal_link.link(plans, permits, CITY, TODAY)
    assert row["outcome"] == "no entitlement found"
    assert portal_link.linkable([old, "2024-06-01", "2025-02-01"], "2025-01-01", "2024-11-01") == ["2024-06-01"]


def test_waiting_permit_keeps_its_approval_as_time_passes():
    plans = [rec("plans", "p1", "HADDR1", "111", "2023-01-01", completed="2023-02-01")]
    permits = [rec("permits", "b1", "HADDR1", "111", "2023-03-01")]
    for today in (dt.date(2024, 1, 1), dt.date(2030, 1, 1)):
        (row,) = portal_link.link(plans, permits, CITY, today)
        assert row["outcome"] == "no permit issued yet"


def test_link_and_master_agree():
    plans = [rec("plans", "p1", "HADDR1", "111", "2023-01-01", completed="2023-05-01"),
             rec("plans", "p2", "HADDR1", "111", "2023-06-01", completed="2023-08-01"),
             rec("plans", "p3", "HADDR9", "999", "2023-01-01", completed="2023-02-01")]
    permits = [rec("permits", "b1", "HADDR1", "111", "2023-09-01", issued="2024-02-01"),
               rec("permits", "b2", "HADDR3", "333", "2024-01-01"),                    # no approval
               rec("permits", "b3", "HADDR9", "999", "2024-01-01")]                    # waiting
    link = {r["permit_key"]: r for r in portal_link.link(plans, permits, CITY, TODAY)}
    master = {r["record_key"]: r for r in portal_master.build(plans, permits, CITY, TODAY)
              if r["is_housing_permit"] == "yes"}
    assert link.keys() == master.keys()
    for k, r in link.items():
        assert r["ent_last"] == master[k]["approval_date"]
        assert str(r["days_last_ent_to_issue"]) == str(master[k]["days_approval_to_permit"])
    assert link["b1"]["ent_last"] == "2023-08-01"  # the LAST approval
    assert link["b2"]["outcome"] == "no entitlement found"
    assert link["b3"]["outcome"] == "no permit issued yet"


def test_expired_counts_only_when_issued():
    # Checklist rows 26, 34, 38: an issued permit that later expired keeps its issue date;
    # one that expired without issue is dead, as is any Void permit.
    city = {**CITY, "permit_dead_unless_issued_statuses": ["Expired"]}
    plans = [rec("plans", "p1", "HADDR1", "111", "2023-01-01", completed="2023-03-01")]
    permits = [rec("permits", "b1", "HADDR1", "111", "2023-04-01", issued="2023-09-01", status="Expired"),
               rec("permits", "b2", "HADDR1", "111", "2023-05-01", status="Expired"),
               rec("permits", "b3", "HADDR1", "111", "2023-05-01", issued="2023-09-01", status="Void")]
    link = {r["permit_key"]: r for r in portal_link.link(plans, permits, city, TODAY)}
    assert list(link) == ["b1"] and link["b1"]["outcome"] == "issued"
    master = [r["record_key"] for r in portal_master.build(plans, permits, city, TODAY)
              if r["is_housing_permit"] == "yes"]
    assert master == ["b1"]


# Planner checklist rows 23 and 27: Laguna-style zoning plan checks (ZPCs). Made-up rows.
ZCITY = {**CITY, "entitlement_plan_type_prefixes": ["Design Review - "],
         "entitlement_exclude_work_classes": ["Exemption"],
         "zpc_rule": {"case_type_prefix": "Residential Planning Entitlements", "work_class": "Zoning Plan Check",
                      "followup_prefixes": ["Design Review - "], "followup_window_days": 365}}


def zpc(key, site, applied, completed="2024-02-01"):
    r = rec("plans", key, site, "", applied, completed=completed, case="Residential Planning Entitlements ")
    r["work_class"] = "Zoning Plan Check "
    return r


def dr(key, site, applied, completed="", work_class=""):
    r = rec("plans", key, site, "", applied, completed=completed, case="Design Review - Administrative")
    r["work_class"] = work_class
    return r


def test_zpc_with_no_discretionary_case_after_it_is_the_approval():
    roles = portal_link.zpc_roles([zpc("z1", "HA", "2024-01-01")], ZCITY)
    assert roles == {"z1": "approval"}
    permits = [rec("permits", "b1", "HA", "", "2024-03-01", issued="2024-06-01")]
    (row,) = portal_link.link([zpc("z1", "HA", "2024-01-01")], permits, ZCITY, TODAY)
    assert row["outcome"] == "issued" and row["ent_last"] == "2024-02-01"


def test_zpc_followed_by_a_case_within_the_window_is_the_start():
    plans = [zpc("z1", "HA", "2024-01-01"), dr("d1", "HA", "2024-04-01", completed="2024-07-01")]
    assert portal_link.zpc_roles(plans, ZCITY) == {"z1": "start"}
    assert portal_link.approval_keys(plans, ZCITY) == {"d1"}     # the ZPC is not an approval
    rows = portal_master.build(plans, [rec("permits", "b1", "HA", "", "2024-08-01", issued="2024-09-01")], ZCITY, TODAY)
    d1 = next(r for r in rows if r["record_key"] == "d1")
    assert d1["approval_wait_start"] == "2024-01-01" and d1["days_start_to_approval"] == 182


def test_case_after_the_window_or_an_excluded_class_does_not_make_a_start():
    late = [zpc("z1", "HA", "2024-01-01"), dr("d1", "HA", "2025-06-01")]
    excluded = [zpc("z1", "HA", "2024-01-01"), dr("d1", "HA", "2024-03-01", work_class="Exemption")]
    assert portal_link.zpc_roles(late, ZCITY) == {"z1": "approval"}
    assert portal_link.zpc_roles(excluded, ZCITY) == {"z1": "approval"}


def test_unapproved_zpc_and_cities_without_the_rule_have_no_role():
    z = zpc("z1", "HA", "2024-01-01"); z["status"] = "Under Review"
    assert portal_link.zpc_roles([z], ZCITY) == {}
    assert portal_link.zpc_roles([zpc("z2", "HA", "2024-01-01")], CITY) == {}


def test_master_counts_untyped_permits_as_housing_unless_dead():
    # ggpermits --untyped rows (case "Untyped", unit type from the APR) on a permit-only city.
    city = {"housing_permit_types": ["ADU"], "permit_dead_statuses": ["Canceled"]}
    u = rec("permits", "u1", "HA", "", "2024-01-01", issued="2024-06-01", case="Untyped", status="Finaled")
    u["work_class"] = "ADU"
    dead = rec("permits", "u2", "HB", "", "2024-01-01", issued="2024-06-01", case="Untyped", status="Canceled")
    other = rec("permits", "x1", "HC", "", "2024-01-01", issued="2024-06-01", case="Reroof")
    rows = {r["record_key"]: r for r in portal_master.build([], [u, dead, other], city, TODAY)}
    assert rows["u1"]["is_housing_permit"] == "yes" and rows["u1"]["days_apply_to_issue"] == 152
    assert rows["u2"]["is_housing_permit"] == "no"      # kept on its housing site, not counted
    assert "x1" not in rows


SCITY = {"housing_permit_types": ["New Home", "ADU App"], "permit_dead_statuses": ["Void"],
         "entitlement_plan_type_prefixes": ["Planning"], "entitlement_approved_statuses": ["Approved"],
         "permit_start_rule": {"permit_types": ["New Home"], "start_type_prefixes": ["ADU App"],
                               "lookback_days": 365}}


def test_permit_wait_starts_at_the_application_record_on_the_site():
    app = rec("permits", "a1", "HA", "1", "2024-01-01", case="ADU App", status="Plan Check Complete")
    old = rec("permits", "a0", "HA", "1", "2022-01-01", case="ADU App", status="Plan Check Complete")
    void = rec("permits", "a2", "HA", "1", "2024-03-01", case="ADU App", status="Void")
    permit = rec("permits", "b1", "HA", "1", "2024-08-01", issued="2024-08-21")
    alone = rec("permits", "b2", "HB", "2", "2024-08-01", issued="2024-08-21")
    starts, used = portal_link.permit_starts([app, old, void, permit, alone], SCITY)
    assert starts == {"b1": ("2024-01-01", "ADU App")} and used == {"a1"}   # latest live, within a year
    rows = {r["record_key"]: r for r in portal_master.build([], [app, old, void, permit, alone], SCITY, TODAY)}
    assert rows["b1"]["days_apply_to_issue"] == 233 and rows["b1"]["permit_start_type"] == "ADU App"
    assert rows["b2"]["days_apply_to_issue"] == ""                 # no application found: unknown
    assert rows["a1"]["is_housing_permit"] == "no"                 # the same home, not counted twice
    assert rows["a0"]["is_housing_permit"] == "yes"                # an unused application stays
    linked = {r["permit_key"] for r in portal_link.link([], [app, old, void, permit, alone], SCITY, TODAY)}
    assert "a1" not in linked and {"b1", "b2", "a0"} <= linked
