"""Extract Orange County rows from the statewide APR downloads.

Replaces the spec's fetch.py: the team downloaded the full CSVs from data.ca.gov
once, so the app never calls the API (no scraping, no re-fetching).

Inputs (git-ignored, too big for GitHub):
  data/raw/tablea.csv   APR Table A,  resource c78b769d-cc02-4050-91ef-79ded665b5a8
  data/raw/tablea2.csv  APR Table A2, resource fe505d9b-8c36-42ba-ba30-08bc4f34e022
Outputs (committed, small):
  data/sample/oc_tablea.csv, data/sample/oc_tablea2.csv

Run:  python extract.py
      python extract.py --from-api   no full download needed: fetches only Orange County's rows
                                     and only the kept columns through the documented data.ca.gov
                                     API (about 3 requests for Table A and 11 for Table A2, 8 s
                                     apart) into data/raw/oc_*_api.csv, then extracts from those.
"""
import csv
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from clean import norm_address, norm_apn

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "sample"

# Columns we keep. Income-band columns are dropped to keep the committed files small.
# APN, PRIOR_APN and STREET_ADDRESS are replaced by codes (pseudonymize) so the
# public repo shows no addresses or parcel numbers; the codes can be reversed (see _hash); NOTES, PROJECT_NAME, STD_ADDRESS and
# JURS_TRACKING_ID (a city permit number that can be looked up to find the address) dropped.
KEEP_A = [
    "JURIS_NAME", "CNTY_NAME", "YEAR", "PRIOR_APN", "APN", "STREET_ADDRESS",
    "UNIT_CAT", "TENURE", "APP_SUBMIT_DT",
    "TOT_PROPOSED_UNITS", "TOT_APPROVED_UNITS", "TOT_DISAPPROVED_UNITS",
    "APP_SUBMITTED_SB35", "APPLICATION_STATUS",
    # Ministerial or discretionary (HCD APR Instructions 2026, Table A field 14; values seen in OC:
    # "Ministerial", "Discretionary", blank). Filled for every OC row in the 2023 to 2025 reports and
    # almost none before (checked 2026-12-08). Planner checklist rows 6, 11 and 14 need it.
    "PROJECT_TYPE",
]
KEEP_A2 = [
    "JURIS_NAME", "CNTY_NAME", "YEAR", "PRIOR_APN", "APN", "STREET_ADDRESS",
    "UNIT_CAT", "TENURE",
    "ENT_APPROVE_DT1", "NO_ENTITLEMENTS",
    "BP_ISSUE_DT1", "NO_BUILDING_PERMITS",
    "CO_ISSUE_DT1", "NO_OTHER_FORMS_OF_READINESS",
    "APPROVE_SB35",
]


def _hash(s: str, digits_only: bool) -> str:
    """Matching key, so the sample does not show addresses or parcel numbers. NOT anonymous: trying all
    8-digit parcel numbers reverses every key in seconds. Never publish it with city portal rows.
    Equal inputs give equal keys, which is all stitching needs."""
    if not s:
        return ""
    h = hashlib.sha256(s.encode("utf-8")).hexdigest()
    return str(int(h[:15], 16)) if digits_only else "H" + h[:16].upper()


def pseudonymize(row: dict) -> dict:
    row["APN"] = _hash(norm_apn(row["APN"]), digits_only=True)
    row["PRIOR_APN"] = _hash(norm_apn(row["PRIOR_APN"]), digits_only=True)
    row["STREET_ADDRESS"] = _hash(norm_address(row["STREET_ADDRESS"]), digits_only=False)
    return row


def extract(src: Path, dst: Path, keep: list[str], county: str = "Orange") -> int:
    csv.field_size_limit(10**9)
    n = 0
    with open(src, newline="", encoding="utf-8", errors="replace") as f_in, \
         open(dst, "w", newline="", encoding="utf-8") as f_out:
        reader = csv.DictReader(f_in)
        missing = [c for c in keep if c not in reader.fieldnames]
        if missing:
            sys.exit(f"{src.name}: missing expected columns {missing}. Re-check docs/fields.md.")
        writer = csv.DictWriter(f_out, fieldnames=keep)
        writer.writeheader()
        for row in reader:
            if row["CNTY_NAME"].strip().lower() == county.lower():
                # collapse embedded newlines, then drop identifying values
                writer.writerow(pseudonymize({k: " ".join(row[k].split()) for k in keep}))
                n += 1
    return n


API = "https://data.ca.gov/api/3/action/datastore_search?"
RESOURCE = {"A": "c78b769d-cc02-4050-91ef-79ded665b5a8", "A2": "fe505d9b-8c36-42ba-ba30-08bc4f34e022"}
PAGE = 5000
DELAY_SECONDS = 8


def fetch_county(resource: str, dst: Path, keep: list[str], county: str = "Orange") -> int:
    """One county's rows, kept columns only, through the documented data.ca.gov datastore API.
    Paged, one request every DELAY_SECONDS. Writes a CSV extract() can read (git-ignored)."""
    fields = list(dict.fromkeys(keep + ["CNTY_NAME"]))
    rows, offset = [], 0
    while True:
        # Sorted by record id: offset paging with no sort can repeat or skip rows between pages.
        q = urllib.parse.urlencode({"resource_id": resource, "limit": PAGE, "offset": offset, "sort": "_id asc",
                                    "fields": ",".join(fields), "filters": json.dumps({"CNTY_NAME": county})})
        req = urllib.request.Request(API + q, headers={"User-Agent": "research prototype"})
        with urllib.request.urlopen(req, timeout=180) as resp:
            batch = json.load(resp)["result"]["records"]
        rows += batch
        offset += len(batch)
        if len(batch) < PAGE:
            break
        time.sleep(DELAY_SECONDS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows({k: "" if r.get(k) is None else str(r[k]) for k in fields} for r in rows)
    return len(rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    src_a, src_a2 = RAW / "tablea.csv", RAW / "tablea2.csv"
    if "--from-api" in sys.argv:
        src_a, src_a2 = RAW / "oc_tablea_api.csv", RAW / "oc_tablea2_api.csv"
        print(f"Table A:  {fetch_county(RESOURCE['A'], src_a, KEEP_A)} rows fetched -> {src_a.name}")
        print(f"Table A2: {fetch_county(RESOURCE['A2'], src_a2, KEEP_A2)} rows fetched -> {src_a2.name}")
    na = extract(src_a, OUT / "oc_tablea.csv", KEEP_A)
    na2 = extract(src_a2, OUT / "oc_tablea2.csv", KEEP_A2)
    print(f"Table A:  {na} Orange County rows -> data/sample/oc_tablea.csv")
    print(f"Table A2: {na2} Orange County rows -> data/sample/oc_tablea2.csv")
