"""Checklist row 9 (tract permits issued the same day count once) and row 13 (old dates and dates
after the report year are dropped).
All fixtures are made up: no real parcel, address or project. No network."""
import pandas as pd

import timelines
from conftest import a2_row
from clean import clean_a2
from stitch import stitch, stitch_by_kind
from timelines import summarize

END = pd.Timestamp("2025-12-31")
PARENT = "900-000-00"


def _tract(parent=PARENT, cat="SFD", bp="2021-09-01"):
    """6 made-up lots of one tract: 3 approved Feb 1, 3 approved Mar 1, all permitted on one day."""
    rows = [a2_row(2021, apn=f"900-001-{i:02d}", prior=parent, cat=cat, ent="2021-02-01", bp=bp) for i in range(3)]
    rows += [a2_row(2021, apn=f"900-002-{i:02d}", prior=parent, cat=cat, ent="2021-03-01", bp=bp) for i in range(3)]
    return rows


def _permit_wait(make_a2, rows):
    s = summarize(stitch_by_kind(clean_a2(make_a2(rows))), data_end=END)
    return s[s["stage"] == "ent_bp"].iloc[0]


def test_stitch_keeps_the_parent_parcel(make_a2):
    p = stitch(clean_a2(make_a2(_tract())))
    assert len(p) == 6                       # lots stay separate projects
    assert p["prior_apn_norm"].nunique() == 1 and (p["prior_apn_norm"] != "").all()


def test_tract_lots_permitted_the_same_day_are_one_batch(make_a2):
    r = _permit_wait(make_a2, _tract())
    assert r["n"] == 1 and r["parcels_finished"] == 6


def test_same_permit_day_without_a_shared_parent_stays_apart(make_a2):
    rows = _tract(parent="")
    assert _permit_wait(make_a2, rows)["n"] == 2


def test_different_parents_stay_apart(make_a2):
    rows = _tract()[:3] + _tract(parent="900-999-00")[3:]
    assert _permit_wait(make_a2, rows)["n"] == 2


def test_different_permit_days_stay_apart(make_a2):
    rows = _tract()[:3] + _tract(bp="2021-10-01")[3:]
    assert _permit_wait(make_a2, rows)["n"] == 2


def test_adus_are_never_joined_as_a_tract(make_a2):
    assert _permit_wait(make_a2, _tract(cat="ADU"))["n"] == 2


def test_rule9_switch_off(make_a2, monkeypatch):
    monkeypatch.setattr(timelines, "TRACT_BATCHES", False)
    assert _permit_wait(make_a2, _tract())["n"] == 2


def _with_old(ent_old="1961-07-01", year=2021):
    rows = [a2_row(year, apn=f"100-000-{i:02d}", ent=f"{year}-01-{i+1:02d}", bp=f"{year}-07-{i+1:02d}") for i in range(10)]
    rows.append(a2_row(year, apn="555-555-55", ent=ent_old, bp=f"{year}-05-01"))
    return rows


def test_start_date_decades_before_the_report_is_dropped_and_counted(make_a2):
    r = _permit_wait(make_a2, _with_old())
    assert r["n"] == 10 and r["old_dates"] == 1
    assert r["median"] < 12                   # the 60-year wait is not in the median


def test_older_but_plausible_approval_is_kept(make_a2):
    # 7 years before the report: an approval carried forward, within the 10-year ASSUMPTION
    r = _permit_wait(make_a2, _with_old(ent_old="2014-03-10"))
    assert r["n"] == 11 and r["old_dates"] == 0


def test_old_date_switch_off(make_a2, monkeypatch):
    monkeypatch.setattr(timelines, "OLD_DATE_YEARS", None)
    r = _permit_wait(make_a2, _with_old())
    assert r["n"] == 11 and r["old_dates"] == 0


def _with_late(year=2021):
    """10 normal made-up waits plus one whose permit date is after the 2021 report that lists it."""
    rows = [a2_row(year, apn=f"100-000-{i:02d}", ent=f"{year}-01-{i+1:02d}", bp=f"{year}-07-{i+1:02d}") for i in range(10)]
    rows.append(a2_row(year, apn="555-555-55", ent=f"{year}-02-15", bp=f"{year + 2}-07-01"))
    return rows


def test_date_after_the_report_year_is_dropped_counted_and_still_flagged(make_a2):
    r = _permit_wait(make_a2, _with_late())
    assert r["n"] == 10 and r["late_dates"] == 1 and r["suspect_dates"] == 1
    assert "dates after report year" in r["flags"]


def test_late_date_switch_off_keeps_the_wait_and_the_flag(make_a2, monkeypatch):
    monkeypatch.setattr(timelines, "DROP_LATE_DATES", False)
    r = _permit_wait(make_a2, _with_late())
    assert r["n"] == 11 and r["late_dates"] == 1
    assert "dates after report year" in r["flags"]


def test_late_date_on_another_stage_does_not_drop_this_wait(make_a2):
    # A 2021 report giving an occupancy date in 2023: only waits ending at occupancy are dropped.
    rows = _with_late()[:10]
    rows.append(a2_row(2021, apn="555-555-55", ent="2021-02-15", bp="2021-07-01", co="2023-03-01"))
    assert _permit_wait(make_a2, rows)["n"] == 11


def test_same_day_adu_rows_have_no_approval_step_and_reports_are_flagged_as_reported():
    # Checklist row 14 (2026-12-11). Made-up rows.
    import stitch
    d = pd.to_datetime
    rows = pd.DataFrame({"city": ["T"] * 6, "year": [2024] * 6,
                         "UNIT_CAT": ["ADU"] * 5 + ["SFD"],
                         "ent_date": d(["2024-03-01"] * 5 + ["2024-05-01"]),
                         "bp_date": d(["2024-03-01"] * 5 + ["2024-05-01"]),
                         "co_date": pd.NaT})
    rec, n = stitch.recode_no_approval_step(rows)
    assert n == 5 and rec["ent_date"].isna().sum() == 5 and rows["ent_date"].notna().all()
    kept, reports = stitch.drop_same_day_rows(rec, flag_on=rows)
    assert reports["flagged"].all()                 # judged on the rows as reported
    assert len(kept) == 5 and (kept["UNIT_CAT"] == "ADU").all()   # the house's same-day row goes
    kept2, reports2 = stitch.drop_same_day_rows(rec)
    assert not reports2["flagged"].any() and len(kept2) == 6
