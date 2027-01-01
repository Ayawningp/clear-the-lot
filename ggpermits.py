"""Look up Garden Grove's building permits by the street addresses in the state's APR rows.

Prototype. Read-only: it runs the same public search a visitor would on the city's permit
search (https://ggcity.org/buildingpermit/permits/search), without logging in. It files
nothing and contacts no one.

What the search offers, seen on 2026-12-14 (7 requests, by hand, before this was written):
  * one box, "Address or Permit#", sent as a GET (?search=...). No date, type or parcel search,
    and a permit number must be whole ("2025" found permit 2025 from 1990, not 2025's permits).
  * an address search lists two tables: "New system results" (permit number like 2024-01371, a
    date, status, work type such as "ADU: New Detached", description) and "Search results" (the
    city's older records: number, issued, status, description, fees). The listed date is not
    the issue date (2024-11-21 listed for a permit issued 03/25/2024), so each wanted permit is
    opened by searching its number: one more request.
  * a permit's view gives "created on" (kept as `applied`), "issued on", "expiration", status
    and work type. For permit 2024-01371 "issued on" was 03/25/2024, the same day as the APR's
    building permit date for that address.
  * there are no planning cases in this system, so Garden Grove gives a permit wait (applied to
    issued) and an APR permit check, not an approval wait.
  * the search is a whole-city list only by permit number, one number a request (about 5,000
    new-system numbers a year: "2024-04920" seen), so this looks up APR addresses instead,
    like accela.py --addresses-from.

Polite by design (ground rules: no scraping at volume):
  * robots.txt is read first and obeyed (ggcity.org's, read 2026-12-14, names no Claude group
    and disallows nothing under /buildingpermit/); a 403 on it stops the run
  * one request every `delay_seconds` from cities.json (10)
  * every opened permit and every address looked up is cached at once, so a re-run sends
    nothing for them; --max-records caps the permits opened in a run
  * stops on HTTP 403/429 and on a CAPTCHA or block-like page; backs off on a dropped connection

Privacy: the permit view shows the contractor, the work description and an inspections table
with inspectors' names and phone numbers; the list shows descriptions. None is read: only the
labels "Permit#", "status:", "created on:", "issued on:", "expiration:" and "work type:" are,
plus "address:", read only to hash it with extract._hash. Permit numbers are hashed
(record_key). The cache and the output hold the columns of FIELDS (energov.py) and hashes only.
The APR addresses searched are public (data.ca.gov) and are never written here: the done list
and the hit list hold reversible codes (accela.addr_search_key).

Run:
  python ggpermits.py --city garden_grove --min-year 2023 --max-addresses 20 --list-types
  python ggpermits.py --city garden_grove --min-year 2023
"""

import argparse
import csv
import datetime as dt
import hashlib
import html
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

from accela import addr_search_key, write_csv
from clean import norm_address
from energov import FIELDS, read_csv
from extract import _hash

ROOT = Path(__file__).resolve().parent
PORTAL = ROOT / "data" / "portal"
RAW = ROOT / "data" / "raw"
UA = "Mozilla/5.0 (research prototype; low-rate)"  # the same as energov.py and etrakit.py
HIT_FIELDS = ["search_addr_key", "record_key"]
LISTED_FIELDS = ["record_key", "work_type", "status"]  # every listed new-system row: no dates


# ---------------------------------------------------------------- parsing

def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def _table(page: str, caption: str) -> str:
    m = re.search(r"<caption>\s*" + re.escape(caption) + r"\s*</caption>(.*?)</table>", page, re.S | re.I)
    return m.group(1) if m else ""


def parse_results(page: str) -> tuple[list[dict], int]:
    """The "New system results" rows as {number, status, type}, and how many rows the older
    "Search results" table lists. Columns, in order: permit number (a th), date, status, work
    type, work description. The description and the date are not read."""
    rows = []
    body = _table(page, "New system results")
    for tr in re.findall(r"<tr>(.*?)</tr>", body.split("</thead>")[-1], re.S):
        num = re.search(r"<th[^>]*>(.*?)</th>", tr, re.S)
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if num and len(tds) >= 3:
            rows.append({"number": _text(num.group(1)), "status": _text(tds[1]), "type": _text(tds[2])})
    legacy = _table(page, "Search results").split("</thead>")[-1].count("<tr")
    return rows, legacy


def _label(page: str, label: str) -> str:
    m = re.search(r"<label>\s*" + re.escape(label) + r"\s*</label>(.*?)(?:<br\s*/?>|</p>)", page, re.S | re.I)
    return _text(m.group(1)) if m else ""


def is_view(page: str) -> bool:
    return bool(re.search(r"<label>\s*created on:\s*</label>", page, re.I))


def _iso(s: str) -> str:
    """'03/25/2024' or '2023-11-12 03:37:53 -0800' -> '2024-03-25' / '2023-11-12'; '' if neither."""
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", s or "")
    if m:
        return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    m = re.match(r"(\d{4}-\d{2}-\d{2})", s or "")
    return m.group(1) if m else ""


def parse_view(page: str) -> dict:
    """A permit's view, by its labels only (see the module's privacy note)."""
    m = re.search(r"Permit#\s*([0-9A-Za-z][^<\s]*)", page)  # not the search box placeholder
    pm = re.search(r"<label>\s*Project\s*</label>\s*([^<\s]+)", page)
    return {"number": m.group(1).strip() if m else "",
            "project": pm.group(1).strip() if pm else "",
            "status": _label(page, "status:"),
            "applied": _iso(_label(page, "created on:")),
            "issued": _iso(_label(page, "issued on:")),
            "expires": _iso(_label(page, "expiration:")),
            "type": _label(page, "work type:"),
            "address": _label(page, "address:")}


def blocked(page: str) -> str:
    low = page.lower()
    for sign in ("captcha", "access denied", "request blocked", "too many requests"):
        if sign in low:
            return sign
    return ""


def record_key(number: str) -> str:
    return hashlib.sha256(number.encode()).hexdigest()[:16]


def split_type(work_type: str) -> tuple[str, str]:
    """'ADU: New Detached' -> ('ADU', 'New Detached'); a type with no colon is all case_type."""
    head, sep, tail = work_type.partition(":")
    return (head.strip(), tail.strip()) if sep else (work_type.strip(), "")


def to_row(d: dict) -> dict:
    case_type, work_class = split_type(d["type"])
    return {"record_key": record_key(d["number"]), "module": "permits",
            "apply_month": d["applied"][:7], "case_type": case_type, "work_class": work_class,
            "status": d["status"], "applied": d["applied"], "issued": d["issued"], "finaled": "",
            "completed": "", "expires": d["expires"], "apn_key": "",
            "addr_key": _hash(norm_address(d["address"]), digits_only=False)}


def wanted(work_type: str, open_types: list[str] | None) -> bool:
    """None opens nothing (list-types runs); otherwise the case type must be in the list."""
    return open_types is not None and split_type(work_type)[0] in open_types


# ---------------------------------------------------------------- the client

class GGPermits:
    def __init__(self, city: dict):
        self.base = city["base_url"].rstrip("/")  # https://ggcity.org/buildingpermit
        self.search_url = self.base + "/permits/search"
        self.delay = city.get("delay_seconds", 10)
        self.requests = 0
        self.check_robots()

    def check_robots(self) -> None:
        origin = "/".join(self.base.split("/")[:3])
        try:
            with urllib.request.urlopen(urllib.request.Request(origin + "/robots.txt",
                                        headers={"User-Agent": UA}), timeout=60) as r:
                rules = r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429):
                sys.exit(f"robots.txt answered HTTP {e.code}: treated as a block. Stopping.")
            rules = ""
        except OSError as e:
            sys.exit(f"Cannot reach {origin} ({e}). Stopping.")
        self.requests += 1
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(rules.splitlines())
        if not rp.can_fetch(UA, self.search_url):
            sys.exit(f"robots.txt disallows {self.search_url}. Stopping.")
        self.delay = max(self.delay, rp.crawl_delay(UA) or 0)
        time.sleep(self.delay)

    def search(self, term: str) -> str:
        url = self.search_url + "?" + urllib.parse.urlencode({"utf8": "✓", "search": term})
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        for attempt in (1, 2, 3):
            try:
                with urllib.request.urlopen(req, timeout=90) as resp:
                    out = resp.read().decode("utf-8", "replace")
                break
            except urllib.error.HTTPError as e:
                if e.code in (403, 429):
                    sys.exit(f"HTTP {e.code}: the portal may be blocking us. Stopping; do not retry soon.")
                if attempt == 3:
                    sys.exit(f"HTTP {e.code} three times. Stopping.")
                time.sleep(30)
            except OSError as e:
                if attempt == 3:
                    sys.exit(f"Network error three times: {e}. Stopping.")
                print(f"  connection problem ({e}); waiting {90 * attempt}s", flush=True)
                time.sleep(90 * attempt)
        self.requests += 1
        time.sleep(self.delay)
        why = blocked(out)
        if why:
            sys.exit(f"Stopping: the page says '{why}'. We do not get around CAPTCHAs or blocks.")
        return out

    def open_permit(self, number: str) -> dict | None:
        """The permit's view, or None when there is no permit to read: a plan-check record listed at
        an address ('PC' + year + number, seen 2026-12-14 on an Approved ADU) is not found by the
        permit search, and a project record ('A-' + digits, seen on a Denied ADU) opens a project
        page with no permit number. A view of another permit or project stops the run."""
        page = self.search(number)
        if not is_view(page):
            rows, legacy = parse_results(page)
            if not rows and not legacy:
                return None
            sys.exit("The permit search listed records instead of opening the permit searched. Stopping.")
        d = parse_view(page)
        if not d["number"] and d["project"] == number:
            return None  # a project record ('A-' + digits) with no permit number: no permit issued
        if d["number"] != number:
            sys.exit("The permit view that opened is not the permit searched. Stopping.")
        return d


# ---------------------------------------------------------------- runs

def load_city(key: str) -> dict:
    import json
    cities = json.loads((PORTAL / "cities.json").read_text(encoding="utf-8"))
    if key not in cities or key.startswith("_"):
        sys.exit(f"Unknown city '{key}'.")
    city = cities[key]
    if city.get("platform") != "ggcity":
        sys.exit(f"{city['name']} is not on the Garden Grove permit search (platform ggcity).")
    if city.get("inventory_only"):
        sys.exit(f"{city['name']} is inventory only in cities.json; not pulled.")
    return city


def apr_addresses(city_key: str, min_year: int, unit_cats: set[str] | None) -> dict:
    """search key -> the APR street address, for rows with a building permit date in or after
    min_year. Addresses stay in memory; only their keys are written."""
    todo = {}
    with open(RAW / f"{city_key}_tablea2.csv", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            bp, addr = (r.get("BP_ISSUE_DT1") or "").strip(), (r.get("STREET_ADDRESS") or "").strip()
            if not bp or bp[:4] < str(min_year) or not re.match(r"\d", addr):
                continue
            if unit_cats and r.get("UNIT_CAT") not in unit_cats:
                continue
            todo.setdefault(addr_search_key(addr), addr)
    return todo


def run(city_key: str, min_year: int, max_addresses: int, max_records: int,
        list_types: bool = False, unit_cats: set[str] | None = None) -> None:
    city = load_city(city_key)
    open_types = None if list_types else city.get("housing_permit_types", [])
    if not list_types and not open_types:
        sys.exit("No housing_permit_types for this city yet: run with --list-types first.")
    cache = PORTAL / "cache" / city_key
    cache.mkdir(parents=True, exist_ok=True)
    rec_f, hits_f, listed_f = cache / "records.csv", cache / "address_hits.csv", cache / "listed.csv"
    done_f = cache / ("addresses_listed.txt" if list_types else "addresses_done.txt")
    records = {r["record_key"]: r for r in read_csv(rec_f)} if rec_f.exists() else {}
    hits = read_csv(hits_f) if hits_f.exists() else []
    hit_set = {(h["search_addr_key"], h["record_key"]) for h in hits}
    listed = {r["record_key"]: r for r in read_csv(listed_f)} if listed_f.exists() else {}
    done = set(done_f.read_text().split()) if done_f.exists() else set()
    todo = apr_addresses(city_key, min_year, unit_cats)
    total = len(todo)
    todo = [(k, a) for k, a in sorted(todo.items()) if k not in done][:max_addresses]
    print(f"{total} APR addresses with a building permit since {min_year}; {len(todo)} to look up now.")
    client, opened, misses, legacy_only, other_addr, not_found = GGPermits(city), 0, 0, 0, 0, 0
    nf_f = cache / "not_found.txt"  # record keys whose number the permit search does not find
    nf = set(nf_f.read_text().split()) if nf_f.exists() else set()
    try:
        for n, (k, addr) in enumerate(todo, 1):
            page = client.search(addr)
            if is_view(page):  # one match: the portal shows the permit itself
                d = parse_view(page)
                rows, legacy = [{"number": d["number"], "status": d["status"], "type": d["type"]}], 0
                views = {d["number"]: d}
            else:
                (rows, legacy), views = parse_results(page), {}
            for r in rows:
                listed[record_key(r["number"])] = {"record_key": record_key(r["number"]),
                                                   "work_type": r["type"], "status": r["status"]}
            keep = [r for r in rows if wanted(r["type"], open_types)]
            for r in keep:
                key = record_key(r["number"])
                if key in nf:
                    not_found += 1
                    continue
                if key not in records:
                    if opened >= max_records:
                        raise _Cap()
                    d = views.get(r["number"]) or client.open_permit(r["number"])
                    if d is None:
                        nf.add(key)
                        nf_f.write_text("\n".join(sorted(nf)))
                        not_found += 1
                        continue
                    records[key] = to_row(d)
                    opened += 1
                    write_csv(rec_f, list(records.values()), FIELDS)
                if records[key]["addr_key"] != addr_search_key(addr):
                    other_addr += 1
                if (k, key) not in hit_set:
                    hit_set.add((k, key))
                    hits.append({"search_addr_key": k, "record_key": key})
            misses += not keep
            legacy_only += (not rows) and legacy > 0
            done.add(k)
            write_csv(hits_f, hits, HIT_FIELDS)
            write_csv(listed_f, list(listed.values()), LISTED_FIELDS)
            done_f.write_text("\n".join(sorted(done)))
            print(f"  address {n}/{len(todo)}: {len(rows)} new-system permits listed, "
                  f"{len(keep)} wanted; {legacy} older records", flush=True)
    except _Cap:
        print(f"  --max-records {max_records} reached; run again to go on.")
    if list_types:
        from collections import Counter
        print("\nwork type (permits listed, all addresses looked up so far)")
        for t, c in Counter(r["work_type"] for r in listed.values()).most_common():
            print(f"  {c:5d}  {t or '(blank)'}")
    else:
        build(city_key)
    print(f"{client.requests} requests sent to {city['name']}'s permit search; {opened} permits opened; "
          f"{misses} of {len(todo)} addresses had no wanted permit ({legacy_only} only older "
          f"records); {other_addr} wanted permits show a different address than the one searched; "
          f"{not_found} wanted records with no permit to open (plan-check or project records).")


class _Cap(Exception):
    pass


SAMPLE_FIELDS = ["record_key", "view_type", "status", "applied", "issued", "on_apr_date", "same_address"]


def blank_sample(city_key: str, n_addresses: int, min_year: int, max_records: int = 60) -> None:
    """Do blank-type permits hide housing? Search again n APR addresses that matched no wanted
    permit (no row in address_hits.csv), open only their blank-type permits, and record the type
    the permit page shows and whether its issue date equals an APR permit date for that address.
    Writes cache/<city>/blank_sample.csv; the housing records are not touched."""
    city = load_city(city_key)
    cache = PORTAL / "cache" / city_key
    hit_keys = {h["search_addr_key"] for h in read_csv(cache / "address_hits.csv")}
    apr_dates: dict[str, set] = {}
    with open(RAW / f"{city_key}_tablea2.csv", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            bp, addr = (r.get("BP_ISSUE_DT1") or "").strip(), (r.get("STREET_ADDRESS") or "").strip()
            if bp and bp[:4] >= str(min_year) and re.match(r"\d", addr):
                apr_dates.setdefault(addr_search_key(addr), set()).add(bp[:10])
    todo = apr_addresses(city_key, min_year, None)
    todo = [(k, a) for k, a in sorted(todo.items()) if k not in hit_keys][:n_addresses]
    out_f = cache / "blank_sample.csv"
    rows_out = {r["record_key"]: r for r in read_csv(out_f)} if out_f.exists() else {}
    client, opened, blanks = GGPermits(city), 0, 0
    print(f"{len(todo)} unmatched APR addresses to search; blank-type permits opened, at most {max_records}.")
    for n, (k, addr) in enumerate(todo, 1):
        page = client.search(addr)
        if is_view(page):
            d = parse_view(page)
            rows, views = [{"number": d["number"], "status": d["status"], "type": d["type"]}], {d["number"]: d}
        else:
            rows, views = parse_results(page)[0], {}
        blank = [r for r in rows if not r["type"].strip()]
        blanks += len(blank)
        for r in blank:
            key = record_key(r["number"])
            if key in rows_out:
                continue
            if opened >= max_records:
                break
            d = views.get(r["number"]) or client.open_permit(r["number"])
            if d is None:
                continue
            opened += 1
            rows_out[key] = {"record_key": key, "view_type": d["type"], "status": d["status"],
                             "applied": d["applied"], "issued": d["issued"],
                             "on_apr_date": "yes" if d["issued"] in apr_dates.get(k, set()) else "no",
                             "same_address": "yes" if addr_search_key(d["address"]) == k else "no"}
            write_csv(out_f, list(rows_out.values()), SAMPLE_FIELDS)
        print(f"  address {n}/{len(todo)}: {len(rows)} listed, {len(blank)} blank-type", flush=True)
    from collections import Counter
    vals = list(rows_out.values())
    print(f"\n{client.requests} requests; {blanks} blank-type permits listed, {len(vals)} opened in all.")
    print(f"issued on an APR permit date for the address: {sum(v['on_apr_date'] == 'yes' for v in vals)}")
    print("type shown on the permit page:")
    for t, c in Counter(v["view_type"] or "(blank)" for v in vals).most_common():
        print(f"  {c:4d}  {t}")


UNTYPED_CASE = "Untyped"   # case_type given to an untyped permit counted by the owner's rule


def untyped_pull(city_key: str, min_year: int, max_records: int = 3000) -> None:
    """The owner's rule (December 15, 2026): an untyped permit (no work type on the list or on its
    page) counts as housing when it was issued on the APR's permit date for the address it was
    found at; its unit type comes from the APR row. Searches every APR address that matched no
    wanted permit, opens only its untyped permits, and keeps:
      cache/<city>/untyped_opened.csv   every untyped permit opened, and whether it is on the APR date
      cache/<city>/untyped_records.csv  the ones the rule counts (FIELDS; case_type "Untyped",
                                         work_class = the APR unit type)
      data/portal/<city>_permits_untyped.csv  built from the latter
    Kept apart from records.csv: they are matched to the APR by date, so they cannot also check
    the APR's dates. Resumable: addresses done are in untyped_done.txt."""
    city = load_city(city_key)
    cache = PORTAL / "cache" / city_key
    hit_keys = {h["search_addr_key"] for h in read_csv(cache / "address_hits.csv")}
    apr: dict[str, dict] = {}   # search key -> {permit date: unit type}
    with open(RAW / f"{city_key}_tablea2.csv", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            bp, addr = (r.get("BP_ISSUE_DT1") or "").strip(), (r.get("STREET_ADDRESS") or "").strip()
            if bp and bp[:4] >= str(min_year) and re.match(r"\d", addr):
                apr.setdefault(addr_search_key(addr), {}).setdefault(bp[:10], r.get("UNIT_CAT") or "")
    done_f, opened_f, rec_f = cache / "untyped_done.txt", cache / "untyped_opened.csv", cache / "untyped_records.csv"
    done = set(done_f.read_text().split()) if done_f.exists() else set()
    opened = {r["record_key"]: r for r in read_csv(opened_f)} if opened_f.exists() else {}
    records = {r["record_key"]: r for r in read_csv(rec_f)} if rec_f.exists() else {}
    todo = apr_addresses(city_key, min_year, None)
    todo = [(k, a) for k, a in sorted(todo.items()) if k not in hit_keys and k not in done]
    print(f"{len(todo)} unmatched APR addresses to search; untyped permits opened, at most {max_records}.")
    client, n_open, listed_blank, skipped = GGPermits(city), 0, 0, 0
    try:
        for n, (k, addr) in enumerate(todo, 1):
            page = client.search(addr)
            if is_view(page):
                d = parse_view(page)
                rows, views = [{"number": d["number"], "status": d["status"], "type": d["type"]}], {d["number"]: d}
            else:
                rows, views = parse_results(page)[0], {}
            blank = [r for r in rows if not r["type"].strip()]
            listed_blank += len(blank)
            for r in blank:
                key = record_key(r["number"])
                if key in opened:
                    continue
                if n_open >= max_records:
                    raise _Cap()
                d = views.get(r["number"]) or client.open_permit(r["number"])
                if d is None:   # a plan-check or project record: nothing to open
                    skipped += 1
                    continue
                n_open += 1
                on_date = d["issued"] in apr.get(k, {})
                opened[key] = {"record_key": key, "view_type": d["type"], "status": d["status"],
                               "applied": d["applied"], "issued": d["issued"],
                               "on_apr_date": "yes" if on_date else "no",
                               "same_address": "yes" if addr_search_key(d["address"]) == k else "no"}
                if on_date and not d["type"].strip():
                    row = to_row(d)
                    row["case_type"], row["work_class"] = UNTYPED_CASE, apr[k][d["issued"]]
                    records[key] = row
                    write_csv(rec_f, list(records.values()), FIELDS)
                write_csv(opened_f, list(opened.values()), SAMPLE_FIELDS)
            done.add(k)
            done_f.write_text("\n".join(sorted(done)))
            print(f"  address {n}/{len(todo)}: {len(rows)} listed, {len(blank)} untyped", flush=True)
    except _Cap:
        print(f"  --max-records {max_records} reached; run again to go on.")
    rows = sorted(records.values(), key=lambda r: (r["applied"], r["record_key"]))
    write_csv(PORTAL / f"{city_key}_permits_untyped.csv", rows, FIELDS)
    vals = list(opened.values())
    print(f"\n{client.requests} requests; {listed_blank} untyped permits listed, {n_open} opened this run, "
          f"{skipped} plan-check or project records skipped.")
    print(f"in all: {len(vals)} opened, {sum(v['on_apr_date'] == 'yes' for v in vals)} on the APR date; "
          f"{len(rows)} counted -> data/portal/{city_key}_permits_untyped.csv")


def build(city_key: str) -> None:
    f = PORTAL / "cache" / city_key / "records.csv"
    rows = sorted(read_csv(f) if f.exists() else [], key=lambda r: (r["applied"], r["record_key"]))
    write_csv(PORTAL / f"{city_key}_permits.csv", rows, FIELDS)
    write_csv(PORTAL / f"{city_key}_plans.csv", [], FIELDS)  # no planning cases in this system
    print(f"permits: {len(rows)} rows -> data/portal/{city_key}_permits.csv")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--city", required=True)
    ap.add_argument("--min-year", type=int, default=2023)
    ap.add_argument("--max-addresses", type=int, default=100000)
    ap.add_argument("--max-records", type=int, default=5000)
    ap.add_argument("--list-types", action="store_true",
                    help="list the work types at the addresses; open nothing")
    ap.add_argument("--unit-cats", default="", help="only APR rows of these UNIT_CAT values, e.g. SFD,5+")
    ap.add_argument("--blank-sample", type=int, default=0, metavar="N",
                    help="search N unmatched APR addresses again and open only blank-type permits")
    ap.add_argument("--untyped", action="store_true",
                    help="open the untyped permits at unmatched APR addresses (the owner's rule, 2026-12-15)")
    a = ap.parse_args()
    if a.untyped:
        return untyped_pull(a.city, a.min_year, a.max_records)
    if a.blank_sample:
        return blank_sample(a.city, a.blank_sample, a.min_year)
    cats = {c.strip() for c in a.unit_cats.split(",") if c.strip()} or None
    run(a.city, a.min_year, a.max_addresses, a.max_records, a.list_types, cats)


if __name__ == "__main__":
    main()
