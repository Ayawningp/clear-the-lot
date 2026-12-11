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
# Revised 2026-11-20: "Pending" can also mean nobody updated the record (Yorba Linda's portal has
# planning records "Pending" since 2023 with no history), so a Pending application is split into
# three groups by pending_status: "waiting", "status_unknown" (filed longer ago than
# STALE_PENDING_QUANTILE of finished approval waits) and "portal_contradicted" (the city's portal
# shows a later approval or housing permit on the parcel; set in pipeline.py). Only "waiting"
# counts as still waiting.
WAITING_STATUSES = {"Pending"}
# ASSUMPTION (team, 2026-11-20): a Pending application older than the 90th percentile of finished
# Orange County approval waits (application -> approval, in batches) is "status unknown".
# Based on the data, not on any rule: 9 in 10 approvals that did happen came sooner than this.
STALE_PENDING_QUANTILE = 0.9
# Team decision 2026-11-20: ADUs count, because they add homes. All ADUs whatever tenure the APR
# gives (about 4 in 5 OC ADU rows are reported as rentals); other home types stay owner-only.
# ASSUMPTION: an ADU and the main house on one parcel are separate projects, so ADU rows are
# stitched apart from other rows and never lend each other dates.
INCLUDE_ADUS = True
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


def ranked_rows(df: pd.DataFrame, include_adus: bool = INCLUDE_ADUS) -> pd.DataFrame:
    """Rows the ranking uses: owner, non-ADU rows, plus every ADU row when include_adus."""
    keep = (df["TENURE"] == "Owner") & (df["UNIT_CAT"] != "ADU")
    if include_adus:
        keep |= df["UNIT_CAT"] == "ADU"
    return df[keep].copy()


def stitch_by_kind(df: pd.DataFrame) -> pd.DataFrame:
    """stitch() run separately on ADU rows and on all other rows, so an ADU and the main house on
    the same parcel stay two projects. Adds is_adu; project_id runs on across both."""
    parts = []
    for adu in (False, True):
        sub = df[(df["UNIT_CAT"] == "ADU") == adu]
        if sub.empty:
            continue
        p = stitch(sub)
        p["is_adu"] = adu
        parts.append(p)
    if not parts:
        out = stitch(df)
        out["is_adu"] = pd.Series(dtype=bool)
        return out
    out = pd.concat(parts, ignore_index=True)
    out["project_id"] = range(1, len(out) + 1)
    return out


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


# Planner checklist row 14 (decided 2026-12-11): an ADU row whose approval and building permit fall
# on the same day had no separate approval step (HCD APR FAQ section E question 1: a city with no
# entitlement step reports none). Its approval date is blanked in every city and report, so it
# leaves the approval wait (no end), the permit wait (no start) and approval -> move-in. Runs before
# drop_same_day_rows, so those rows no longer count toward a report's same-day share.
ADU_SAME_DAY_NO_APPROVAL = True


def recode_no_approval_step(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Blank ent_date on ADU rows where ent_date == bp_date (see ADU_SAME_DAY_NO_APPROVAL).
    Returns (rows, how many were recoded). A copy; does nothing when the switch is off."""
    if not ADU_SAME_DAY_NO_APPROVAL or df.empty:
        return df.copy(), 0
    hit = ((df["UNIT_CAT"] == "ADU") & df["ent_date"].notna() & (df["ent_date"] == df["bp_date"]))
    out = df.copy()
    out.loc[hit, "ent_date"] = pd.NaT
    return out, int(hit.sum())


def drop_same_day_rows(df: pd.DataFrame, flag_on: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Drop the same-day rows of flagged reports, before stitching (plan step 15). A home approved,
    permitted and occupied on one day is not possible, and a report full of such rows looks filled
    in rather than measured. Only those rows go: the rest of the report and the city stay.
    flag_on: the rows to flag reports on, when df has been recoded (row 14): the reports are judged
    on what the city reported, so recoding its ADU rows does not unflag a filled-in report.
    Returns (kept rows, the report table)."""
    reports = same_day_reports(df if flag_on is None else flag_on)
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
        # Parent parcel, when a row gives one that is not its own APN: lots of one tract often
        # share it (checklist row 9, timelines.batches). Hashed like the APN.
        "prior_apn_norm": df.assign(_p=df["prior_apn_norm"].where(df["prior_apn_norm"] != df["apn_norm"], ""))
                            .groupby("_root", sort=False)["_p"].agg(lambda s: next((x for x in s if x), "")),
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


# Table A field 14, PROJECT_TYPE (checklist rows 6 and 11, decided 2026-12-11). Used only from the
# 2023 reports on: every OC row is filled from 2023 and almost none before (2022 10%, earlier 2% or
# less; our count of the committed sample, 2026-12-08). Not used in the ranking.
PROJECT_TYPE_FROM_YEAR = 2023
PROJECT_TYPES = ("Ministerial", "Discretionary")


def _one_project_type(values: pd.Series) -> str:
    """The project's type when its Table A rows agree, "both" when they disagree, "" when none."""
    kinds = {v for v in values if v in PROJECT_TYPES}
    return kinds.pop() if len(kinds) == 1 else ("both" if kinds else "")


def project_types(a: pd.DataFrame, keys: list) -> pd.Series:
    """project_type per key from Table A rows of the 2023 reports on (see PROJECT_TYPE_FROM_YEAR)."""
    if "project_type" not in a:
        return pd.Series(dtype=object)
    recent = a[a["year"] >= PROJECT_TYPE_FROM_YEAR]
    return recent.groupby(keys)["project_type"].agg(_one_project_type)


def attach_applications(projects: pd.DataFrame, a_clean: pd.DataFrame) -> pd.DataFrame:
    """Join Table A application dates onto projects by (city, APN), then by prior APN.
    Adds app_date (earliest), conflict_app, sb35_app and app_match. Address joins are
    not attempted for Table A."""
    p = projects.copy()
    a = a_clean[a_clean["apn_norm"] != ""]
    a = a.assign(_late_app=(a["app_date"].dt.year > a["year"]).fillna(False).astype(bool))
    keys = ["city", "apn_norm"]
    # With ADUs stitched apart (stitch_by_kind), an ADU application joins only the ADU project.
    if "is_adu" in p and "UNIT_CAT" in a:
        a = a.assign(is_adu=a["UNIT_CAT"] == "ADU")
        p["is_adu"] = p["is_adu"].astype(bool)
        keys.append("is_adu")
    grp = a.groupby(keys)
    apps = pd.DataFrame({
        "app_date": grp["app_date"].min(),
        "conflict_app": grp["app_date"].nunique() > 1,
        "sb35_app": grp["sb35"].any(),
        "late_app": grp["_late_app"].any(),
    })
    apps["project_type"] = project_types(a, keys).reindex(apps.index)
    apps = apps.reset_index()
    p = p.merge(apps, on=keys, how="left")
    p["app_match"] = p["app_date"].notna().map({True: "apn", False: ""})
    p["conflict_app"] = p["conflict_app"].astype("boolean").fillna(False).astype(bool)
    p["sb35_app"] = p["sb35_app"].astype("boolean").fillna(False).astype(bool)
    p["late_app"] = p["late_app"].astype("boolean").fillna(False).astype(bool)
    p["project_type"] = p["project_type"].fillna("")
    p["order_issue_app_ent"] = (p["ent_date"] < p["app_date"]).fillna(False)
    p["conflict"] = p["conflict"] | p["conflict_app"]
    p["order_issue"] = p["order_issue"] | p["order_issue_app_ent"]
    p["streamlined"] = p["sb35"] | p["sb35_app"]
    return p


def flag_adu_with_house(projects: pd.DataFrame) -> pd.DataFrame:
    """adu_with_house: an ADU project whose parcel (city and APN) has a non-ADU project with the
    same application or approval date, i.e. filed with a new house. The city may hold the ADU
    decision until it decides the house (Gov. Code § 66317 per the planner checklist, unverified),
    so its wait is really the house's (checklist row 7, adopted 2026-12-02). A flag only: medians
    are unchanged. Returns a copy."""
    p = projects.copy()
    p["adu_with_house"] = False
    if "is_adu" not in p or p.empty:
        return p
    adu = p["is_adu"].astype(bool)
    house = p[~adu & (p["apn_norm"] != "")]
    keys = set()
    for c in ("app_date", "ent_date"):
        if c in house:
            h = house[house[c].notna()]
            keys |= set(zip(h["city"], h["apn_norm"], h[c]))
    hit = pd.Series(False, index=p.index)
    for c in ("app_date", "ent_date"):
        if c in p:
            hit |= pd.Series([(ci, a, d) in keys for ci, a, d in zip(p["city"], p["apn_norm"], p[c])], index=p.index)
    p["adu_with_house"] = adu & (p["apn_norm"] != "") & hit
    return p


def pending_applications(a_clean: pd.DataFrame, a2_clean: pd.DataFrame, first_id: int,
                         include_adus: bool = False,
                         stale_before: "pd.Timestamp | dict | None" = None
                         ) -> pd.DataFrame:
    """Applications with no approval yet, as projects with an app_date and nothing after it,
    so the approval wait can count who is still waiting (plan step 4).

    attach_applications only adds dates to projects that already have a Table A2 row, so an
    application never approved was invisible. Here: owner, non-ADU Table A rows (the same
    filter as ownership_rows), grouped by city and APN, whose APN appears in NO Table A2 row of
    that city (any tenure, as APN or prior APN) and whose latest status is in WAITING_STATUSES.
    Rows with no APN are skipped: they can't be told apart across years.

    With include_adus, ADU applications are added too, grouped apart from other applications.
    pending_status: "status_unknown" when the application was filed before `stale_before` (one
    date, or {is_adu: date}; see STALE_PENDING_QUANTILE), otherwise "waiting". pipeline.py may set "portal_contradicted".

    Limits: an application approved under a different APN than it was filed under shows as
    waiting here by mistake. The APR has no cancellation data, so "still waiting" means "no
    further activity reported"."""
    cols = list(stitch(a2_clean.iloc[0:0]).columns) + ["is_adu", "pending_status"]
    a = ranked_rows(a_clean, include_adus) if include_adus else ownership_rows(a_clean)
    a = a[(a["apn_norm"] != "") & a["app_date"].notna()]
    if a.empty or "app_status" not in a:
        return pd.DataFrame(columns=cols)
    known = set(zip(a2_clean["city"], a2_clean["apn_norm"])) | set(zip(a2_clean["city"], a2_clean["prior_apn_norm"]))
    a = a[[(c, k) not in known for c, k in zip(a["city"], a["apn_norm"])]]
    a = a.assign(is_adu=a["UNIT_CAT"] == "ADU").sort_values("year")
    g = a.groupby(["city", "apn_norm", "is_adu"], sort=True)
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
    late = (a["app_date"].dt.year > a["year"]).groupby([a["city"], a["apn_norm"], a["is_adu"]]).any()
    idx = pd.MultiIndex.from_frame(out[["city", "apn_norm", "is_adu"]])
    out["late_app"] = late.reindex(idx).to_numpy()
    out["project_type"] = project_types(a, ["city", "apn_norm", "is_adu"]).reindex(idx).fillna("").to_numpy()
    out = out[out["app_status"].isin(WAITING_STATUSES)].drop(columns="app_status")
    out["pending_status"] = "waiting"
    if stale_before is not None:
        cut = (out["is_adu"].map(stale_before) if isinstance(stale_before, dict)
               else pd.Series(stale_before, index=out.index))
        cut = pd.to_datetime(cut)
        out.loc[(out["app_date"] < cut).fillna(False), "pending_status"] = "status_unknown"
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
