"""Plan steps 4 and 5: applications still waiting for approval, and reporting flags.
All fixtures are made up. No network."""
import pandas as pd

from conftest import a2_row
from clean import clean_a, clean_a2
from stitch import attach_applications, pending_applications, stitch
from timelines import NEAR_ZERO_MONTHS, SUSPECT_DATE_SHARE, flags_for, summarize

A_COLS = ["JURIS_NAME", "CNTY_NAME", "YEAR", "PRIOR_APN", "APN", "STREET_ADDRESS", "UNIT_CAT",
          "TENURE", "APP_SUBMIT_DT", "TOT_PROPOSED_UNITS", "TOT_APPROVED_UNITS",
          "TOT_DISAPPROVED_UNITS", "APP_SUBMITTED_SB35", "APPLICATION_STATUS"]
END = pd.Timestamp("2025-12-31")


def a_row(year, apn, app, status="Pending", cat="SFD", tenure="Owner", units=1):
    """One made-up APR Table A row (fixture only; not a real project)."""
    return {"JURIS_NAME": "TESTVILLE", "CNTY_NAME": "Orange", "YEAR": str(year), "PRIOR_APN": "",
            "APN": apn, "STREET_ADDRESS": "1 MADE UP STREET", "UNIT_CAT": cat, "TENURE": tenure,
            "APP_SUBMIT_DT": app, "TOT_PROPOSED_UNITS": str(units), "TOT_APPROVED_UNITS": "0",
            "TOT_DISAPPROVED_UNITS": "0", "APP_SUBMITTED_SB35": "No", "APPLICATION_STATUS": status}


def _build(make_a2, a2_rows, a_rows):
    a2 = clean_a2(make_a2(a2_rows))
    a = clean_a(pd.DataFrame(a_rows, columns=A_COLS).astype(str))
    p = attach_applications(stitch(a2), a)
    pend = pending_applications(a, a2, first_id=int(p["project_id"].max()) + 1)
    return pd.concat([p, pend], ignore_index=True), pend


# Step 4
def test_pending_application_with_no_approval_counts_as_still_waiting(make_a2):
    approved = [a2_row(2021, apn=f"100-000-{i:02d}", ent=f"2021-06-{i+1:02d}") for i in range(10)]
    apps = [a_row(2021, f"100-000-{i:02d}", f"2021-01-{i+1:02d}", status="Approved") for i in range(10)]
    apps.append(a_row(2022, "900-000-01", "2022-03-01"))  # never approved
    projects, pend = _build(make_a2, approved, apps)
    assert len(pend) == 1
    s = summarize(projects, data_end=END)
    r = s[s["stage"] == "app_ent"].iloc[0]
    assert r["n"] == 10 and r["still_waiting"] == 1
    assert abs(r["median"] - 5.0) < 0.3  # the waiting one does not shorten the median


def test_application_not_counted_as_waiting_when_unsure(make_a2):
    apps = [
        a_row(2022, "900-000-01", "2022-03-01", status=""),            # status unknown
        a_row(2022, "900-000-02", "2022-03-01", status="Withdrawn"),
        a_row(2022, "900-000-03", "2022-03-01", tenure="Renter"),      # outside the filter
        a_row(2022, "900-000-04", "2022-03-01", cat="ADU"),
        a_row(2022, "", "2022-03-01"),                                  # no APN
        a_row(2022, "900-000-05", "2022-03-01"),                       # APN has an A2 row,
    ]
    rental = [a2_row(2023, apn="900-000-05", bp="2023-05-01", tenure="Renter")]  # any tenure
    _, pend = _build(make_a2, rental, apps)
    assert pend.empty


def test_latest_status_wins(make_a2):
    apps = [a_row(2022, "900-000-01", "2022-03-01"),
            a_row(2023, "900-000-01", "2022-03-01", status="Withdrawn")]
    _, pend = _build(make_a2, [a2_row(2021, apn="100-000-01", ent="2021-06-01")], apps)
    assert pend.empty


# Step 5
def test_flag_thresholds():
    assert flags_for(0.4, 0.06, 0.0, 34) == ["near-zero median"]  # the San Juan Capistrano shape
    assert flags_for(NEAR_ZERO_MONTHS, 0.0, 0.0, 34) == []
    assert flags_for(1.2, 0.5, 0.0, 10) == ["high same-day share"]
    assert flags_for(5.0, 0.1, SUSPECT_DATE_SHARE, 20) == ["dates after report year or in the future"]
    assert flags_for(5.0, 0.1, SUSPECT_DATE_SHARE - 0.01, 20) == []


def test_near_zero_median_is_flagged_in_summary(make_a2):
    rows = [a2_row(2021, apn=f"100-000-{i:02d}", ent=f"2021-01-{i+1:02d}", bp=f"2021-01-{i+13:02d}") for i in range(12)]
    s = summarize(stitch(clean_a2(make_a2(rows))), data_end=END)
    r = s[s["stage"] == "ent_bp"].iloc[0]
    assert r["median"] < 1 and r["flagged"] and "near-zero median" in r["flags"]


def test_date_after_its_report_year_is_suspect(make_a2):
    # 2021 report listing a 2023 permit: impossible for a report covering 2021.
    rows = [a2_row(2021, apn=f"100-000-{i:02d}", ent=f"2021-01-{i+1:02d}", bp=f"2021-07-{i+1:02d}") for i in range(10)]
    rows.append(a2_row(2021, apn="555-555-55", ent="2021-01-01", bp="2023-07-01"))
    s = summarize(stitch(clean_a2(make_a2(rows))), data_end=END)
    r = s[s["stage"] == "ent_bp"].iloc[0]
    assert r["suspect_dates"] == 1 and "dates after report year" in r["flags"]


def test_earlier_dates_carried_forward_are_not_suspect(make_a2):
    # A 2023 permit row carrying its 2021 approval date is normal APR reporting.
    rows = [a2_row(2023, apn=f"100-000-{i:02d}", ent=f"2021-01-{i+1:02d}", bp=f"2023-07-{i+1:02d}") for i in range(10)]
    s = summarize(stitch(clean_a2(make_a2(rows))), data_end=END)
    assert s[s["stage"] == "ent_bp"].iloc[0]["suspect_dates"] == 0


def test_future_date_is_dropped_and_counted(make_a2):
    rows = [a2_row(2025, apn=f"100-000-{i:02d}", ent=f"2025-01-{i+1:02d}", bp=f"2025-07-{i+1:02d}") for i in range(10)]
    rows.append(a2_row(2025, apn="555-555-55", ent="2028-07-10", bp="2028-12-01"))
    s = summarize(stitch(clean_a2(make_a2(rows))), data_end=END, pull_date=pd.Timestamp("2026-11-07"))
    r = s[s["stage"] == "ent_bp"].iloc[0]
    assert r["n"] == 10 and r["future_dates"] == 1


# Step 15
from stitch import SAME_DAY_MIN_ROWS, drop_same_day_rows, same_day_reports  # noqa: E402


def _report(make_a2, year, same, normal, city="TESTVILLE"):
    rows = [a2_row(year, apn=f"{year % 100}0-000-{i:02d}", city=city, ent=f"{year}-03-01",
                   bp=f"{year}-03-01", co=f"{year}-03-01") for i in range(same)]
    rows += [a2_row(year, apn=f"{year % 100}9-000-{i:02d}", city=city, ent=f"{year}-01-01",
                    bp=f"{year}-06-01") for i in range(normal)]
    return rows


def test_report_full_of_same_day_rows_is_flagged_and_only_those_rows_drop(make_a2):
    rows = _report(make_a2, 2020, same=6, normal=6) + _report(make_a2, 2021, same=1, normal=10)
    a2 = clean_a2(make_a2(rows))
    reports = same_day_reports(a2).set_index("year")
    assert bool(reports.loc[2020, "flagged"]) and not bool(reports.loc[2021, "flagged"])
    kept, _ = drop_same_day_rows(a2)
    assert len(kept) == len(a2) - 6                                   # 2020's six same-day rows
    assert (kept["year"] == 2021).sum() == 11                          # 2021 untouched, its one same-day row kept
    assert (kept["year"] == 2020).sum() == 6                           # 2020's normal rows kept


def test_few_same_day_rows_never_flag(make_a2):
    rows = _report(make_a2, 2020, same=SAME_DAY_MIN_ROWS - 1, normal=0)   # 100% share, too few rows
    assert not same_day_reports(clean_a2(make_a2(rows)))["flagged"].any()


def test_low_share_never_flags(make_a2):
    rows = _report(make_a2, 2020, same=6, normal=40)                      # 13%
    assert not same_day_reports(clean_a2(make_a2(rows)))["flagged"].any()
