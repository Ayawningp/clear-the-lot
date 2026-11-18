"""End-to-end: committed OC sample -> projects -> per-city stage summaries.
Run `python pipeline.py` to print match rates and project counts."""
from pathlib import Path

import pandas as pd

from clean import clean_a, clean_a2
from stitch import (attach_applications, drop_same_day_rows, match_rate, ownership_rows,
                    pending_applications, stitch)
from timelines import pooled_baseline, summarize

ROOT = Path(__file__).parent
SAMPLE = ROOT / "data" / "sample"
DATA_PULLED = "2026-11-07"    # date the team downloaded the APR CSVs from data.ca.gov


def load_raw():
    a = pd.read_csv(SAMPLE / "oc_tablea.csv", dtype=str, keep_default_na=False)
    a2 = pd.read_csv(SAMPLE / "oc_tablea2.csv", dtype=str, keep_default_na=False)
    return a, a2


def build(min_units: int = 1, max_units: int = 10_000):
    a_raw, a2_raw = load_raw()
    a, a2 = clean_a(a_raw), clean_a2(a2_raw)
    latest_year = int(a2["year"].max())
    data_end = pd.Timestamp(f"{latest_year}-12-31")

    owned = ownership_rows(a2)
    # Same-day rows in reports that look filled in are dropped before stitching (plan step 15).
    owned, same_day = drop_same_day_rows(owned)
    projects = attach_applications(stitch(owned), a)
    # Applications with no approval yet (plan step 4), so the approval wait counts who waits.
    pending = pending_applications(a, a2, first_id=int(projects["project_id"].max()) + 1)
    projects = pd.concat([projects, pending], ignore_index=True)
    projects = projects[(projects["units"] >= min_units) & (projects["units"] <= max_units)]
    pull = pd.Timestamp(DATA_PULLED)
    summary = summarize(projects, data_end=data_end, pull_date=pull)
    # countywide pool: every OC approval batch, used as the "typical" baseline in receipts
    county = pooled_baseline(projects)
    summary_split = summarize(projects, data_end=data_end, by=("city", "streamlined"), pull_date=pull)
    return {
        "projects": projects,
        "summary": summary,
        "county": county,
        "summary_split": summary_split,
        "match": match_rate(projects[projects["match_method"] != "application_only"]),
        "pending_applications": len(pending),
        "same_day_reports": same_day[same_day["flagged"]],
        "same_day_rows_dropped": int(same_day.loc[same_day["flagged"], "same_day_rows"].sum()),
        "data_end": data_end,
        "latest_year": latest_year,
        "rows_a2": len(a2), "rows_owned": len(owned), "rows_a": len(a),
    }


if __name__ == "__main__":
    pd.set_option("display.width", 200, "display.max_rows", 200)
    r = build()
    p = r["projects"]
    print("A2 rows:", r["rows_a2"], " ownership non-ADU rows:", r["rows_owned"], " projects:", len(p))
    print("match:", r["match"])
    print("app join rate:", round((p["app_date"].notna()).mean(), 3),
          " streamlined projects:", int(p["streamlined"].sum()))
    print("conflict rate:", round(p["conflict"].mean(), 3), " order issues:", int(p["order_issue"].sum()))
    print("\nunits per project:\n", p["units"].describe())
    s = r["summary"]
    piv = s.pivot_table(index="city", columns="stage", values="n", aggfunc="sum", fill_value=0)
    print("\nfinished durations per city/stage:\n", piv.sort_values("ent_bp", ascending=False))
