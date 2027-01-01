"""ADUs counted (team decision 2026-11-20) and the three-way split of "Pending" applications.
All fixtures are made up. No network."""
import pandas as pd

from conftest import a2_row
from clean import clean_a, clean_a2
from pipeline import mark_portal_contradicted
from stitch import attach_applications, pending_applications, ranked_rows, stitch_by_kind
from test_flags_pending import A_COLS, END, a_row
from timelines import summarize


def _a(rows):
    return clean_a(pd.DataFrame(rows, columns=A_COLS).astype(str))


def test_ranked_rows_keep_every_adu_but_only_owner_other_homes(make_a2):
    a2 = clean_a2(make_a2([a2_row(2022, apn="1", bp="2022-01-01", cat="ADU", tenure="Renter"),
                           a2_row(2022, apn="2", bp="2022-01-01", cat="SFD", tenure="Renter"),
                           a2_row(2022, apn="3", bp="2022-01-01", cat="SFD", tenure="Owner")]))
    assert sorted(ranked_rows(a2)["APN"]) == ["1", "3"]
    assert sorted(ranked_rows(a2, include_adus=False)["APN"]) == ["3"]


def test_adu_and_house_on_one_parcel_stay_two_projects(make_a2):
    a2 = clean_a2(make_a2([a2_row(2021, apn="100-000-01", ent="2021-01-01", cat="SFD"),
                           a2_row(2022, apn="100-000-01", bp="2022-06-01", cat="ADU")]))
    p = stitch_by_kind(ranked_rows(a2))
    assert len(p) == 2 and sorted(p["is_adu"]) == [False, True]
    house = p[~p["is_adu"]].iloc[0]
    assert pd.isna(house["bp_date"])  # the ADU's permit is not the house's permit


def test_adu_application_attaches_only_to_the_adu(make_a2):
    a2 = clean_a2(make_a2([a2_row(2022, apn="100-000-01", ent="2022-06-01", cat="SFD"),
                           a2_row(2022, apn="100-000-01", ent="2022-06-01", cat="ADU")]))
    a = _a([a_row(2022, "100-000-01", "2022-05-01", status="Approved", cat="ADU")])
    p = attach_applications(stitch_by_kind(ranked_rows(a2)), a)
    assert p.loc[p["is_adu"], "app_date"].notna().all()
    assert p.loc[~p["is_adu"], "app_date"].isna().all()


def test_stale_pending_is_status_unknown_not_still_waiting(make_a2):
    a2 = clean_a2(make_a2([a2_row(2021, apn=f"100-000-{i:02d}", ent=f"2021-06-{i+1:02d}") for i in range(10)]))
    apps = [a_row(2021, f"100-000-{i:02d}", f"2021-01-{i+1:02d}", status="Approved") for i in range(10)]
    apps += [a_row(2020, "900-000-01", "2020-03-01"),   # filed long ago, still "Pending"
             a_row(2025, "900-000-02", "2025-09-01")]   # filed recently
    a = _a(apps)
    p = attach_applications(stitch_by_kind(ranked_rows(a2)), a)
    pend = pending_applications(a, a2, first_id=100, include_adus=True,
                                stale_before={False: pd.Timestamp("2024-12-31")})
    status = dict(zip(pend["apn_norm"].str[-2:], pend["pending_status"]))
    assert status == {"01": "status_unknown", "02": "waiting"}
    s = summarize(pd.concat([p, pend], ignore_index=True), data_end=END)
    r = s[s["stage"] == "app_ent"].iloc[0]
    assert r["still_waiting"] == 1 and r["status_unknown"] == 1


def test_pending_adu_applications_are_added_when_adus_count(make_a2):
    a = _a([a_row(2025, "900-000-01", "2025-03-01", cat="ADU", tenure="Renter")])
    a2 = clean_a2(make_a2([a2_row(2025, apn="100-000-01", ent="2025-01-01")]))
    assert pending_applications(a, a2, 10).empty
    pend = pending_applications(a, a2, 10, include_adus=True)
    assert len(pend) == 1 and bool(pend["is_adu"].iloc[0])


def test_portal_approval_after_the_application_contradicts_pending(tmp_path, monkeypatch):
    import pipeline
    cols = ["record_key", "module", "apply_month", "case_type", "work_class", "status", "applied",
            "issued", "finaled", "completed", "expires", "apn_key", "addr_key"]
    pd.DataFrame([["r1", "permits", "", "New Home", "", "Issued", "2024-01-01", "2024-06-01",
                   "", "", "", "k1", ""],
                  ["r2", "permits", "", "New Home", "", "Issued", "2019-01-01", "2019-06-01",
                   "", "", "", "k2", ""]], columns=cols).to_csv(tmp_path / "t_permits.csv", index=False)
    monkeypatch.setattr(pipeline, "PORTAL", tmp_path)
    pend = pd.DataFrame({"city": ["TESTVILLE"] * 3, "apn_norm": ["k1", "k2", "k3"],
                         "app_date": pd.to_datetime(["2023-01-01"] * 3),
                         "pending_status": ["waiting", "status_unknown", "waiting"]})
    out = mark_portal_contradicted(pend, {"t": {"name": "Testville", "housing_permit_types": ["New Home"]}})
    # k1: permit issued after the application. k2: only an older permit. k3: nothing on the parcel.
    assert list(out["pending_status"]) == ["portal_contradicted", "status_unknown", "waiting"]


def test_portal_with_no_housing_records_leaves_pending_unchanged(tmp_path, monkeypatch):
    import pipeline
    cols = ["record_key", "module", "apply_month", "case_type", "work_class", "status", "applied",
            "issued", "finaled", "completed", "expires", "apn_key", "addr_key"]
    pd.DataFrame([["r1", "permits", "", "Reroof", "", "Issued", "2024-01-01", "2024-06-01",
                   "", "", "", "k1", ""]], columns=cols).to_csv(tmp_path / "t_permits.csv", index=False)
    monkeypatch.setattr(pipeline, "PORTAL", tmp_path)
    pend = pd.DataFrame({"city": ["TESTVILLE"], "apn_norm": ["k1"],
                         "app_date": pd.to_datetime(["2023-01-01"]), "pending_status": ["waiting"]})
    out = mark_portal_contradicted(pend, {"t": {"name": "Testville", "housing_permit_types": []}})
    assert list(out["pending_status"]) == ["waiting"]


def test_no_city_rows_feed_the_pipeline():
    """No city's rows are published, so a clone and the owner's machine give the same ranking."""
    from pipeline import portal_cities
    assert portal_cities() == {}


def _portal(tmp_path, permits=(), plans=()):
    cols = ["record_key", "module", "apply_month", "case_type", "work_class", "status", "applied",
            "issued", "finaled", "completed", "expires", "apn_key", "addr_key"]
    pd.DataFrame(list(permits), columns=cols).to_csv(tmp_path / "t_permits.csv", index=False)
    pd.DataFrame(list(plans), columns=cols).to_csv(tmp_path / "t_plans.csv", index=False)


CITY = {"t": {"name": "Testville", "housing_permit_types": ["Residential - New Single Family Residence",
                                                            "Residential - ADU Detached"],
              "entitlement_plan_type_prefixes": ["Design Review - ", "Accessory Dwelling Units (ADUs)"],
              "entitlement_exclude_work_classes": [], "entitlement_approved_statuses": ["Approved"],
              "housing_plan_type_prefixes": ["Accessory Dwelling Units (ADUs)"]}}


def test_general_approval_on_the_parcel_does_not_contradict_pending(tmp_path, monkeypatch):
    # Checklist row 17: a Design Review may be for a remodel, not the pending home. Made-up rows.
    import pipeline
    _portal(tmp_path, plans=[["p1", "plans", "", "Design Review - Administrative", "", "Approved",
                              "2023-02-01", "", "", "2023-05-01", "", "k1", ""]])
    monkeypatch.setattr(pipeline, "PORTAL", tmp_path)
    pend = pd.DataFrame({"city": ["TESTVILLE"] * 2, "apn_norm": ["k1", "k1"], "is_adu": [True, False],
                         "app_date": pd.to_datetime(["2023-01-01"] * 2), "pending_status": ["waiting"] * 2})
    assert list(mark_portal_contradicted(pend, CITY)["pending_status"]) == ["waiting", "waiting"]


def test_housing_record_contradicts_only_pending_of_the_same_kind(tmp_path, monkeypatch):
    import pipeline
    _portal(tmp_path,
            permits=[["r1", "permits", "", "Residential - ADU Detached", "", "Issued", "2023-02-01",
                      "2023-06-01", "", "", "", "k1", ""]],
            plans=[["p1", "plans", "", "Accessory Dwelling Units (ADUs) and Junior Accessory Dwelling Units (JADUs)",
                    "", "Approved", "2023-02-01", "", "", "2023-05-01", "", "k2", ""]])
    monkeypatch.setattr(pipeline, "PORTAL", tmp_path)
    pend = pd.DataFrame({"city": ["TESTVILLE"] * 4, "apn_norm": ["k1", "k1", "k2", "k2"],
                         "is_adu": [True, False, True, False],
                         "app_date": pd.to_datetime(["2023-01-01"] * 4), "pending_status": ["waiting"] * 4})
    out = mark_portal_contradicted(pend, CITY)
    # k1: an ADU permit closes the ADU application, not the house's. k2: an ADU planning case, same.
    assert list(out["pending_status"]) == ["portal_contradicted", "waiting", "portal_contradicted", "waiting"]


def test_adu_filed_with_a_new_house_is_flagged(make_a2):
    # Checklist row 7. Made-up parcels: on 333 the ADU and the house share an approval date; on 444
    # the ADU came two years later; on 555 there is no house.
    from stitch import flag_adu_with_house, stitch_by_kind
    rows = [a2_row(2021, apn="333-333-33", ent="2021-03-01", bp="2021-09-01"),
            a2_row(2021, apn="333-333-33", ent="2021-03-01", bp="2022-04-01", cat="ADU", tenure="Renter"),
            a2_row(2021, apn="444-444-44", ent="2021-03-01", bp="2021-09-01"),
            a2_row(2023, apn="444-444-44", ent="2023-03-01", bp="2023-06-01", cat="ADU", tenure="Renter"),
            a2_row(2021, apn="555-555-55", ent="2021-03-01", bp="2021-05-01", cat="ADU", tenure="Renter")]
    p = flag_adu_with_house(stitch_by_kind(clean_a2(make_a2(rows))))
    flagged = p[p["adu_with_house"]]
    assert len(flagged) == 1 and bool(flagged["is_adu"].iloc[0])
    assert not p.loc[~p["is_adu"], "adu_with_house"].any()
