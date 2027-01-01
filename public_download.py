"""Build the public download files. Writes to dist/ only; publishes nothing.

Prototype, not legal or financial advice. Local files only, no network.

  waits_all_cities.csv, waits_by_city/<city>.csv      city totals, both sources, never blended
  state_permit_records_all_cities.csv, .../<city>.csv one row per state report entry (APR Table A2)
  permit_records_city_portals/<city>.csv              one row per permit, only where cities.json has publish_rows true

Columns are chosen from an allow-list, so a new column in the source never leaks. Left out: addresses, parcel
numbers, record numbers, and the codes made from them. Those codes are NOT anonymous: a parcel number has
8 digits, so trying all of them turns every code back into its parcel number in seconds (checked 2026-12-31).

Run:  python public_download.py [--out dist/public-download]
"""
import argparse
import json
import re
from pathlib import Path

import pandas as pd

import city_waits
import eda_outliers
import pipeline

ROOT = Path(__file__).parent
PORTAL = ROOT / "data" / "portal"
START = city_waits.START
FIRST_DATE, LAST_DATE = pd.Timestamp("2000-01-01"), pd.Timestamp("2026-12-31")   # ASSUMPTION: outside is a typo

WAIT_COLUMNS = ["city", "source", "wait", "housing_type", "records", "median_months", "middle_half_from",
                "middle_half_to", "same_day_records", "left_out_below_zero", "check_before_using", "covers"]
PORTAL_RECORD_COLUMNS = ["city", "record_group", "permit_type", "work_class", "status", "application_date",
                         "approval_date", "permit_date", "final_date", "days_application_to_approval",
                         "days_application_to_permit", "days_permit_to_final", "source"]
STATE_COLUMNS = {"JURIS_NAME": "city", "YEAR": "report_year", "UNIT_CAT": "housing_type", "TENURE": "tenure",
                 "ENT_APPROVE_DT1": "approval_date", "NO_ENTITLEMENTS": "units_approved",
                 "BP_ISSUE_DT1": "permit_date", "NO_BUILDING_PERMITS": "units_permitted",
                 "CO_ISSUE_DT1": "final_date", "NO_OTHER_FORMS_OF_READINESS": "units_finished"}
STATE_TYPES = {"ADU": "Backyard unit (ADU)", "SFD": "House", "SFA": "Attached house", "2 to 4": "2 to 4 units",
               "5+": "5 or more units", "MH": "Mobile home"}
WAITS = {"application": "application to approval", "issued": "application to permit", "finalized": "permit to final"}
COVERS_PORTAL = "Applied since 2023 (permit to final: permit issued since 2023). Homes still waiting are not counted."
COVERS_STATE = "Last step dated 2023 to 2025. One value per project. Homes still waiting are not counted."
CHECK = {  # cautions already on the map (docs/progress.md)
    "Aliso Viejo": "Very few records.",
    "Anaheim": "Application date known for 514 of 1,098 permits.",
    "Brea": "Permit dates come from the state report.",
    "Costa Mesa": "Clock starts at a linked application record; wait known for about half of issued permits.",
    "Garden Grove": "Many multi-family and SB 9 permits issue within 14 days of the start date; reason unknown.",
    "Huntington Beach": "Only permits that match the state report.",
    "Irvine": "Clock starts at plan check, not application; wait known for 331 of 2,428 issued permits.",
    "Newport Beach": "58 permits applied for and issued the same day, mostly unexplained.",
    "Orange": "Permit dates come from the state report; do not compare houses or split by type.",
    "Santa Ana": "Files stop at July 1, 2024 and hold only issued permits, so the wait reads short.",
}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.\w+")
PHONE = re.compile(r"(?<!\d)\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?!\d)")
STREET = re.compile(r"\b\d{2,6}\s+\w[\w ]*\b(?:st|street|ave|avenue|dr|drive|ln|lane|rd|road|blvd|way|ct|court|cir|pl|place)\b", re.I)
HASH = re.compile(r"\b(?:H[0-9A-F]{16}|[0-9a-f]{16}|\d{15,19})\b")


def check_clean(df: pd.DataFrame, where: str) -> pd.DataFrame:
    """Stop the build, without printing the value, if any text looks like a person, a place or a code."""
    for col in df.columns:
        for v in df[col].dropna().astype(str).unique():
            if any(p.search(v) for p in (EMAIL, PHONE, STREET, HASH)) or v[:1] in "=+@" and v:
                raise ValueError(f"{where}: column {col} holds a value that looks personal or unsafe")
    return df


def slug(name: str) -> str:
    return re.sub(r"[^a-z]+", "-", name.lower()).strip("-")


def wait_row(city, source, wait, housing, s, check, covers) -> dict:
    few = s["median"] is None
    return dict(zip(WAIT_COLUMNS, [city, source, wait, housing, s["n"], s["median"], s["q1"], s["q3"], s["same_day"],
                                   s["negative"], ("Fewer than 10 records, so no median. " if few else "") + check, covers]))


def portal_waits() -> list[dict]:
    rows = []
    def add(name, overall, by_type):
        for kind, block in [("All", overall), *by_type.items()]:
            if name == "Orange" and kind != "All":
                continue                                    # city files ADUs under houses (city_waits.py)
            for key, label in WAITS.items():
                if key in block and block[key]["n"]:
                    rows.append(wait_row(name, "City portal", label, kind, block[key], CHECK.get(name, ""), COVERS_PORTAL))
    for key, c in city_waits.eda_portals.load_cities().items():
        w = city_waits.city_waits(key)
        add(c["name"], w["overall"], w["by_type"])
    f = eda_outliers.load_permits()                         # the two cities with no master file
    for name in ("Huntington Beach", "Santa Ana"):
        p = f[f["city"] == name]
        def block(g):
            return {"issued": city_waits.summary(g.loc[g["start"] >= START, "wait"]),
                    "finalized": city_waits.summary(g.loc[g["issued"] >= START, "build"])}
        add(name, block(p), {"Backyard unit (ADU)": block(p[p["unit"] == "ADU"])})
    return rows


def state_waits() -> list[dict]:
    """One value per project, every tenure. Same rule as the map's state figures (style-guide/build/state_all.py)."""
    pipeline_rows, pipeline.ranked_rows = pipeline.ranked_rows, lambda df, inc=True: df
    try:
        proj = pipeline.build()["projects"]
    finally:
        pipeline.ranked_rows = pipeline_rows
    steps = [("application to approval", "app_date", "ent_date", "late_app", "late_ent"),
             ("application to permit", "app_date", "bp_date", "late_app", "late_bp"),
             ("permit to final", "bp_date", "co_date", "late_bp", "late_co")]
    rows = []
    for name, p in proj.groupby("city"):
        for label, a, b, la, lb in steps:
            q = p[p[a].notna() & p[b].notna() & p[b].dt.year.between(2023, 2025)]
            s, notes = city_waits.summary((q[b] - q[a]).dt.days), []
            if len(q) and (q[la].astype(bool) | q[lb].astype(bool)).mean() > .1:
                notes.append("Over 10% of dates fall after their report year.")
            if s["n"] and s["same_day"] / s["n"] > .25:
                notes.append("Over 25% of records show both steps on one day, which may be how the city reports.")
            rows.append(wait_row(city_name(name), "State report", label, "All", s, " ".join(notes), COVERS_STATE))
    return rows


def city_name(juris: str) -> str:
    return "Unincorporated county" if juris == "ORANGE COUNTY" else juris.title()


def portal_records(key: str) -> pd.DataFrame:
    """Housing permits and planning approvals, for a city whose publish_rows is exactly true."""
    c = json.loads((PORTAL / "cities.json").read_text(encoding="utf-8"))[key]
    if c.get("publish_rows") is not True:
        raise PermissionError(f"{key}: publish_rows is not true in cities.json")
    m = pd.read_csv(PORTAL / f"{key}_master.csv", dtype=str).fillna("")
    permit, plan = m["is_housing_permit"].eq("yes"), m["is_entitlement"].eq("yes")
    m = m[permit | plan].copy()
    d = {k: pd.to_datetime(m[k], errors="coerce") for k in ("applied", "completed", "issued", "finaled")}
    d = {k: v.where(v.between(FIRST_DATE, LAST_DATE)) for k, v in d.items()}
    d["completed"] = d["completed"].where(m["is_entitlement"].eq("yes"))     # means "approved" only for planning cases
    days = lambda a, b: (d[b] - d[a]).dt.days.astype("Int64")
    text = lambda k: d[k].dt.strftime("%Y-%m-%d").fillna("")
    out = pd.DataFrame({
        "city": c["name"], "record_group": m["is_entitlement"].eq("yes").map({True: "Planning approval", False: "Housing permit"}),
        "permit_type": m["case_type"].str.strip(), "work_class": m["work_class"].str.strip(), "status": m["status"].str.strip(),
        "application_date": text("applied"), "approval_date": text("completed"), "permit_date": text("issued"),
        "final_date": text("finaled"), "days_application_to_approval": days("applied", "completed"),
        "days_application_to_permit": days("applied", "issued"), "days_permit_to_final": days("issued", "finaled"),
        "source": c["attribution"]})[PORTAL_RECORD_COLUMNS]
    out = out.sort_values(["application_date", "permit_type", "status"]).reset_index(drop=True)   # not the file's own order
    return check_clean(out.astype(object).where(out.notna(), ""), key)


def state_records() -> pd.DataFrame:
    """Every Orange County row of APR Table A2 as the state publishes it, minus addresses and parcel codes."""
    a = pd.read_csv(ROOT / "data/sample/oc_tablea2.csv", dtype=str).fillna("")
    s = a[list(STATE_COLUMNS)].rename(columns=STATE_COLUMNS)
    late = pd.Series(False, index=s.index)
    for col in ("approval_date", "permit_date", "final_date"):
        late |= pd.to_numeric(s[col].str[:4], errors="coerce") > pd.to_numeric(s["report_year"], errors="coerce")
    s["date_after_report_year"] = late.map({True: "yes", False: ""})
    s["city"] = s["city"].map(city_name)
    s["housing_type"] = s["housing_type"].map(lambda v: STATE_TYPES.get(v, v))
    return check_clean(s.sort_values(list(s.columns)).reset_index(drop=True), "state report")


def split(df: pd.DataFrame, whole: Path | None, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    if whole:
        df.to_csv(whole, index=False, encoding="utf-8", lineterminator="\n")
    for name, g in df.groupby("city"):
        g.to_csv(folder / f"{slug(name)}.csv", index=False, encoding="utf-8", lineterminator="\n")


def build(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    waits = pd.DataFrame(portal_waits() + state_waits(), columns=WAIT_COLUMNS).sort_values(
        ["city", "source", "wait", "housing_type"])
    split(check_clean(waits, "waits"), out / "waits_all_cities.csv", out / "waits_by_city")
    state = state_records()
    split(state, out / "state_permit_records_all_cities.csv", out / "state_permit_records_by_city")
    cities = json.loads((PORTAL / "cities.json").read_text(encoding="utf-8"))
    cleared = [k for k, c in cities.items() if isinstance(c, dict) and c.get("publish_rows") is True]
    records = {k: portal_records(k) for k in cleared}
    for r in records.values():
        split(r, None, out / "permit_records_city_portals")
    (out / "README.md").write_text((ROOT / "data/public_download_README.md").read_text(encoding="utf-8"), encoding="utf-8")
    return {"waits": len(waits), "state": len(state), **{k: len(r) for k, r in records.items()}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=ROOT / "dist" / "public-download")
    print(build(ap.parse_args().out))
