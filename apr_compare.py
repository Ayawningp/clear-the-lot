"""Check a city's APR building permit dates against the same permits in its own portal.

Prototype. Reads the portal pull (data/portal/<city>_permits.csv) and the city's public APR
Table A2 rows with un-hashed parcel numbers (data/raw/<city>_tablea2.csv, an ignored folder).
The two are joined on one-way hashes, so nothing un-hashed is written out: on the street
address when `accela.py --addresses-from` searched that address (cache/<city>/address_hits.csv),
otherwise on the parcel hash both pipelines use. Address first, because new tract homes sit in
the APR under a parcel number from before the lots were split (plan step 10).

For each APR permit date it takes the portal permit at the same address or on the same parcel
with the nearest issue date. ASSUMPTION (team, 2026-11-15): nearest within MAX_GAP_DAYS is the same permit. A parcel
with several permits close together could pair the wrong two.

Run:
  python apr_compare.py --city yorba_linda --download     # fetch the APR rows, then compare
  python apr_compare.py --city yorba_linda                # compare only
Source: data.ca.gov APR Table A2, resource fe505d9b-8c36-42ba-ba30-08bc4f34e022 (the same
resource extract.py documents). Checked 2026-11-15.
"""
import argparse
import csv
import json
import urllib.parse
import urllib.request

import pandas as pd

from accela import addr_search_key
from clean import norm_apn
from energov import PORTAL, ROOT, load_city
from extract import _hash

RAW = ROOT / "data" / "raw"
A2_RESOURCE = "fe505d9b-8c36-42ba-ba30-08bc4f34e022"
API = "https://data.ca.gov/api/3/action/datastore_search?"
MAX_GAP_DAYS = 400
MIN_YEAR = 2023


def download(city_key: str, city: dict) -> None:
    """One city's rows through the documented data.ca.gov API: a few small requests."""
    rows, offset = [], 0
    while True:
        q = urllib.parse.urlencode({"resource_id": A2_RESOURCE, "limit": 1000, "offset": offset,
                                    "filters": json.dumps({"JURIS_NAME": city["name"].upper()})})
        req = urllib.request.Request(API + q, headers={"User-Agent": "research prototype"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            batch = json.load(resp)["result"]["records"]
        rows += batch
        offset += len(batch)
        if len(batch) < 1000:
            break
    if not rows:
        raise SystemExit(f"No APR rows for JURIS_NAME = {city['name'].upper()}.")
    RAW.mkdir(parents=True, exist_ok=True)
    with open(RAW / f"{city_key}_tablea2.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} APR Table A2 rows -> data/raw/{city_key}_tablea2.csv (not committed)")


def compare(city_key: str) -> pd.DataFrame:
    portal = pd.read_csv(PORTAL / f"{city_key}_permits.csv", dtype=str).fillna("")
    portal = portal[(portal.apn_key != "") | (portal.addr_key != "")]
    for col in ("applied", "issued"):
        portal[col] = pd.to_datetime(portal[col], errors="coerce")
    apr = pd.read_csv(RAW / f"{city_key}_tablea2.csv", dtype=str).fillna("")
    apr["apn_key"] = apr.APN.map(lambda a: _hash(norm_apn(a), digits_only=True))
    apr["addr_key"] = apr.STREET_ADDRESS.map(addr_search_key)
    hits_f = PORTAL / "cache" / city_key / "address_hits.csv"
    hits = (pd.read_csv(hits_f, dtype=str) if hits_f.exists()
            else pd.DataFrame(columns=["search_addr_key", "record_key"]))
    by_addr = hits.groupby("search_addr_key").record_key.apply(set).to_dict()
    apr = apr[(apr.apn_key != "") | (apr.addr_key != "")]
    for col in ("BP_ISSUE_DT1", "ENT_APPROVE_DT1"):
        apr[col] = pd.to_datetime(apr[col].str[:10], errors="coerce")
    permits = apr[apr.BP_ISSUE_DT1.notna() & (apr.YEAR.astype(int) >= MIN_YEAR)]
    # Tract homes share a parcel number and a permit date, so the address is part of the key.
    permits = permits.drop_duplicates(["apn_key", "addr_key", "BP_ISSUE_DT1"])
    out = []
    for _, r in permits.iterrows():
        best = None
        for joined, c in (("address", portal[portal.record_key.isin(by_addr.get(r.addr_key, set()))]),
                          ("parcel", portal[portal.apn_key == r.apn_key])):
            c = c[c.issued.notna()]
            if c.empty:
                continue
            c = c.assign(gap=(c.issued - r.BP_ISSUE_DT1).dt.days.abs()).sort_values("gap").iloc[0]
            if c.gap <= MAX_GAP_DAYS:
                best = c
                break
        if best is None:
            continue
        c = best
        # Last approval the APR lists on the parcel on or before its permit date.
        ent = apr[(apr.apn_key == r.apn_key) & (apr.ENT_APPROVE_DT1 <= r.BP_ISSUE_DT1)].ENT_APPROVE_DT1.max()
        out.append({"record_key": c.record_key, "joined_on": joined, "unit_cat": r.UNIT_CAT, "tenure": r.TENURE,
                    "apr_approved": ent, "apr_permit": r.BP_ISSUE_DT1,
                    "portal_applied": c.applied, "portal_issued": c.issued})
    m = pd.DataFrame(out).drop_duplicates("record_key")
    months = lambda days: round(days.median() / 30.44, 1)
    diff = (m.apr_permit - m.portal_issued).dt.days
    print(f"APR permit dates since {MIN_YEAR}: {len(permits)}; with a portal permit on the parcel: "
          f"{permits.apn_key.isin(portal.apn_key).sum()}; matched: {len(m)}")
    print(f"  by unit type: {m.unit_cat.value_counts().to_dict()}; "
          f"joined on: {m.joined_on.value_counts().to_dict()}")
    print(f"  APR permit date = portal issue date: {(diff == 0).sum()} of {len(m)} "
          f"(within 7 days: {(diff.abs() <= 7).sum()})")
    print(f"  APR permit date = portal applied date: {((m.apr_permit - m.portal_applied).dt.days == 0).sum()}")
    e = m[m.apr_approved.notna()]
    print(f"  with an APR approval date: {len(e)}")
    print(f"    approval -> permit, APR dates:        {months((e.apr_permit - e.apr_approved).dt.days)} months")
    print(f"    approval -> permit, portal issue:     {months((e.portal_issued - e.apr_approved).dt.days)} months")
    print(f"    approval -> building application:     {months((e.portal_applied - e.apr_approved).dt.days)} months")
    print(f"    building application -> issue:        {months((e.portal_issued - e.portal_applied).dt.days)} months")
    path = PORTAL / "cache" / city_key / "apr_compare.csv"
    m.to_csv(path, index=False)
    print(f"-> {path.relative_to(ROOT)} (not committed)")
    return m


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--city", required=True)
    p.add_argument("--download", action="store_true", help="fetch the city's APR rows first")
    a = p.parse_args()
    if a.download:
        download(a.city, load_city(a.city))
    compare(a.city)
