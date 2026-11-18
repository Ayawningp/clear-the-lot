"""Stitch yearly APR rows into one row per project.

Matching rules, applied in this order (all within one city):
  1. apn        same normalized APN
  2. prior_apn  a row's PRIOR_APN equals another row's APN
  3. address    same normalized street address, used only when a row has no APN
                (conservative: two different APNs at one address are not merged)

match_method on a project = the weakest rule needed to build it
(single_row < apn < prior_apn < address). Each stage keeps its earliest date; if the
rows disagree, conflict_<stage> is set. One APN often carries several permits (one per
home), so a bp conflict usually means phased permits, not bad data.
"""
import pandas as pd

RANK = {"single_row": 0, "apn": 1, "prior_apn": 2, "address": 3}
STAGES = ["ent", "bp", "co"]
# ASSUMPTION (team, 2026-11-17): an application with no Table A2 row counts as still waiting for
# approval only when its latest Table A status is this. A blank status is unknown, not waiting.
WAITING_STATUSES = {"Pending"}
# Same-day report flag (plan step 15). ASSUMPTION (team, 2026-11-17), chosen from the OC data:
# a city's report year is flagged when at least SAME_DAY_MIN_ROWS of its rows that carry two
# stage dates give two stages on the same day, and they are at least SAME_DAY_MIN_SHARE of those
# rows. Measured: most reports have 0 to 3 such rows; Yorba Linda 2020 has 15 of 38 (39%).
SAME_DAY_MIN_ROWS = 5
SAME_DAY_MIN_SHARE = 0.25


def ownership_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Like-for-like filter: owner tenure, no ADUs. Applied BEFORE stitching so an ADU or
    rental row on the same parcel can never leak a date into an ownership project."""
    return df[(df["TENURE"] == "Owner") & (df["UNIT_CAT"] != "ADU")].copy()


def adu_rows(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["UNIT_CAT"] == "ADU"].copy()


def _same_day(df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Per row: carries two stage dates (approval+permit or permit+occupancy); and gives two of
    them on the same day."""
    eb = df["ent_date"].notna() & df["bp_date"].notna()
    bc = df["bp_date"].notna() & df["co_date"].notna()
    same = (eb & (df["ent_date"] == df["bp_date"])) | (bc & (df["bp_date"] == df["co_date"]))
    return (eb | bc), same


def same_day_reports(df: pd.DataFrame) -> pd.DataFrame:
    """One row per city report year: rows with two stage dates, how many give two stages on the
    same day, the share, and whether the report is flagged."""
    multi, same = _same_day(df)
    g = df.assign(_multi=multi, _same=same).groupby(["city", "year"])
    out = pd.DataFrame({"rows_two_dates": g["_multi"].sum(), "same_day_rows": g["_same"].sum()})
    out["share"] = (out["same_day_rows"] / out["rows_two_dates"]).fillna(0.0)
    out["flagged"] = (out["same_day_rows"] >= SAME_DAY_MIN_ROWS) & (out["share"] >= SAME_DAY_MIN_SHARE)
    return out.reset_index()


def drop_same_day_rows(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Drop the same-day rows of flagged reports, before stitching (plan step 15). A home approved,
    permitted and occupied on one day is not possible, and a report full of such rows looks filled
    in rather than measured. Only those rows go: the rest of the report and the city stay.
    Returns (kept rows, the report table)."""
    reports = same_day_reports(df)
    flagged = set(map(tuple, reports.loc[reports["flagged"], ["city", "year"]].to_numpy()))
    _, same = _same_day(df)
    in_flagged = pd.Series([(c, y) in flagged for c, y in zip(df["city"], df["year"])], index=df.index)
    return df[~(same & in_flagged)].copy(), reports


class _DSU:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def _link(df: pd.DataFrame):
    n = len(df)
    dsu = _DSU(n)
    method = ["single_row"] * n
    city = df["city"].tolist()
    apn = df["apn_norm"].tolist()
    prior = df["prior_apn_norm"].tolist()
    addr = df["addr_norm"].tolist()

    def mark(i, j, m):
        dsu.union(i, j)
        for k in (i, j):
            if RANK[m] > RANK[method[k]]:
                method[k] = m

    # 1. exact APN
    first_by_apn = {}
    for i in range(n):
        if apn[i]:
            key = (city[i], apn[i])
            if key in first_by_apn:
                mark(first_by_apn[key], i, "apn")
            else:
                first_by_apn[key] = i
    # 2. prior APN -> current APN
    for i in range(n):
        if prior[i] and prior[i] != apn[i]:
            j = first_by_apn.get((city[i], prior[i]))
            if j is not None:
                mark(j, i, "prior_apn")
    # 3. address, only for rows without an APN
    first_by_addr = {}
    for i in range(n):
        if addr[i] and apn[i]:
            first_by_addr.setdefault((city[i], addr[i]), i)
    for i in range(n):
        if addr[i] and not apn[i]:
            key = (city[i], addr[i])
            if key in first_by_addr:
                mark(first_by_addr[key], i, "address")
            else:
                first_by_addr[key] = i
    return [dsu.find(i) for i in range(n)], method


def stitch(df: pd.DataFrame) -> pd.DataFrame:
    """One row per project. Input: output of clean.clean_a2 (optionally filtered)."""
    df = df.reset_index(drop=True).copy()
    if df.empty:
        return pd.DataFrame(columns=["project_id", "city", "match_method", "conflict", "order_issue"]
                            + [f"{s}_date" for s in STAGES])
    roots, method = _link(df)
    df["_root"] = roots
    df["_method_rank"] = [RANK[m] for m in method]

    g = df.groupby("_root", sort=False)
    out = pd.DataFrame({
        "city": g["city"].first(),
        "apn_norm": g["apn_norm"].agg(lambda s: next((x for x in s if x), "")),
        "unit_cat": g["UNIT_CAT"].agg(lambda s: s.mode().iat[0]),
        "tenure": g["TENURE"].agg(lambda s: s.mode().iat[0]),
        "n_rows": g.size(),
        "n_years": g["year"].nunique(),
        "first_year": g["year"].min(),
        "last_year": g["year"].max(),
        "sb35": g["sb35"].any(),
        "units": pd.concat([g["ent_units"].sum(), g["bp_units"].sum(), g["co_units"].sum()],
                           axis=1).max(axis=1),
        "_method_rank": g["_method_rank"].max(),
    })
    inv = {v: k for k, v in RANK.items()}
    out["match_method"] = out["_method_rank"].map(inv)
    for s in STAGES:
        col = f"{s}_date"
        out[col] = g[col].min()
        out[f"conflict_{s}"] = g[col].nunique() > 1
        # A yearly report should not hold a date after its own year. Earlier dates are normal:
        # a permit row carries the project's older approval date forward.
        df[f"_late_{s}"] = (df[col].dt.year > df["year"]).fillna(False).astype(bool)
        out[f"late_{s}"] = df.groupby("_root", sort=False)[f"_late_{s}"].any()
    out["conflict"] = out[[f"conflict_{s}" for s in STAGES]].any(axis=1)

    # order check: a later stage dated before an earlier one
    e, b, c = out["ent_date"], out["bp_date"], out["co_date"]
    out["order_issue_ent_bp"] = (b < e).fillna(False)
    out["order_issue_bp_co"] = (c < b).fillna(False)
    out["order_issue_ent_co"] = (c < e).fillna(False)
    out["order_issue"] = out[["order_issue_ent_bp", "order_issue_bp_co", "order_issue_ent_co"]].any(axis=1)

    out = out.drop(columns="_method_rank").reset_index(drop=True)
    out.insert(0, "project_id", range(1, len(out) + 1))
    return out


def attach_applications(projects: pd.DataFrame, a_clean: pd.DataFrame) -> pd.DataFrame:
    """Join Table A application dates onto projects by (city, APN), then by prior APN.
    Adds app_date (earliest), conflict_app, sb35_app and app_match. Address joins are
    not attempted for Table A."""
    p = projects.copy()
    a = a_clean[a_clean["apn_norm"] != ""]
    a = a.assign(_late_app=(a["app_date"].dt.year > a["year"]).fillna(False).astype(bool))
    grp = a.groupby(["city", "apn_norm"])
    apps = pd.DataFrame({
        "app_date": grp["app_date"].min(),
        "conflict_app": grp["app_date"].nunique() > 1,
        "sb35_app": grp["sb35"].any(),
        "late_app": grp["_late_app"].any(),
    }).reset_index()
    p = p.merge(apps, on=["city", "apn_norm"], how="left")
    p["app_match"] = p["app_date"].notna().map({True: "apn", False: ""})
    p["conflict_app"] = p["conflict_app"].astype("boolean").fillna(False).astype(bool)
    p["sb35_app"] = p["sb35_app"].astype("boolean").fillna(False).astype(bool)
    p["late_app"] = p["late_app"].astype("boolean").fillna(False).astype(bool)
    p["order_issue_app_ent"] = (p["ent_date"] < p["app_date"]).fillna(False)
    p["conflict"] = p["conflict"] | p["conflict_app"]
    p["order_issue"] = p["order_issue"] | p["order_issue_app_ent"]
    p["streamlined"] = p["sb35"] | p["sb35_app"]
    return p


def pending_applications(a_clean: pd.DataFrame, a2_clean: pd.DataFrame, first_id: int) -> pd.DataFrame:
    """Applications with no approval yet, as projects with an app_date and nothing after it,
    so the approval wait can count who is still waiting (plan step 4).

    attach_applications only adds dates to projects that already have a Table A2 row, so an
    application never approved was invisible. Here: owner, non-ADU Table A rows (the same
    filter as ownership_rows), grouped by city and APN, whose APN appears in NO Table A2 row of
    that city (any tenure, as APN or prior APN) and whose latest status is in WAITING_STATUSES.
    Rows with no APN are skipped: they can't be told apart across years.

    Limits: an application approved under a different APN than it was filed under shows as
    waiting here by mistake. The APR has no cancellation data, so "still waiting" means "no
    further activity reported"."""
    cols = list(stitch(a2_clean.iloc[0:0]).columns)
    a = ownership_rows(a_clean)
    a = a[(a["apn_norm"] != "") & a["app_date"].notna()]
    if a.empty or "app_status" not in a:
        return pd.DataFrame(columns=cols)
    known = set(zip(a2_clean["city"], a2_clean["apn_norm"])) | set(zip(a2_clean["city"], a2_clean["prior_apn_norm"]))
    a = a[[(c, k) not in known for c, k in zip(a["city"], a["apn_norm"])]]
    a = a.sort_values("year")
    g = a.groupby(["city", "apn_norm"], sort=True)
    out = pd.DataFrame({
        "unit_cat": g["UNIT_CAT"].agg(lambda s: s.mode().iat[0]),
        "tenure": g["TENURE"].agg(lambda s: s.mode().iat[0]),
        "n_rows": g.size(),
        "n_years": g["year"].nunique(),
        "first_year": g["year"].min(),
        "last_year": g["year"].max(),
        "sb35": g["sb35"].any(),
        "units": g["proposed_units"].max(),
        "app_date": g["app_date"].min(),
        "app_status": g["app_status"].last(),
    }).reset_index()
    late = (a["app_date"].dt.year > a["year"]).groupby([a["city"], a["apn_norm"]]).any()
    out["late_app"] = late.reindex(pd.MultiIndex.from_frame(out[["city", "apn_norm"]])).to_numpy()
    out = out[out["app_status"].isin(WAITING_STATUSES)].drop(columns="app_status")
    for s in STAGES:
        out[f"{s}_date"] = pd.NaT
        out[f"conflict_{s}"] = False
        out[f"late_{s}"] = False
    for c in ("conflict", "order_issue", "order_issue_ent_bp", "order_issue_bp_co",
              "order_issue_ent_co", "order_issue_app_ent", "conflict_app", "sb35_app"):
        out[c] = False
    out["match_method"] = "application_only"
    out["app_match"] = "pending"
    out["streamlined"] = out["sb35"]
    out.insert(0, "project_id", range(first_id, first_id + len(out)))
    return out.reset_index(drop=True)


def match_rate(projects: pd.DataFrame) -> dict:
    """Share of projects whose rows span more than one reporting year (i.e. a cross-year link
    was made), plus counts by match_method."""
    n = len(projects)
    cross = int((projects["n_years"] > 1).sum()) if n else 0
    return {
        "projects": n,
        "cross_year_projects": cross,
        "cross_year_rate": cross / n if n else 0.0,
        "by_method": projects["match_method"].value_counts().to_dict() if n else {},
    }
