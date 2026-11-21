"""Gates for sensitivity.py: does each rule switch change only what it targets, and is the
Kaplan-Meier median right? Fixture rows are made up. The real-data tests use the committed
OC sample, no network."""
import numpy as np
import pandas as pd
import pytest

import pipeline
import stitch
import timelines
from clean import clean_a2
from sensitivity import (DAYS_PER_MONTH, all_tenure_rows, censor_months, compare_rankings,
                         km_median, ranking, run_variant)

KEY = ["city", "stage"]


@pytest.fixture(scope="module")
def base():
    return run_variant("baseline")


@pytest.fixture(scope="module")
def published():
    return pipeline.build(1, 200)


def _cmp(s):
    return s.set_index(KEY).sort_index()


# ---------- baseline ----------
def test_baseline_reproduces_published_summary(base, published):
    a = _cmp(base["summary"])
    b = _cmp(published["summary"])
    assert a.index.equals(b.index)
    assert (a["n"] == b["n"]).all()
    assert np.allclose(a["median"], b["median"], equal_nan=True)
    assert (a["flags"] == b["flags"]).all()


# ---------- rule switches ----------
def _drop_flag(flags, name):
    return "; ".join(f for f in flags.split("; ") if f and f != name)


@pytest.mark.parametrize("variant,flag", [("V1_rule11_off", "high same-day share"),
                                          ("V2_rule12_off", "near-zero median")])
def test_flag_switch_removes_only_its_flag(base, variant, flag):
    v = _cmp(run_variant(variant)["summary"])
    b = _cmp(base["summary"])
    assert (v["n"] == b["n"]).all()
    assert np.allclose(v["median"], b["median"], equal_nan=True)
    assert (v["flags"] == b["flags"].map(lambda f: _drop_flag(f, flag))).all()
    assert (b["flags"].str.contains(flag)).any()  # the switch is not a no-op


def test_switches_are_restored_after_a_variant(base):
    run_variant("V4_rules11_12_14_off")
    run_variant("V6_rentals")
    assert timelines.SAME_DAY_FLAG == 0.5 and timelines.NEAR_ZERO_MONTHS == 1.0
    assert stitch.SAME_DAY_MIN_ROWS == 5
    assert pipeline.ranked_rows is stitch.ranked_rows
    again = run_variant("baseline", fresh=True)
    assert _cmp(again["summary"])["flags"].equals(_cmp(base["summary"])["flags"])


def test_rule14_off_keeps_the_dropped_rows(base):
    v = run_variant("V3_rule14_off")
    assert v["same_day_rows_dropped"] == 0
    assert v["rows_owned"] - base["rows_owned"] == base["same_day_rows_dropped"] > 0


def test_all_tenure_rows_adds_exactly_the_non_adu_rentals(make_a2):
    from conftest import a2_row
    rows = [a2_row(2021, apn="1", tenure="Owner", cat="SFD"),
            a2_row(2021, apn="2", tenure="Renter", cat="5+"),
            a2_row(2021, apn="3", tenure="Renter", cat="ADU"),
            a2_row(2021, apn="4", tenure="Renter", cat="SFD")]
    df = clean_a2(make_a2(rows))
    assert len(stitch.ranked_rows(df, True)) == 2
    assert len(all_tenure_rows(df, True)) == 4


def test_rentals_variant_uses_every_row(base, published):
    v = run_variant("V6_rentals")
    assert v["rows_before_drop"] == published["rows_a2"]
    assert v["rows_before_drop"] > base["rows_before_drop"]


def test_unit_cap_variant_keeps_large_projects():
    v6, v7 = run_variant("V6_rentals"), run_variant("V7_rentals_no_cap")
    assert v7["projects"]["units"].max() > 200 >= v6["projects"]["units"].max()


# ---------- Kaplan-Meier ----------
@pytest.mark.parametrize("vals", [[3, 1, 2], [4, 1, 3, 2], [0, 0, 5, 7, 9, 9]])
def test_km_median_without_censoring_is_the_ordinary_median(vals):
    m, reached = km_median(np.array(vals, float), np.ones(len(vals), bool))
    assert reached and m == pytest.approx(np.median(vals))


def test_km_median_hand_example():
    # events 1,2,3,10,11; two censored at 4. S: 6/7, 5/7, 4/7, (2 at risk) 2/7 at t=10.
    t = np.array([1, 2, 3, 4, 4, 10, 11], float)
    e = np.array([1, 1, 1, 0, 0, 1, 1], bool)
    m, reached = km_median(t, e)
    assert reached and m == 10.0
    assert m >= np.median(t[e])


def test_km_median_not_reached():
    m, reached = km_median(np.array([1, 5, 6, 7], float), np.array([1, 0, 0, 0], bool))
    assert not reached and np.isnan(m)


def test_censor_months_uses_last_report_year():
    p = pd.DataFrame({"project_id": [7, 8], "match_method": ["application_only", "apn"],
                      "last_year": [2023, 2023], "app_date": pd.to_datetime(["2022-03-01", "2022-03-01"])})
    c = censor_months(p, data_end=pd.Timestamp("2025-12-31"))
    assert c[7] == pytest.approx((pd.Timestamp("2023-12-31") - pd.Timestamp("2022-03-01")).days / DAYS_PER_MONTH)
    assert c[8] == pytest.approx((pd.Timestamp("2025-12-31") - pd.Timestamp("2022-03-01")).days / DAYS_PER_MONTH)


def test_km_variants_never_shorten_a_median(base):
    b = _cmp(base["summary"])
    a, bb = _cmp(run_variant("V5a_km")["summary"]), _cmp(run_variant("V5b_km_rule16_off")["summary"])
    ok = (b.index.get_level_values("stage") == "app_ent") & (b["n"] >= 10).to_numpy()
    for v in (a, bb):
        mv = v.loc[ok, "median"].fillna(np.inf)  # not reached = longer than any observed
        assert (mv >= b.loc[ok, "median"] - 1e-9).all()
    assert (bb.loc[ok, "median"].fillna(np.inf) >= a.loc[ok, "median"].fillna(np.inf) - 1e-9).all()
    # the permit wait is untouched by V5
    pb = (b.index.get_level_values("stage") == "ent_bp")
    assert np.allclose(a.loc[pb, "median"], b.loc[pb, "median"], equal_nan=True)


# ---------- comparison ----------
def _summ(meds, flagged=()):
    return pd.DataFrame({"city": list(meds), "stage": "ent_bp", "n": 20,
                         "median": list(meds.values()), "ci_low": [m - .1 for m in meds.values()],
                         "ci_high": [m + .1 for m in meds.values()],
                         "flagged": [c in flagged for c in meds], "median_reached": True})


def test_ranking_uses_only_unflagged_cities_with_10_batches():
    s = _summ({"A": 1, "B": 2, "C": 3})
    s.loc[s.city == "B", "flagged"] = True
    s.loc[s.city == "C", "n"] = 9
    r = ranking(s, "ent_bp")
    assert list(r["city"]) == ["A"] and r["rank"].tolist() == [1]


def test_compare_rankings_fixture():
    base = _summ({"A": 1, "B": 2, "C": 3, "D": 4, "E": 5})
    var = _summ({"A": 1, "B": 2, "C": 3, "D": 4, "E": 0.5, "F": 6}, flagged=("A",))
    out = compare_rankings(base, var, "ent_bp", move=3)
    assert out["entered"] == ["F"] and out["left"] == ["A"]
    assert out["common"] == 4
    assert out["spearman"] == pytest.approx(-0.2)
    m = out["movers"]
    assert list(m["city"]) == ["E"] and int(m["shift"].iat[0]) == -3
    assert not bool(m["intervals_overlap"].iat[0])
