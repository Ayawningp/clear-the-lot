"""Exploratory comparison of two cities' APR waits, with a focus on outliers.

Prototype, not legal or financial advice. Reproduces every table of the November 17, 2026 write-up
(docs/eda-yorba-linda-laguna-beach.md, removed December 14, 2026; in git at commit 14b047b) from
the committed APR sample (data/sample/, November 7,
2026 download) and, where present, the cached portal checks (apr_compare.py --pipeline). No
network. A long wait does not prove the city caused it.

Run:  python eda.py                      # Yorba Linda vs Laguna Beach
      python eda.py --cities "YORBA LINDA" "LAGUNA BEACH"
"""
import argparse
import warnings

import numpy as np
import pandas as pd

from clean import clean_a2
from energov import PORTAL
from pipeline import DATA_PULLED, build, load_raw
from stitch import ownership_rows
from timelines import DAYS_PER_MONTH, batches, durations

warnings.filterwarnings("ignore")
pd.set_option("display.width", 220, "display.max_rows", 200)
STAGES = {"app_ent": "Application -> approval", "ent_bp": "Approval -> building permit",
          "bp_co": "Building permit -> occupancy"}
PORTAL_KEYS = {"YORBA LINDA": "yorba_linda", "LAGUNA BEACH": "laguna_beach"}


def header(t):
    print(f"\n{'=' * 8} {t} {'=' * (80 - len(t))}")


def fences(v: pd.Series):
    q1, q3 = v.quantile([.25, .75])
    return q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)


def profile(b: pd.DataFrame, cities, stage) -> pd.DataFrame:
    rows = []
    for c in cities:
        v = b[(b.city == c) & (b.stage == stage)].months.dropna()
        if v.empty:
            continue
        lo, hi = fences(v)
        rows.append({"city": c, "batches": len(v), "min": v.min(), "p10": v.quantile(.1),
                     "q1": v.quantile(.25), "median": v.median(), "q3": v.quantile(.75),
                     "p90": v.quantile(.9), "max": v.max(), "mean": v.mean(),
                     "same_day": (v == 0).mean(), "under_1mo": (v < 1).mean(),
                     "high_fence": hi, "n_high": int((v > hi).sum()), "n_low": int((v < lo).sum()),
                     "median_wo_iqr_outliers": v[(v >= lo) & (v <= hi)].median(),
                     "median_wo_same_day": v[v > 0].median(),
                     "still_waiting": int(b[(b.city == c) & (b.stage == stage)].still_waiting.sum())})
    return pd.DataFrame(rows).round(2)


def outliers(fin: pd.DataFrame, city, stage) -> pd.DataFrame:
    f = fin[(fin.city == city) & (fin.stage == stage)]
    g = f.groupby("start_date").agg(months=("months", "median"), parcels=("months", "size"),
                                    units=("units", "sum"),
                                    unit_types=("unit_cat", lambda s: ",".join(sorted(set(s)))),
                                    conflicting_dates=("conflict", "mean")).reset_index()
    _, hi = fences(g.months)
    o = g[(g.months > hi) | (g.months < 1)].sort_values("months")
    o["start_date"] = pd.to_datetime(o.start_date).dt.date
    o["kind"] = np.where(o.months > hi, f"high (> {hi:.1f})", "under 1 month")
    return o.round(2)


def main(cities):
    r = build(1, 200)
    p = r["projects"]
    p = p[p.city.isin(cities)]
    d = durations(p, pd.Timestamp(DATA_PULLED)).merge(
        p[["project_id", "unit_cat", "units", "conflict", "ent_date", "bp_date", "co_date"]], on="project_id")
    b = batches(d)
    fin = d[d.months.notna()].copy()
    fin["start_year"] = pd.to_datetime(fin.start_date).dt.year

    header("1. Projects in the comparison (owner, non-ADU, 1-200 units)")
    print(p.groupby("city").agg(projects=("project_id", "size"),
                                pending_applications=("match_method", lambda s: (s == "application_only").sum()),
                                median_units=("units", "median"), max_units=("units", "max"),
                                share_conflicting_dates=("conflict", "mean")).round(2).to_string())
    print(pd.crosstab(p.city, p.unit_cat).to_string())

    for st, label in STAGES.items():
        header(f"2. {label}: distribution by approval batch")
        print(profile(b, cities, st).to_string(index=False))
        header(f"3. {label}: outlier batches (above the 1.5 x IQR fence, or under 1 month)")
        for c in cities:
            print(f"-- {c}")
            print(outliers(fin, c, st).to_string(index=False))
        header(f"4. {label}: median months by start year (parcels)")
        t = fin[fin.stage == st].groupby(["city", "start_year"]).months.agg(["median", "size"]).round(1)
        print(t.unstack(0).to_string())

    header("5. Same-day reporting: one APR row carrying several stage dates")
    a2 = ownership_rows(clean_a2(load_raw()[1]))
    a2 = a2[a2.city.isin(cities)]
    two = a2[a2.ent_date.notna() & a2.bp_date.notna()]
    three = a2[a2.ent_date.notna() & a2.bp_date.notna() & a2.co_date.notna()]
    out = pd.DataFrame({
        "rows_with_approval_and_permit": two.groupby(["city", "year"]).size(),
        "  of which same day": two[two.ent_date == two.bp_date].groupby(["city", "year"]).size(),
        "rows_with_all_three": three.groupby(["city", "year"]).size(),
        "  of which all equal": three[(three.ent_date == three.bp_date) & (three.bp_date == three.co_date)]
        .groupby(["city", "year"]).size()}).fillna(0).astype(int)
    print(out.to_string())

    header("6. Earliest approval (as ranked) vs last approval before the permit (HCD wording)")
    pp = p[p.ent_date.notna() & p.bp_date.notna()].copy()
    last = []
    for _, x in pp.iterrows():
        rows = a2[(a2.city == x.city) & (a2.apn_norm == x.apn_norm)] if x.apn_norm else a2.iloc[0:0]
        e = rows.ent_date[rows.ent_date <= x.bp_date]
        last.append(e.max() if len(e) else x.ent_date)
    pp["ent_last"] = last
    pp["m_first"] = (pp.bp_date - pp.ent_date).dt.days / DAYS_PER_MONTH
    pp["m_last"] = (pp.bp_date - pp.ent_last).dt.days / DAYS_PER_MONTH
    pp = pp[pp.m_first >= 0]
    for c in cities:
        z = pp[pp.city == c]
        print(f"  {c}: {len(z)} projects; approval date changes for {(z.ent_last != z.ent_date).sum()}; "
              f"batch median {z.groupby('ent_date').m_first.median().median():.1f} -> "
              f"{z.groupby('ent_last').m_last.median().median():.1f} months")

    header("7. Sensitivity: approval -> permit median (batches) with each suspect group removed")
    e = d[d.stage == "ent_bp"].copy()
    e["sy"] = pd.to_datetime(e.start_date).dt.year
    same3 = (e.ent_date == e.bp_date) & (e.bp_date == e.co_date)
    keep = []
    for c in cities:
        bc = batches(e[e.city == c])
        _, hi = fences(bc.months.dropna())
        keep += list(bc[(bc.months <= hi) | bc.months.isna()].start_date)
    cases = {"As ranked": e, "Without same-day batches": e[e.months != 0],
             "Without approval = permit = occupancy projects": e[~same3],
             "Without 2020 approvals": e[e.sy != 2020],
             "Without approvals before 2018": e[e.sy >= 2018],
             "Approvals 2021 or later only": e[e.sy >= 2021],
             "Without each city's IQR outliers": e[e.start_date.isin(keep)]}
    rows = []
    for k, x in cases.items():
        row = {"case": k}
        for c in cities:
            v = batches(x[x.city == c]).months.dropna()
            row[c] = f"{v.median():.1f} ({len(v)})"
            row[c + "_m"] = v.median()
        row["gap"] = f"{row[cities[1] + '_m'] / max(row[cities[0] + '_m'], 0.01):.1f}x"
        rows.append(row)
    print(pd.DataFrame(rows)[["case"] + cities + ["gap"]].to_string(index=False))

    header("8. Against each city's own portal (cache from apr_compare.py --pipeline)")
    for c in cities:
        f = PORTAL / "cache" / PORTAL_KEYS.get(c, "") / "pipeline_check.csv"
        if not f.exists():
            print(f"  {c}: no portal check cached (run apr_compare.py --city ... --pipeline)")
            continue
        m = pd.read_csv(f, parse_dates=["start_date", "apr_permit", "portal_issued", "portal_applied"])
        fn = m[m.apr_months.notna()]
        hit = fn[fn.portal_issued.notna()]
        same = (hit.apr_permit == hit.portal_issued).sum()
        miss = fn[fn.portal_issued.isna()]
        w = m[m.still_waiting]
        apr_b = batches(hit.assign(months=hit.apr_months, stage="s", city="x", order_excluded=False)).months
        por_b = batches(hit.assign(months=hit.portal_months, stage="s", city="x", order_excluded=False)).months
        print(f"  {c}: {len(fn)} finished; {len(hit)} matched in portal, {same} same permit date; "
              f"matched-only median {np.median(apr_b):.1f} (APR) / {np.median(por_b):.1f} (portal) months "
              f"[{len(apr_b)} batches]; unmatched {len(miss)}, their APR median "
              f"{miss.apr_months.median():.1f} months; APR still waiting {len(w)}, "
              f"of which portal shows a permit issued: {w.portal_issued.notna().sum()}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cities", nargs=2, default=["YORBA LINDA", "LAGUNA BEACH"])
    main([c.upper() for c in ap.parse_args().cities])
