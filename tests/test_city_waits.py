"""Offline: a synthetic master file, plus the Laguna Beach master where it exists (it is not in git)."""
import pandas as pd
import pytest

import city_waits as cw

COLS = ["case_type", "work_class", "is_housing_permit", "is_entitlement", "applied", "issued", "finaled",
        "completed", "days_apply_to_issue"]


def row(case, applied, issued="", finaled="", hp="yes", ent="no", completed=""):
    days = "" if not issued else str((pd.Timestamp(issued) - pd.Timestamp(applied)).days)
    return [case, "", hp, ent, applied, issued, finaled, completed, days]


@pytest.fixture
def portal(tmp_path, monkeypatch):
    rows = [row("ADU - Detached", "2024-01-01", "2024-03-01", "2025-03-01"),
            row("ADU - Detached", "2024-01-01", "2024-05-01"),
            row("ADU - Detached", "2024-05-01", "2024-04-01"),          # applied after issue: dropped
            row("ADU - Detached", "2022-01-01", "2024-04-01"),          # applied before the pull: dropped
            row("ADU - Detached", "2025-06-01", "2026-04-01"),
            row("New Single Family", "2024-01-01", "2025-12-01"),       # not an ADU
            row("ADU review", "2024-01-01", hp="no", ent="yes", completed="2024-02-01")]
    pd.DataFrame(rows, columns=COLS).to_csv(tmp_path / "testville_master.csv", index=False)
    monkeypatch.setattr(cw.eda_portals, "PORTAL", tmp_path)
    return tmp_path


def test_overall_and_by_type(portal, monkeypatch):
    monkeypatch.setattr(cw, "MIN_N", 1)
    w = cw.city_waits("testville")
    assert w["overall"]["issued"]["n"] == 4                            # 60, 121, 304 and 700 days
    assert w["overall"]["issued"]["median"] == 7.0
    assert w["overall"]["issued"]["negative"] == 1
    assert w["overall"]["application"]["n"] == 1
    assert w["by_type"]["Backyard unit (ADU)"]["issued"]["n"] == 3
    assert w["by_type"]["House"]["issued"]["n"] == 1
    assert w["by_type"]["Backyard unit (ADU)"]["finalized"]["n"] == 1


def test_small_groups_keep_the_count_but_get_no_median(portal):
    assert cw.city_waits("testville")["overall"]["issued"] == {
        "median": None, "q1": None, "q3": None, "n": 4, "same_day": 0, "negative": 1}


def test_planning_wait_is_never_split_by_type(portal):
    assert all("application" not in t for t in cw.city_waits("testville")["by_type"].values())


def test_permits_with_no_application_date_are_counted(portal):
    m = pd.read_csv(portal / "testville_master.csv", dtype=str)
    before = cw.city_waits("testville")["overall"]
    m.loc[0, ["applied", "days_apply_to_issue"]] = None
    m.to_csv(portal / "testville_master.csv", index=False)
    after = cw.city_waits("testville")["overall"]
    assert before["permits_issued"] == after["permits_issued"] == 6
    assert after["issued"]["n"] == before["issued"]["n"] - 1


def test_finalized_ignores_permits_issued_before_the_start(portal):
    m = pd.read_csv(portal / "testville_master.csv", dtype=str)
    m.loc[0, ["applied", "issued"]] = ["2020-01-01", "2021-01-01"]
    m.to_csv(portal / "testville_master.csv", index=False)
    assert cw.city_waits("testville")["overall"]["finalized"]["n"] == 0


@pytest.mark.parametrize("text, expected", [
    ("Residential New Building", "Type not named"),
    ("Building (Residential) - Single Family/Duplex New", "Type not named"),
    ("Building - Residential - Single-Family and/or Multi-Family", "Type not named"),
    ("New Multi Family Residence", "Attached or multi-family"),
    ("New Single Family Residence", "House"),
    ("BLDG SFD", "House")])
def test_type_is_never_guessed_from_an_unclear_name(text, expected):
    assert cw.housing_type(text, adu=False) == expected


def test_counts_add_up(portal):
    w = cw.city_waits("testville")
    assert sum(t["permits_issued"] for t in w["by_type"].values()) == w["overall"]["permits_issued"]


@pytest.mark.skipif(not (cw.eda_portals.PORTAL / "laguna_beach_master.csv").exists(),
                    reason="needs the city files that stay on the owner's machine")
def test_laguna_beach_figures():
    w = cw.city_waits("laguna_beach")
    o, adu = w["overall"], w["by_type"]["Backyard unit (ADU)"]
    assert (o["issued"]["median"], o["issued"]["n"]) == (4.8, 306)     # as on the permit dashboard
    assert (adu["issued"]["median"], adu["issued"]["n"]) == (4.0, 254)   # 253 typed ADU, 1 "Second Residential Unit"
    assert (w["by_type"]["House"]["issued"]["median"], w["by_type"]["House"]["issued"]["n"]) == (7.5, 50)
    assert o["finalized"]["n"] > 100
