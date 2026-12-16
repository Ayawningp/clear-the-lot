"""Exploratory check of every city portal pulled so far against the state APR, with a focus on outliers.

Prototype, not legal or financial advice. Local files only, no network. Prints city-level figures
(counts, medians, shares), never a record. A long wait does not prove the city caused it.

Four checks:
  1. Counts: housing permits the portal shows issued each year vs the APR's permit rows and units
     reported for that year (rows whose BP_ISSUE_DT1 falls in their report year).
  2. Medians: the ranking's APR medians (pipeline.py, as published) vs the same wait from the
     portal, plus a like-for-like APR median (projects with that stage's end date in 2023 or later,
     one value per project, not batched).
  3. Matched pairs (apr_compare.py's cache): how often the two sources give the same date.
  4. Outliers: impossible (negative) and very long waits in the portal files, and which record
     types they come from.

Run:  python eda_portals.py
Needs data/portal/<city>_master.csv (portal_master.py; it includes <city>_permits_untyped.csv when present) and data/portal/cache/<city>/apr_compare.csv
(apr_compare.py) for each city; cities without them are listed and skipped.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
PORTAL = ROOT / "data" / "portal"
SAMPLE = ROOT / "data" / "sample"
DPM = 30.4375                      # days per month, as timelines.DAYS_PER_MONTH
YEARS = (2023, 2024, 2025)         # APR report years the portal pulls can cover
LONG_DAYS = 3 * 365                # ASSUMPTION: a wait over 3 years is "very long" for this check
ADU_WORDS = ("ADU", "Accessory Dwelling", "ACCESSORY DWELLING", "JADU")


def months(days: pd.Series) -> pd.Series:
    return pd.to_numeric(days, errors="coerce") / DPM


def med(v) -> float:
    v = pd.Series(v).dropna()
    return float(v.median()) if len(v) else np.nan


def is_adu(case_type: str, work_class: str = "") -> bool:
    t = f"{case_type} {work_class}"
    return any(w in t for w in ADU_WORDS)


def header(t: str) -> None:
    print(f"\n{'=' * 6} {t} {'=' * max(4, 90 - len(t))}")


def load_cities() -> dict:
    cities = json.loads((PORTAL / "cities.json").read_text(encoding="utf-8"))
    out = {}
    for key, c in cities.items():
        if key.startswith("_") or not isinstance(c, dict):
            continue
        if (PORTAL / f"{key}_master.csv").exists():
            out[key] = c
    return out


def portal_frame(key: str) -> pd.DataFrame:
    m = pd.read_csv(PORTAL / f"{key}_master.csv", dtype=str).fillna("")
    for col in ("applied", "issued", "completed"):
        m[col] = pd.to_datetime(m[col], errors="coerce")
    # A permit whose wait starts at an ADU application record (permit_start_rule, Costa Mesa) is an ADU.
    start = m["permit_start_type"] if "permit_start_type" in m else pd.Series("", index=m.index)
    m["adu"] = [is_adu(t, f"{w} {st}") for t, w, st in zip(m["case_type"], m["work_class"], start)]
    m["hp"] = m["is_housing_permit"].eq("yes")
    m["ent"] = m["is_entitlement"].eq("yes")
    return m


# ---------------------------------------------------------------- 1. counts

def apr_counts(a2: pd.DataFrame, city: str, any_report: bool = False) -> pd.DataFrame:
    """APR rows with a building permit. Default: the permit date falls in the row's own report year.
    any_report: one row per distinct (parcel, address, unit type, permit date), whichever year's report
    listed it, since some cities list a permit only in a later report (La Habra)."""
    c = a2[a2["JURIS_NAME"] == city.upper()].copy()
    c["bp"] = pd.to_datetime(c["BP_ISSUE_DT1"], errors="coerce")
    if any_report:
        c = c[c["bp"].notna()].drop_duplicates(["APN", "STREET_ADDRESS", "UNIT_CAT", "BP_ISSUE_DT1"])
    else:
        c = c[c["bp"].dt.year == c["YEAR"].astype(int)]
    c["adu"] = c["UNIT_CAT"].eq("ADU")
    c["units"] = pd.to_numeric(c["NO_BUILDING_PERMITS"], errors="coerce").fillna(0)
    return c


def pull_start(key: str) -> pd.Timestamp:
    """When the pull really begins: the first application year holding at least 20% of the busiest
    year's permits (ASSUMPTION). A few older records come in linked to newer ones (Laguna Beach has
    permits back to 2001 and placeholder 1901 dates, but its pull begins in 2023)."""
    f = PORTAL / f"{key}_permits.csv"
    a = pd.to_datetime(pd.read_csv(f, dtype=str)["applied"], errors="coerce").dropna()
    y = a.dt.year.value_counts()
    first = int(min(k for k, v in y.items() if v >= 0.2 * y.max()))
    return a[a.dt.year == first].min()


def counts_table(cities: dict, a2: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for key, c in cities.items():
        m = portal_frame(key)
        hp = m[m["hp"]]
        first = pull_start(key)
        apr, apr_any = apr_counts(a2, c["name"]), apr_counts(a2, c["name"], any_report=True)
        for y in YEARS:
            for adu in (True, False):
                p = hp[(hp["issued"].dt.year == y) & (hp["adu"] == adu)]
                r = apr[(apr["bp"].dt.year == y) & (apr["adu"] == adu)]
                r2 = apr_any[(apr_any["bp"].dt.year == y) & (apr_any["adu"] == adu)]
                rows.append({"city": c["name"], "year": y, "kind": "ADU" if adu else "other",
                             "portal_permits": len(p), "apr_rows": len(r), "apr_rows_any_report": len(r2),
                             "apr_units": int(r["units"].sum()),
                             "pull_from": first.date() if pd.notna(first) else None})
    t = pd.DataFrame(rows)
    # Permits issued in year y but applied before the pull began are missing from the portal side.
    t["window_ok"] = [pd.notna(f) and f <= pd.Timestamp(f"{y - 1}-07-01").date()
                      for f, y in zip(t["pull_from"], t["year"])]
    t["ratio_rows"] = (t["portal_permits"] / t["apr_rows"].replace(0, np.nan)).round(2)
    t["ratio_any"] = (t["portal_permits"] / t["apr_rows_any_report"].replace(0, np.nan)).round(2)
    t["ratio_units"] = (t["portal_permits"] / t["apr_units"].replace(0, np.nan)).round(2)
    return t


# ---------------------------------------------------------------- 2. medians

def apr_medians() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    import pipeline
    r = pipeline.build()
    s = r["summary"].set_index(["city", "stage"])
    adu = r["summary_adu_no_approval"].set_index(["city", "stage"])
    return s, adu, r["projects"]


def like_for_like(projects: pd.DataFrame, city: str, start: str, end: str, adu=None) -> tuple[float, int]:
    p = projects[(projects["city"] == city.upper()) & projects[start].notna() & projects[end].notna()]
    if adu is not None:
        p = p[p["is_adu"] == adu]
    p = p[p[end] >= pd.Timestamp("2023-01-01")]
    d = (p[end] - p[start]).dt.days
    d = d[d >= 0]
    return med(d / DPM), len(d)


def medians_table(cities: dict, s, adu_s, projects) -> pd.DataFrame:
    rows = []

    def ranked(city, stage, table=s):
        k = (city.upper(), stage)
        if k not in table.index:
            return np.nan, 0
        x = table.loc[k]
        return float(x["median"]) if pd.notna(x["median"]) else np.nan, int(x["n"])

    for key, c in cities.items():
        name, m = c["name"], portal_frame(key)
        hp = m[m["hp"]]
        ent = m[m["ent"]]
        # approval wait
        pv = months(ent["days_apply_to_approval"]).dropna()
        av, an = ranked(name, "app_ent")
        lv, ln = like_for_like(projects, name, "app_date", "ent_date")
        rows.append({"city": name, "wait": "approval (application -> approval)", "portal_med": med(pv),
                     "portal_n": len(pv), "apr_ranked": av, "apr_ranked_n": an, "apr_2023on": lv, "apr_2023on_n": ln})
        # permit wait, approval -> permit
        pv = months(hp["days_approval_to_permit"]).dropna()
        av, an = ranked(name, "ent_bp")
        lv, ln = like_for_like(projects, name, "ent_date", "bp_date")
        rows.append({"city": name, "wait": "permit (approval -> permit)", "portal_med": med(pv),
                     "portal_n": len(pv), "apr_ranked": av, "apr_ranked_n": an, "apr_2023on": lv, "apr_2023on_n": ln})
        # ADU application -> permit (the APR's extra figure: ADUs with no approval step)
        pv = months(hp.loc[hp["adu"], "days_apply_to_issue"]).dropna()
        av, an = ranked(name, "app_bp", adu_s)
        lv, ln = like_for_like(projects[projects["ent_date"].isna()], name, "app_date", "bp_date", adu=True)
        rows.append({"city": name, "wait": "ADU (application -> permit)", "portal_med": med(pv),
                     "portal_n": len(pv), "apr_ranked": av, "apr_ranked_n": an, "apr_2023on": lv, "apr_2023on_n": ln})
        # portal only: non-ADU building application -> issue (no APR counterpart)
        pv = months(hp.loc[~hp["adu"], "days_apply_to_issue"]).dropna()
        rows.append({"city": name, "wait": "other homes (building application -> issue), portal only",
                     "portal_med": med(pv), "portal_n": len(pv), "apr_ranked": np.nan, "apr_ranked_n": 0,
                     "apr_2023on": np.nan, "apr_2023on_n": 0})
    t = pd.DataFrame(rows)
    t["gap_vs_2023on"] = (t["portal_med"] - t["apr_2023on"]).round(1)
    return t


# ---------------------------------------------------------------- 3. matched pairs

def pairs_table(cities: dict) -> pd.DataFrame:
    rows = []
    for key, c in cities.items():
        f = PORTAL / "cache" / key / "apr_compare.csv"
        if not f.exists():
            continue
        p = pd.read_csv(f, dtype=str).fillna("")
        for col in ("apr_permit", "portal_issued", "portal_applied", "apr_approved"):
            p[col] = pd.to_datetime(p[col], errors="coerce")
        d = (p["apr_permit"] - p["portal_issued"]).dt.days
        rows.append({"city": c["name"], "matched": len(p),
                     "same_issue_date": int((d == 0).sum()),
                     "apr_eq_portal_applied": int((p["apr_permit"] == p["portal_applied"]).sum()),
                     "off_over_30d": int((d.abs() > 30).sum()),
                     "worst_gap_days": int(d.abs().max()) if d.notna().any() else None})
    t = pd.DataFrame(rows)
    if len(t):
        t["same_share"] = (t["same_issue_date"] / t["matched"]).round(3)
    return t


# ---------------------------------------------------------------- 4. outliers

MEASURES = {"days_apply_to_issue": "building application -> issue",
            "days_approval_to_permit": "approval -> permit",
            "days_apply_to_approval": "application -> approval"}


def placeholder_dates(cities: dict) -> pd.DataFrame:
    """Dates before 2000 in the whole pull (every record, not only housing): placeholders like
    1901-01-01 or typing errors. ASSUMPTION: no record in these pulls was really filed before 2000."""
    rows = []
    for key, c in cities.items():
        for group in ("permits", "plans"):
            f = PORTAL / f"{key}_{group}.csv"
            if not f.exists():
                continue
            d = pd.read_csv(f, dtype=str)
            for col in ("applied", "issued", "completed"):
                if col in d:
                    v = pd.to_datetime(d[col], errors="coerce")
                    n = int((v < pd.Timestamp("2000-01-01")).sum())
                    if n:
                        rows.append({"city": c["name"], "file": group, "date": col, "before_2000": n,
                                     "of_records": len(d), "earliest": v.min().date()})
    return pd.DataFrame(rows)


def outliers_table(cities: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, by_type = [], []
    for key, c in cities.items():
        m = portal_frame(key)
        for col, label in MEASURES.items():
            sub = m[m["ent"]] if col == "days_apply_to_approval" else m[m["hp"]]
            d = pd.to_numeric(sub[col], errors="coerce")
            ok = d.notna()
            if not ok.any():
                continue
            v, s2 = d[ok], sub[ok]
            q1, q3 = v.quantile([.25, .75])
            fence = q3 + 1.5 * (q3 - q1)
            hi = v > fence
            rows.append({"city": c["name"], "measure": label, "n": int(len(v)),
                         "median_mo": round(v.median() / DPM, 1), "p90_mo": round(v.quantile(.9) / DPM, 1),
                         "max_mo": round(v.max() / DPM, 1), "negative": int((v < 0).sum()),
                         "median_no_neg_mo": round(v[v >= 0].median() / DPM, 1),
                         "same_day": int((v == 0).sum()), "over_3y": int((v > LONG_DAYS).sum()),
                         "above_fence": int(hi.sum()), "fence_mo": round(fence / DPM, 1)})
            for t, n in s2.loc[hi | (v < 0), "case_type"].value_counts().items():
                by_type.append({"city": c["name"], "measure": label, "case_type": t, "outliers": int(n),
                                "of_type": int((s2["case_type"] == t).sum())})
    return pd.DataFrame(rows), pd.DataFrame(by_type)


def untyped_effect(cities: dict) -> None:
    """Cities whose master holds untyped permits (ggpermits.py --untyped): how many, and the ADU
    application -> permit median with and without them. Their issue dates were matched to the APR,
    so they add to the counts above but are kept out of the matched-pairs check."""
    for key, c in cities.items():
        m = portal_frame(key)
        hp = m[m["hp"]]
        u = hp["case_type"].eq("Untyped")
        if not u.any():
            continue
        yrs = hp.loc[u, "issued"].dt.year.value_counts().sort_index()
        adu = hp[hp["adu"]]
        d_all = months(adu["days_apply_to_issue"])
        d_typed = months(adu.loc[~adu["case_type"].eq("Untyped"), "days_apply_to_issue"])
        d_un = months(adu.loc[adu["case_type"].eq("Untyped"), "days_apply_to_issue"])
        print(f"\n{c['name']}: {int(u.sum())} untyped housing permits in the counts "
              f"(issued by year: {', '.join(f'{int(y)} {n}' for y, n in yrs.items())}). "
              f"ADU application -> permit median: {med(d_all):.1f} months with them ({d_all.notna().sum()}), "
              f"{med(d_typed):.1f} typed only ({d_typed.notna().sum()}), {med(d_un):.1f} untyped only ({d_un.notna().sum()}).")


def main() -> None:
    pd.set_option("display.width", 250, "display.max_rows", 400, "display.max_columns", 30)
    cities = load_cities()
    skipped = [k for k in ("mission_viejo", "huntington_beach", "yorba_linda", "seal_beach") if k not in cities]
    print(f"Portal cities with a master file: {len(cities)} ({', '.join(c['name'] for c in cities.values())}).")
    print(f"Skipped (no master file on this machine): {', '.join(skipped)}.")
    a2 = pd.read_csv(SAMPLE / "oc_tablea2.csv", dtype=str)

    header("1. COUNTS: portal housing permits issued vs APR permit rows/units, by report year")
    t = counts_table(cities, a2)
    print("window_ok = the pull starts by July 1 of the year before, so permits issued that year are mostly in it.")
    print(t.to_string(index=False))
    ok = t[t["window_ok"]].groupby(["city", "kind"])[["portal_permits", "apr_rows", "apr_rows_any_report",
                                                       "apr_units"]].sum()
    both = t[t["window_ok"]].groupby("city")[["portal_permits", "apr_rows", "apr_rows_any_report", "apr_units"]].sum()
    both.index = pd.MultiIndex.from_tuples([(c, "all homes") for c in both.index], names=["city", "kind"])
    ok = pd.concat([ok, both]).sort_index()   # 'all homes': fair where a portal's ADU types do not say ADU
    ok["ratio_any"] = (ok["portal_permits"] / ok["apr_rows_any_report"].replace(0, np.nan)).round(2)
    ok["ratio_rows"] = (ok["portal_permits"] / ok["apr_rows"].replace(0, np.nan)).round(2)
    ok["ratio_units"] = (ok["portal_permits"] / ok["apr_units"].replace(0, np.nan)).round(2)
    print("\nYears inside the window only, summed:")
    print(ok.to_string())

    untyped_effect(cities)

    header("2. MEDIANS (months): the APR ranking and a like-for-like APR figure vs the portal")
    s, adu_s, projects = apr_medians()
    mt = medians_table(cities, s, adu_s, projects)
    print("apr_ranked = the published figure (batches, all years); apr_2023on = one value per project, end date 2023+.")
    print(mt.round(1).to_string(index=False))

    header("3. MATCHED PAIRS (apr_compare.py): does the APR permit date equal the portal's issue date?")
    print(pairs_table(cities).to_string(index=False))

    header("4. OUTLIERS in the portal waits (housing permits; approvals for application -> approval)")
    o, bt = outliers_table(cities)
    print(f"fence = Q3 + 1.5 x IQR; over_3y = over {LONG_DAYS} days (ASSUMPTION).")
    print(o.to_string(index=False))
    print("\nmedian_no_neg_mo = the median with negative waits dropped. Dates before 2000 anywhere in the pulls (placeholders or typing errors):")
    print(placeholder_dates(cities).to_string(index=False))
    print("\nRecord types behind the outliers (above the fence or negative), largest first:")
    if len(bt):
        print(bt.sort_values("outliers", ascending=False).head(40).to_string(index=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
