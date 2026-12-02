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
