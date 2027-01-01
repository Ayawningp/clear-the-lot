"""Overall and per-housing-type portal waits for every city with a master file, for the map.

Prototype, not legal or financial advice. Local files only, no network. Writes city-level counts and
medians, never a record. A long wait does not prove the city caused it.

Three waits:
  application  planning application -> planning approval
  issued       permit application (or the city's own start record) -> permit issued
  finalized    permit issued -> final date in the portal

ASSUMPTIONS (the team's, not a city's):
  * One start date for every city: January 1, 2023, when most pulls start. Application and issued use
    applications from then on; finalized uses permits issued from then on. The permit dashboard uses
    older applications too for Anaheim, Newport Beach and Orange, so those three differ from it.
  * Homes still waiting or still being built are in no median, so recent years read faster than they are.
  * A group with fewer than MIN_N records keeps its count but gets no median.
  * Planning cases rarely name a housing type, so the planning wait is overall only.
  * Housing type comes from the words in the city's own permit type. A general type such as
    "Residential New Building" is reported as "Type not named", never guessed.
  * Waits below zero are dropped and counted in `negative`.

Run:  python city_waits.py [--out city_waits.json]
Needs data/portal/<city>_master.csv (portal_master.py). Huntington Beach and Santa Ana have none.
Garden Grove: multi-family and SB 9 start dates are when the record was created, not an application.
Orange: ADUs are mostly filed under house types, so do not use its split by type.
"""
import argparse
import json
import re
from pathlib import Path

import pandas as pd

import eda_portals

START = pd.Timestamp("2023-01-01")
MIN_N = 10
MULTI = re.compile(r"multi|apartment|condo|MFD|duplex|2-unit|mixed use|SFA|attached single", re.I)
HOUSE = re.compile(r"single|SFD|house", re.I)


def housing_type(text: str, adu: bool) -> str:
    if adu or "Second Residential Unit" in text or "2nd Unit" in text:
        return "Backyard unit (ADU)"
    multi, house = bool(MULTI.search(text)), bool(HOUSE.search(text))
    if multi and house and "attached single" not in text.lower():
        return "Type not named"                    # "Single Family/Duplex New" could be either
    return "Attached or multi-family" if multi else "House" if house else "Type not named"


def summary(days: pd.Series) -> dict:
    days = days.dropna()
    ok = days[days >= 0]
    q = (ok / eda_portals.DPM).quantile([.25, .5, .75]) if len(ok) >= MIN_N else [None] * 3
    q1, med, q3 = (None if v is None else round(float(v), 1) for v in q)
    return {"median": med, "q1": q1, "q3": q3, "n": len(ok),
            "same_day": int((ok == 0).sum()), "negative": int((days < 0).sum())}


def permit_waits(permits: pd.DataFrame) -> dict:
    new, issued = permits[permits["applied"] >= START], permits[permits["issued"] >= START]
    return {"permits_issued": len(issued),
            "issued": summary(pd.to_numeric(new["days_apply_to_issue"], errors="coerce")),
            "finalized": summary((issued["finaled"] - issued["issued"]).dt.days)}


def city_waits(key: str) -> dict:
    m = eda_portals.portal_frame(key)
    m["finaled"] = pd.to_datetime(m["finaled"], errors="coerce")
    start = m["permit_start_type"] if "permit_start_type" in m else pd.Series("", index=m.index)
    m["housing"] = [housing_type(f"{t} {w} {s}", a)
                    for t, w, s, a in zip(m["case_type"], m["work_class"], start, m["adu"])]
    permits, plans = m[m["hp"]], m[m["ent"] & (m["applied"] >= START)]
    planning = summary((plans["completed"] - plans["applied"]).dt.days)
    return {"overall": {**permit_waits(permits), "application": planning},
            "by_type": {t: permit_waits(g) for t, g in permits.groupby("housing")}}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=Path("city_waits.json"))
    args = ap.parse_args()
    out = {c["name"]: city_waits(k) for k, c in eda_portals.load_cities().items()}
    for name, w in out.items():
        print(name, {k: (v["median"], v["n"]) for k, v in w["overall"].items() if isinstance(v, dict)})
    args.out.write_text(json.dumps(out, indent=1, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main()
