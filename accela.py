"""Pull permit and planning records from a city's public Accela Citizen Access portal.

Prototype. Read-only: it runs the same public search and opens the same public record pages a
visitor would, without logging in. It files nothing and contacts no one.

How an Accela portal differs from Tyler EnerGov (energov.py):
  * the search results list has ONE date per record (the date the record was opened)
  * every other date lives in the record's "Processing Status" history, so each record costs
    two more requests (the record page, then its history)
  * a city can switch the date filter off per tab; then coverage of a date range is NOT
    guaranteed, because the list's order is unknown (see the note in run())

Polite by design (ground rules: no scraping at volume):
  * one request every `delay_seconds` (default 8), only the record types listed in cities.json
  * every finished record is cached, so a re-run never re-requests it (use --refresh to force)
  * --max-records caps a run; stops on the first block-like response (403/429)

Privacy: the portal shows owner names, staff names and free-text comments. None is read into a
row. We keep type, status, dates and the history's step and result names only. Addresses and
parcel numbers are replaced by the same reversible codes extract.py uses. Record numbers and
project names (which can be a person's surname) are never written to disk.

Add a city in data/portal/cities.json with "platform": "accela". Run:
  python accela.py --city yorba_linda --start 2023-01 --end 2026-10
  python accela.py --city yorba_linda --start 2023-01 --end 2026-10 --list-types   # cache only, no requests
  python accela.py --city yorba_linda --start 2023-01 --end 2026-10 --parcels-from data/raw/yorba_linda_tablea2.csv
  python accela.py --city yorba_linda --start 2023-01 --end 2026-10 --addresses-from data/raw/yorba_linda_tablea2.csv
"""
import argparse
import calendar
import csv
import datetime as dt
import hashlib
import html
import http.cookiejar
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from clean import norm_address, norm_apn
from energov import FIELDS, apr_parcels, load_city, read_csv
from extract import _hash

ROOT = Path(__file__).parent
PORTAL = ROOT / "data" / "portal"
UA = "Mozilla/5.0 (research prototype; low-rate)"
FORM = "ctl00$PlaceHolderMain$generalSearchForm$"
STEP_FIELDS = ["record_key", "seq", "step", "result", "date"]
HIT_FIELDS = ["search_addr_key", "record_key"]
# Street-type words the APR writes out and the portal keeps in a separate drop-down. We search
# on the name without them, so "1 Example Road" and "1 Example Rd" find the same street.
STREET_TYPES = {"ST", "STREET", "AVE", "AVENUE", "BLVD", "BOULEVARD", "DR", "DRIVE", "RD", "ROAD",
                "LN", "LANE", "CT", "COURT", "PL", "PLACE", "CIR", "CIRCLE", "PKWY", "PARKWAY",
                "TER", "TERRACE", "WY", "WAY", "HWY", "HIGHWAY", "PLZ", "PLAZA", "CV", "COVE"}
DIRECTIONS = {"N": "N", "S": "S", "E": "E", "W": "W", "NE": "NE", "NW": "NW", "SE": "SE",
              "SW": "SW", "NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W"}
ROW = re.compile(r'<tr[^>]*class="ACA_TabRow_(?:Odd|Even)[^"]*"[^>]*>(.*?)</tr>', re.S)


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def _iso(mdy: str) -> str:
    try:
        return dt.datetime.strptime(mdy.strip(), "%m/%d/%Y").date().isoformat()
    except ValueError:
        return ""


def split_address(addr: str) -> tuple[str, str, str]:
    """An APR street address as the portal's search fields: (house number, direction, street
    name without its type word). ("", "", "") when it is not "number + street"."""
    words = re.sub(r"[.,#]", " ", str(addr or "").upper()).split()
    if len(words) < 2 or not words[0].isdigit():
        return "", "", ""
    num, rest, direction = words[0], words[1:], ""
    if len(rest) > 1 and rest[0] in DIRECTIONS:
        direction, rest = DIRECTIONS[rest[0]], rest[1:]
    if len(rest) > 1 and rest[-1] in STREET_TYPES:
        rest = rest[:-1]
    return num, direction, " ".join(rest)


def form_fields(page: str) -> dict:
    """Every field a browser would post back from an ASP.NET page (hidden state included)."""
    out = {}
    for tag in re.findall(r"<input[^>]*>", page):
        name = re.search(r'name="([^"]*)"', tag)
        kind = re.search(r'type="([^"]*)"', tag)
        kind = kind.group(1) if kind else "text"
        if not name or kind in ("submit", "button", "image"):
            continue
        if kind in ("checkbox", "radio") and "checked" not in tag:
            continue
        value = re.search(r'value="([^"]*)"', tag)
        out[html.unescape(name.group(1))] = html.unescape(value.group(1)) if value else ""
    for name, body in re.findall(r'<select[^>]*name="([^"]*)"[^>]*>(.*?)</select>', page, re.S):
        sel = re.search(r'<option[^>]*selected[^>]*value="([^"]*)"', body)
        out[html.unescape(name)] = html.unescape(sel.group(1)) if sel else ""
    return out


def parse_list(page: str) -> list[dict]:
    """Rows of a search results page. `detail` is used for the next request and never saved."""
    rows = []
    for tr in ROW.findall(page):
        def span(suffix):
            m = re.search(r'id="[^"]*_%s"[^>]*>(.*?)</span>' % suffix, tr, re.S)
            return _text(m.group(1)) if m else ""
        link = re.search(r'href="([^"]*CapDetail\.aspx[^"]*)"', tr)
        rec = re.search(r'ID="RecordId" value="([^"]*)"', tr)
        if not link or not rec:
            continue  # a record with no public detail page: nothing to date it with
        rows.append({"id": rec.group(1), "detail": html.unescape(link.group(1)),
                     "opened": _iso(span("lblUpdatedTime")), "type": span("lblType"),
                     "status": span("lblStatus"), "address": span("lblAddress")})
    return rows


# A step heading is its own table cell; each entry under it reads "Marked as <result> on <date>".
STEP_OR_ENTRY = re.compile(
    r"<td class='ACA_ALeft' width='770px'\s*>(?P<step>[^<]*)</td>"
    r"|Marked as\s*<span[^>]*>(?P<result>[^<]*)</span>\s*on\s*<span[^>]*>(?P<date>[^<]*)</span>")


def parse_steps(fragment: str) -> list[dict]:
    """The Processing Status history as (step, result, date). Staff names and free-text
    comments sit in the same HTML and can hold names and phone numbers, so we match the two
    structures we want and never read anything else."""
    steps, step = [], ""
    for m in STEP_OR_ENTRY.finditer(fragment):
        if m.group("step") is not None:
            step = _text(m.group("step"))
        elif step:
            steps.append({"step": step, "result": _text(m.group("result")),
                          "date": _iso(m.group("date"))})
    return [s for s in steps if s["date"]]  # "TBD" rows are steps that have not happened


class Accela:
    def __init__(self, city: dict):
        self.base = city["base_url"].rstrip("/")  # e.g. https://aca-prod.accela.com/YORBALINDA
        self.origin = "/".join(self.base.split("/")[:3])
        self.agency = self.base.rsplit("/", 1)[1]
        self.delay = city.get("delay_seconds", 8)
        self.requests = 0
        self.last_url = ""
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def _call(self, url: str, data: bytes | None = None, headers: dict | None = None) -> str:
        # The portal rejects a form post with no Origin and Referer ("potential cross-site
        # request forgery"), so we send what a browser sends.
        h = {"User-Agent": UA, "Origin": self.origin, "Referer": url, **(headers or {})}
        req = urllib.request.Request(url, data=data, headers=h)
        for attempt in (1, 2, 3):
            try:
                with self.opener.open(req, timeout=90) as resp:
                    out = resp.read().decode("utf-8", "replace")
                    self.last_url = resp.geturl()
                break
            except urllib.error.HTTPError as e:
                if e.code in (403, 429):
                    sys.exit(f"HTTP {e.code}: the portal may be blocking us. Stopping; do not retry soon.")
                if attempt == 3:
                    sys.exit(f"HTTP {e.code} three times on {url.split('?')[0]}. Stopping.")
                time.sleep(30)
            except OSError as e:
                if attempt == 3:
                    sys.exit(f"Network error three times: {e}. Stopping.")
                print(f"  connection problem ({e}); waiting {90 * attempt}s", flush=True)
                time.sleep(90 * attempt)
        self.requests += 1
        time.sleep(self.delay)
        return out

    def search(self, module: str, record_type: str, start: dt.date, end: dt.date, parcel: str = "",
               address: tuple[str, str, str] | None = None):
        """Yield result rows for one record type, a page (10 rows) at a time. With `parcel`,
        only records on that parcel number; with `address` (number, direction, street name),
        only records at that address. The date range then matters only on tabs that have a
        date filter. Parcel numbers and addresses are search terms only: never printed."""
        url = f"{self.base}/Cap/CapHome.aspx?module={module}&TabName={module}"
        page = self._call(url)
        # An empty record type means "any type" (parcel and address modes). Some tabs have no
        # type list at all (Anaheim's Building tab, 2026-12-11); then the field is left out.
        if record_type and f'value="{html.escape(record_type)}"' not in page:
            sys.exit(f"Record type '{record_type}' is not offered on the {module} tab.")
        fields = form_fields(page)
        if record_type or FORM + "ddlGSPermitType" in fields:
            fields[FORM + "ddlGSPermitType"] = record_type
        if parcel:
            fields[FORM + "txtGSParcelNo"] = parcel
        if address:
            num, direction, street = address
            fields[FORM + "txtGSNumber$ChildControl0"] = num  # number range: from ...
            fields[FORM + "txtGSNumber$ChildControl1"] = num  # ... to the same number
            fields[FORM + "ddlGSDirection"] = direction
            fields[FORM + "txtGSStreetName"] = street
        if FORM + "txtGSStartDate" in fields:  # some tabs have no date filter
            fields[FORM + "txtGSStartDate"] = start.strftime("%m/%d/%Y")
            fields[FORM + "txtGSEndDate"] = end.strftime("%m/%d/%Y")
        target, n = "ctl00$PlaceHolderMain$btnNewSearch", 1
        while True:
            fields.update({"__EVENTTARGET": target, "__EVENTARGUMENT": ""})
            page = self._call(url, urllib.parse.urlencode(fields).encode())
            if "Potential cross-site request forgery" in page:
                sys.exit(f"The portal refused the {module} search. Stopping.")
            if "CapDetail.aspx" in self.last_url:
                # One match: the portal skips the list and opens the record itself.
                yield [single_result(page, self.last_url)]
                return
            rows = parse_list(page)
            if not parcel and not address:  # parcel numbers are never printed or saved
                print(f"  {module} / {record_type.split('/', 1)[1]} page {n}: {len(rows)} rows", flush=True)
            yield rows
            nxt = re.search(r"__doPostBack\(&#39;([^&]*)&#39;,&#39;&#39;\)\"[^>]*>Next", page)
            if not rows or not nxt:
                return
            fields, target, n = form_fields(page), html.unescape(nxt.group(1)), n + 1

    def record(self, module: str, detail: str) -> tuple[str, list[dict]]:
        """One record: its parcel number and its dated history. Two requests."""
        url = self.origin + detail
        page = self._call(url)
        parcel = re.search(r"Parcel Number:\s*([0-9][0-9\- ]*)", page)
        body = json.dumps({"agencyCode": self.agency, "moduleName": module}).encode()
        raw = self._call(url.split("?")[0] + "/GetProcessingData", body,
                         {"Content-Type": "application/json; charset=utf-8", "Referer": url})
        return (parcel.group(1) if parcel else ""), parse_steps(json.loads(raw).get("d") or "")


def single_result(page: str, url: str) -> dict:
    """The list-row fields for a search that jumped straight to one record's page."""
    def label(name):
        m = re.search(r'id="[^"]*_%s"[^>]*>(.*?)</span>' % name, page, re.S)
        return _text(m.group(1)) if m else ""
    path = "/" + url.split("/", 3)[3]
    rec = re.search(r"capID1=([^&]*)&capID2=([^&]*)&capID3=([^&]*)", url, re.I)
    return {"id": "-".join(rec.groups()) if rec else path, "detail": path,
            # The record page shows no opened date (checked on Yorba Linda, 2026-11-17), so
            # `applied` stays blank for these rather than borrowing a history date.
            "opened": "", "type": label("lblPermitType"), "status": label("lblRecordStatus"),
            "address": "", "single": True}


def first_date(steps: list[dict], wanted: list[list[str]], last: bool = False) -> str:
    """Date of the first (or last) history entry matching any [step, result] pair.
    An empty step matches any step."""
    hits = [s["date"] for s in steps
            if any((not w[0] or w[0] == s["step"]) and w[1] == s["result"] for w in wanted)]
    return (max(hits) if last else min(hits)) if hits else ""


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def _open_cache(city_key: str, refresh: bool):
    cache = PORTAL / "cache" / city_key
    cache.mkdir(parents=True, exist_ok=True)
    rec_f, step_f = cache / "records.csv", cache / "steps.csv"
    records = {r["record_key"]: r for r in read_csv(rec_f)} if rec_f.exists() and not refresh else {}
    steps = read_csv(step_f) if step_f.exists() and not refresh else []
    return cache, records, steps


def _save_record(client, city, cache, records, steps, kind, module, r, key) -> None:
    """Open one record, keep type, status, dates and hashed keys, and save straight away."""
    # The list shows "<street> <CITY> CA <zip>"; keep the street so it can match APR addresses.
    tail = re.compile(r"\s+%s\s+CA\b.*$" % re.escape(city["name"]), re.I)
    parcel, hist = client.record(module, r["detail"])
    records[key] = {
        "record_key": key, "module": kind, "apply_month": r["opened"][:7],
        "case_type": r["type"], "work_class": "", "status": r["status"], "applied": r["opened"],
        "apn_key": _hash(norm_apn(parcel), digits_only=True),
        "addr_key": _hash(norm_address(tail.sub("", r["address"])), digits_only=False)}
    steps += [{"record_key": key, "seq": i, **s} for i, s in enumerate(hist)]
    write_csv(cache / "records.csv", list(records.values()), FIELDS)
    write_csv(cache / "steps.csv", steps, STEP_FIELDS)


def run(city_key: str, start: str, end: str, refresh: bool, max_records: int,
        kinds=("plans", "permits")) -> None:
    city = load_city(city_key)
    if city.get("platform") != "accela":
        sys.exit(f"{city_key} is not an Accela portal.")
    cache, records, steps = _open_cache(city_key, refresh)
    y, m = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    d_from, d_to = dt.date(y, m, 1), dt.date(ey, em, calendar.monthrange(ey, em)[1])
    client, fetched = Accela(city), 0

    for kind in kinds:
        for module, record_type in city.get(f"{kind}_record_types", []):
            for rows in client.search(module, record_type, d_from, d_to):
                for r in rows:
                    key = hashlib.sha256(r["id"].encode()).hexdigest()[:16]
                    if key in records or not (d_from.isoformat() <= r["opened"] <= d_to.isoformat()):
                        continue
                    if fetched >= max_records:
                        break
                    _save_record(client, city, cache, records, steps, kind, module, r, key)
                    fetched += 1
                # Stop once a whole page is older than --start.
                # KNOWN LIMIT (Yorba Linda Building tab, 2026-11-15): the list is NOT one
                # newest-first run. The first 100 results ran from October 2026 back to October
                # 2025; the next results started at October 2026 again. The real order is
                # unknown, so this stop can fire early and a run cannot promise full coverage
                # of a date range on a tab that has no date filter. Use --parcels-from instead.
                if fetched >= max_records or (rows and all(r["opened"] < d_from.isoformat() for r in rows)):
                    break
    build(city_key, city)
    print(f"{client.requests} requests sent to {city['name']}'s portal; {fetched} new records.")
    if fetched >= max_records:
        print(f"Stopped at --max-records {max_records}. Run again to continue from the cache.")


def run_parcels(city_key: str, source: Path, min_year: int, max_parcels: int,
                all_rows: bool = False) -> None:
    """Look up permits parcel by parcel, for the parcels a public APR Table A2 extract lists
    with a building permit date. This is the way in when a tab has no date filter.

    `source` is a CSV with APN, YEAR and BP_ISSUE_DT1 columns (the public APR download, kept
    in the ignored data/raw/ folder). Parcel numbers are used as search terms only: the done
    list and every saved row hold the reversible code."""
    city = load_city(city_key)
    cache, records, steps = _open_cache(city_key, refresh=False)
    done_f = cache / "parcels_done.txt"
    done = set(done_f.read_text().split()) if done_f.exists() else set()
    parcels = apr_parcels(source, min_year, all_rows)
    todo = [(h, apn) for h, apn in sorted(parcels.items()) if h not in done][:max_parcels]
    print(f"{len(parcels)} parcels since {min_year}; {len(todo)} to look up now.")
    client, fetched, far = Accela(city), 0, dt.date(1970, 1, 1)
    # Housing types, plus types used only for the APR check (Huntington Beach's "Residential
    # Combo", owner decision 2026-12-14); apr_compare.py keeps the two uses apart.
    wanted = set(city.get("housing_permit_types", [])) | set(city.get("apr_check_permit_types", []))
    for n, (h, apn) in enumerate(todo, 1):
        found = 0
        # No type filter here. On Yorba Linda (2026-11-15) a parcel search filtered to
        # "Residential New Building" missed permits that the unfiltered search lists under
        # that same type name; the cause is unknown. So list everything on the parcel and
        # keep the housing types by name.
        for module in sorted({m for m, _ in city.get("permits_record_types", [])}):
            for rows in client.search(module, "", far, dt.date.today(), parcel=apn):
                for r in rows:
                    if r["type"] not in wanted:
                        continue
                    found += 1
                    key = hashlib.sha256(r["id"].encode()).hexdigest()[:16]
                    if key not in records:
                        _save_record(client, city, cache, records, steps, "permits", module, r, key)
                        fetched += 1
        done.add(h)
        done_f.write_text("\n".join(sorted(done)))
        print(f"  parcel {n}/{len(todo)}: {found} permits listed", flush=True)
    build(city_key, city)
    print(f"{client.requests} requests sent to {city['name']}'s portal; {fetched} new records.")


def addr_search_key(addr: str) -> str:
    """Matching code (reversible) for an APR street address, the same in accela.py and apr_compare.py."""
    return _hash(norm_address(addr), digits_only=False)


def run_addresses(city_key: str, source: Path, min_year: int, max_addresses: int,
                  include_matched: bool = False, all_rows: bool = False) -> None:
    """Look up permits by street address, for the APR Table A2 rows the parcel lookup did not
    match (plan step 10). On Yorba Linda, new tract homes sit in the APR under a parcel number
    from before the lots were split, so the parcel search cannot find them.

    Rows whose parcel already has a match in cache/<city>/apr_compare.csv are skipped unless
    `include_matched`. No record type filter (see run_parcels); housing types are kept by name.
    Addresses are search terms only: the done list and the hit list hold reversible codes."""
    city = load_city(city_key)
    cache, records, steps = _open_cache(city_key, refresh=False)
    done_f, hits_f = cache / "addresses_done.txt", cache / "address_hits.csv"
    done = set(done_f.read_text().split()) if done_f.exists() else set()
    hits = read_csv(hits_f) if hits_f.exists() else []
    matched = set()
    if not include_matched and (cache / "apr_compare.csv").exists():
        by_key = {r["record_key"]: r["apn_key"] for r in records.values()}
        matched = {by_key.get(r["record_key"], "") for r in read_csv(cache / "apr_compare.csv")}
    todo, skipped, bad = {}, 0, 0
    for row in read_csv(source):
        if not (all_rows or row.get("BP_ISSUE_DT1")) or int(row["YEAR"]) < min_year:
            continue
        if _hash(norm_apn(row["APN"]), digits_only=True) in matched:
            skipped += 1
            continue
        parts = split_address(row.get("STREET_ADDRESS", ""))
        if not parts[0]:
            bad += 1
            continue
        todo.setdefault(addr_search_key(row["STREET_ADDRESS"]), parts)
    found_total = len(todo)
    todo = [(k, v) for k, v in sorted(todo.items()) if k not in done][:max_addresses]
    print(f"{found_total} addresses since {min_year} ({skipped} rows skipped: parcel already matched; "
          f"{bad} not in 'number + street' form); {len(todo)} to look up now.")
    client, fetched, far = Accela(city), 0, dt.date(1970, 1, 1)
    wanted = set(city.get("housing_permit_types", []))
    misses = singles = 0
    for n, (k, parts) in enumerate(todo, 1):
        found = 0
        for module in sorted({m for m, _ in city.get("permits_record_types", [])}):
            for rows in client.search(module, "", far, dt.date.today(), address=parts):
                for r in rows:
                    if r["type"] not in wanted:
                        continue
                    found += 1
                    singles += bool(r.get("single"))
                    key = hashlib.sha256(r["id"].encode()).hexdigest()[:16]
                    if key not in records:
                        _save_record(client, city, cache, records, steps, "permits", module, r, key)
                        fetched += 1
                    if {"search_addr_key": k, "record_key": key} not in hits:
                        hits.append({"search_addr_key": k, "record_key": key})
        misses += found == 0
        done.add(k)
        write_csv(hits_f, hits, HIT_FIELDS)
        done_f.write_text("\n".join(sorted(done)))
        print(f"  address {n}/{len(todo)}: {found} housing permits listed", flush=True)
    build(city_key, city)
    print(f"{client.requests} requests sent to {city['name']}'s portal; {fetched} new records; "
          f"{misses} of {len(todo)} addresses had no housing permit; {singles} single-result "
          f"pages (no applied date).")


def build(city_key: str, city: dict) -> None:
    """Turn the cached history into the same columns energov.py writes."""
    cache = PORTAL / "cache" / city_key
    if not (cache / "records.csv").exists():
        # Nothing saved yet, e.g. every listed record fell outside the dates (Brea, 2026-12-11).
        print(f"No records cached for {city['name']} yet; nothing to build.")
        return
    records, by_rec = read_csv(cache / "records.csv"), {}
    for s in read_csv(cache / "steps.csv") if (cache / "steps.csv").exists() else []:
        by_rec.setdefault(s["record_key"], []).append(s)
    for r in records:
        hist = by_rec.get(r["record_key"], [])
        if r["module"] == "permits":
            r["issued"] = first_date(hist, city.get("permit_issued_steps", []))
            r["finaled"] = first_date(hist, city.get("permit_finaled_steps", []))
        else:
            r["completed"] = first_date(hist, city.get("plan_approved_steps", []), last=True)
    records.sort(key=lambda r: (r["applied"], r["record_key"]))
    for kind in ("plans", "permits"):
        rows = [r for r in records if r["module"] == kind]
        write_csv(PORTAL / f"{city_key}_{kind}.csv", rows, FIELDS)
        print(f"{kind}: {len(rows)} rows -> data/portal/{city_key}_{kind}.csv", flush=True)
    keep = {r["record_key"] for r in records}
    write_csv(PORTAL / f"{city_key}_steps.csv",
              [s for rk in sorted(keep) for s in by_rec.get(rk, [])], STEP_FIELDS)


def list_types(city_key: str) -> None:
    from collections import Counter
    cache = PORTAL / "cache" / city_key
    kind = {r["record_key"]: (r["module"], r["case_type"]) for r in read_csv(cache / "records.csv")}
    print("\nrecord type (count) / status (count)")
    for (k, t), n in Counter(kind.values()).most_common():
        print(f"  {n:5d}  {k}: {t}")
    print("\nhistory: record type / step / result (records with it)")
    seen = Counter()
    for s in read_csv(cache / "steps.csv"):
        seen[(kind[s["record_key"]][1], s["step"], s["result"], s["record_key"])] = 1
    for (t, step, result), n in sorted(Counter(k[:3] for k in seen).items()):
        print(f"  {n:5d}  {t}  /  {step}  /  {result}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--city", required=True)
    p.add_argument("--start", required=True, help="first opened month, YYYY-MM")
    p.add_argument("--end", required=True, help="last opened month, YYYY-MM")
    p.add_argument("--refresh", action="store_true", help="ignore the cache and re-request")
    p.add_argument("--max-records", type=int, default=150, help="most new records to open in one run")
    p.add_argument("--kinds", nargs="+", default=["plans", "permits"], choices=["plans", "permits"])
    p.add_argument("--parcels-from", type=Path, help="look up the parcels in this APR Table A2 CSV instead of paging")
    p.add_argument("--min-year", type=int, default=2023, help="with --parcels-from/--addresses-from: earliest APR reporting year")
    p.add_argument("--all-rows", action="store_true", help="with --parcels-from/--addresses-from: also rows with no permit date yet")
    p.add_argument("--max-parcels", type=int, default=100, help="with --parcels-from: most parcels in one run")
    p.add_argument("--addresses-from", type=Path, help="look up the street addresses in this APR Table A2 CSV (plan step 10)")
    p.add_argument("--max-addresses", type=int, default=100, help="with --addresses-from: most addresses in one run")
    p.add_argument("--include-matched", action="store_true", help="with --addresses-from: also rows whose parcel is already matched")
    p.add_argument("--build-only", action="store_true", help="rebuild the CSVs from the cache; no requests")
    p.add_argument("--list-types", action="store_true", help="print the types, steps and results found")
    a = p.parse_args()
    if a.build_only:
        build(a.city, load_city(a.city))
    elif a.addresses_from:
        run_addresses(a.city, a.addresses_from, a.min_year, a.max_addresses, a.include_matched, a.all_rows)
    elif a.parcels_from:
        run_parcels(a.city, a.parcels_from, a.min_year, a.max_parcels, a.all_rows)
    elif not a.list_types:  # --list-types alone reads the cache and sends no request
        run(a.city, a.start, a.end, a.refresh, a.max_records, a.kinds)
    if a.list_types:
        list_types(a.city)
