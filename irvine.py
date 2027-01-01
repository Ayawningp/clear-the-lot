"""Pull housing permits from Irvine's legacy permit search (permits.cityofirvine.org/irvinepermits),
a custom system with an anonymous search form (checked 2026-12-16).

Prototype, not legal or financial advice. Irvine's website and app policy permits downloading
information for non-commercial purposes (owner, 2026-12-16; terms_notes in cities.json).

How it works:
  * The search form takes a permit type code (`irvine_type_codes` in cities.json) and an
    application date range (MM/DD/YYYY..MM/DD/YYYY). The portal answers at most 25 records per
    search ("The system currently limits the results to queries with matching cases of 25 or
    less", its QBE help page), so a window that is too broad, or returns 25 rows, is cut in two
    until it fits (down to one day).
  * The results list gives the permit number, application date, address, type, description, map
    and lot, but no issue date. Each permit is then opened once for its dates (Applied, Approved,
    Issued, Final, Expires), status, type and parcel.
  * Only the fields named in FIELDS are kept. Applicant, owner, customer and description are never
    read into a row, printed or saved; permit numbers, addresses and parcels are stored as reversible
    codes (the same functions as the other fetchers, so apr_compare.py can join on them).
  * One request every `delay_seconds` (10); robots.txt is checked first; HTTP 403/429 or a CAPTCHA
    stops the run. Resumable: windows searched and permits opened are cached under
    data/portal/cache/irvine/ (git-ignored), and the CSV is rebuilt from the cache.

Run:  python irvine.py --city irvine --start 2023-01 --end 2026-11 [--types radu rbp] [--max-records N] [--window-days 7]
      python irvine.py --city irvine --build-only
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
import urllib.robotparser
from pathlib import Path

from accela import write_csv
from clean import norm_address, norm_apn
from energov import FIELDS
from extract import _hash

ROOT = Path(__file__).resolve().parent
PORTAL = ROOT / "data" / "portal"
UA = "Mozilla/5.0 (research prototype; low-rate)"  # the same as the other fetchers
LIMIT = 25           # the portal's own cap on matching records per search (QBE help page)
OPEN_FIELDS = ("Applied", "Approved", "Issued", "Final", "Expires")


# ---------------------------------------------------------------- parsing (no network)

def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>|&nbsp;", " ", fragment))).strip()


def _cells(row: str) -> list[str]:
    return re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.I | re.S)


def _iso(s: str) -> str:
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", s or "")
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""


def blocked(page: str) -> str:
    low = page.lower()
    for sign in ("captcha", "access denied", "request blocked", "too many requests"):
        if sign in low:
            return sign
    return ""


def parse_results(page: str) -> tuple[str, list[dict]]:
    """('rows', [...]) for a results list, ('none', []) for no records, ('broad', []) when the
    portal sends the search form back (too many records), ('invalid', []) for bad criteria.
    Each row: number, applied, type, link (and address, for its hash only)."""
    if "returned no records" in page:
        return "none", []
    if "Invalid Search criteria" in page:
        return "invalid", []
    if "Permit Search Results" not in page:
        return "broad", []
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.I | re.S):
        link = re.search(r"""(Default\.asp\?Build=PM\.pmPermit\.MainTab[^"'>]*)""", row)
        cells = _cells(row)
        if not link or len(cells) < 4:
            continue
        # columns: Permit#, App. Date, Street Address, Type, Description (never read), Map, Lot
        out.append({"number": _text(cells[0]), "applied": _iso(_text(cells[1])),
                    "address": _text(cells[2]), "type": _text(cells[3]),
                    "link": html.unescape(link.group(1))})
    return "rows", out


def _after_label(page: str, label: str) -> str:
    """Text of the first cell after the cell whose text is exactly `label`."""
    cells = [_text(c) for c in _cells(page)]
    for i, c in enumerate(cells[:-1]):
        if c.rstrip(":") == label:
            return cells[i + 1]
    return ""


def parse_permit(page: str) -> dict:
    """The fields we keep from a permit page. Dates come from the row under the header cells
    Applied | Approved | Issued | Final | Expires. Applicant, owner and description are not read."""
    dates = dict.fromkeys(OPEN_FIELDS, "")
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.I | re.S)
    for i, row in enumerate(rows[:-1]):
        heads = [_text(c) for c in _cells(row)]
        if all(f in heads for f in OPEN_FIELDS):
            vals = [_text(c) for c in _cells(rows[i + 1])]
            for f in OPEN_FIELDS:
                j = heads.index(f)
                dates[f] = _iso(vals[j]) if j < len(vals) else ""
            break
    # 'APN: 12345678 Map: 12-345 Lot: 12' (seen 2026-12-16): the eight digits after "APN:".
    parcel = re.search(r"APN:\s*([\d-]{8,11})", _after_label(page, "Parcel Info"))
    return {"applied": dates["Applied"], "approved": dates["Approved"], "issued": dates["Issued"],
            "finaled": dates["Final"], "expires": dates["Expires"],
            "status": _after_label(page, "Status"), "type": _after_label(page, "Type"),
            "apn": parcel.group(1) if parcel else ""}


def record_key(number: str) -> str:
    return hashlib.sha256(number.encode()).hexdigest()[:16]


def to_row(listed: dict, opened: dict, code: str) -> dict:
    applied = opened["applied"] or listed["applied"]
    return {"record_key": record_key(listed["number"]), "module": "permits",
            "apply_month": applied[:7], "case_type": opened["type"] or listed["type"],
            "work_class": code, "status": opened["status"], "applied": applied,
            "issued": opened["issued"], "finaled": opened["finaled"], "completed": opened["approved"],
            "expires": opened["expires"],
            "apn_key": _hash(norm_apn(opened["apn"]), digits_only=True),
            "addr_key": _hash(norm_address(listed["address"]), digits_only=False)}


def halves(a: dt.date, b: dt.date) -> list[tuple[dt.date, dt.date]]:
    mid = a + (b - a) // 2
    return [(a, mid), (mid + dt.timedelta(days=1), b)]


def months(start: str, end: str) -> list[tuple[dt.date, dt.date]]:
    y, m = map(int, start.split("-"))
    ye, me = map(int, end.split("-"))
    out = []
    while (y, m) <= (ye, me):
        out.append((dt.date(y, m, 1), dt.date(y, m, calendar.monthrange(y, m)[1])))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def chunks(a: dt.date, b: dt.date, days: int) -> list[tuple[dt.date, dt.date]]:
    """Split a..b into windows of at most `days` days (the last may be shorter)."""
    out = []
    while a <= b:
        e = min(a + dt.timedelta(days=days - 1), b)
        out.append((a, e))
        a = e + dt.timedelta(days=1)
    return out


# ---------------------------------------------------------------- the client

class Irvine:
    def __init__(self, city: dict):
        self.base = city["base_url"].rstrip("/") + "/irvinepermits/"
        self.delay = city.get("delay_seconds", 10)
        self.requests = 0
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.form = None
        self.check_robots()

    def check_robots(self) -> None:
        origin = "/".join(self.base.split("/")[:3])
        rules = self._get(origin + "/robots.txt", allow_missing=True)
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(rules.splitlines())
        if not rp.can_fetch(UA, self.base + "Default.asp"):
            sys.exit("robots.txt disallows the permit search. Stopping.")
        self.delay = max(self.delay, rp.crawl_delay(UA) or 0)

    def _get(self, url: str, data: dict | None = None, allow_missing: bool = False) -> str:
        body = urllib.parse.urlencode(data).encode() if data is not None else None
        req = urllib.request.Request(url, data=body, headers={"User-Agent": UA})
        for attempt in (1, 2, 3):
            try:
                with self.opener.open(req, timeout=90) as resp:
                    out = resp.read().decode("utf-8", "replace")
                break
            except urllib.error.HTTPError as e:
                if e.code in (403, 429):
                    sys.exit(f"HTTP {e.code}: the portal may be blocking us. Stopping; do not retry soon.")
                if allow_missing and e.code in (404, 302):
                    out = ""
                    break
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

    def _form_fields(self) -> dict:
        if self.form is None:
            page = self._get(self.base + "Default.asp?Build=PM.pmPermit.SearchForm&utask=normalview")
            f = {m.group(1): html.unescape(m.group(2)) for m in re.finditer(
                r'<input[^>]*type="hidden"[^>]*name="([^"]+)"[^>]*value="([^"]*)"', page, re.I)}
            for name in re.findall(r'<input type="text" name="([^"]+)"', page, re.I):
                f.setdefault(name, "")
            if "pmPermit..APPLICATION_DATE" not in f:
                sys.exit("The search form has changed (no application date field). Stopping.")
            f.update({"pmPermit..APPROVAL_STATE": "*", "Mine": "N", "Button": "Search for Permits"})
            self.form = f
        return dict(self.form)

    def search(self, code: str, a: dt.date, b: dt.date) -> tuple[str, list[dict]]:
        f = self._form_fields()
        f.update({"pmPermit..PERMIT_TYPE_CODE": code,
                  "pmPermit..APPLICATION_DATE": f"{a:%m/%d/%Y}..{b:%m/%d/%Y}"})
        return parse_results(self._get(self.base + "Default.asp?Build=PM.pmPermit.ResultsList", f))

    def open(self, link: str) -> dict:
        return parse_permit(self._get(self.base + link))


# ---------------------------------------------------------------- runs

def load_city(key: str) -> dict:
    cities = json.loads((PORTAL / "cities.json").read_text(encoding="utf-8"))
    c = cities.get(key)
    if not c or c.get("platform") != "irvine":
        sys.exit(f"{key} is not an Irvine-platform city in cities.json.")
    return c


def run(city_key: str, start: str, end: str, codes: list[str], max_records: int,
        window_days: int = 0) -> None:
    city = load_city(city_key)
    cache = PORTAL / "cache" / city_key
    cache.mkdir(parents=True, exist_ok=True)
    done_f, rec_f = cache / "windows_done.txt", cache / "records.csv"
    done = set(done_f.read_text().split()) if done_f.exists() else set()
    have = {r["record_key"]: r for r in csv.DictReader(open(rec_f, encoding="utf-8"))} if rec_f.exists() else {}
    client, opened, split = Irvine(city), 0, 0
    for code in codes:
        todo = list(months(start, end))
        if window_days:
            # A month-wide search for a busy type can take the portal longer than our
            # 90 s timeout (Irvine building permits, December 16, 2026); start smaller.
            todo = [w for a, b in todo for w in chunks(a, b, window_days)]
        listed = 0
        while todo:
            a, b = todo.pop(0)
            tag = f"{code}:{a}:{b}"
            if tag in done:
                continue
            kind, rows = client.search(code, a, b)
            if kind == "invalid":
                sys.exit(f"The portal called the search for {code} invalid. Stopping.")
            if (kind == "broad" or len(rows) >= LIMIT) and a < b:
                todo[:0] = halves(a, b)
                split += 1
                continue
            if kind == "broad" or len(rows) >= LIMIT:
                print(f"  {code} {a}: still {LIMIT}+ records on one day; some may be missing", flush=True)
            for r in rows:
                key = record_key(r["number"])
                if key in have:
                    continue
                if opened >= max_records:
                    break
                have[key] = to_row(r, client.open(r["link"]), code)
                opened += 1
                write_csv(rec_f, list(have.values()), FIELDS)
            else:
                done.add(tag)
                done_f.write_text("\n".join(sorted(done)))
                listed += len(rows)
                continue
            print(f"Reached --max-records {max_records}; rerun to continue.")
            break
        print(f"  {code}: {listed} listed in new windows", flush=True)
        if opened >= max_records:
            break
    build(city_key)
    print(f"{client.requests} requests; {opened} permits opened; {split} windows split.")


def build(city_key: str) -> None:
    rec_f = PORTAL / "cache" / city_key / "records.csv"
    rows = list(csv.DictReader(open(rec_f, encoding="utf-8"))) if rec_f.exists() else []
    out = PORTAL / f"{city_key}_permits.csv"
    write_csv(out, rows, FIELDS)
    print(f"permits: {len(rows)} rows -> {out.relative_to(ROOT)}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--city", required=True)
    p.add_argument("--start", help="first application month, YYYY-MM")
    p.add_argument("--end", help="last application month, YYYY-MM")
    p.add_argument("--types", nargs="+", help="type codes (default: irvine_type_codes in cities.json)")
    p.add_argument("--max-records", type=int, default=500, help="most permits to open in one run")
    p.add_argument("--window-days", type=int, default=0,
                   help="search in windows of this many days instead of whole months")
    p.add_argument("--build-only", action="store_true", help="rebuild the CSV from the cache; no requests")
    a = p.parse_args()
    if a.build_only:
        build(a.city)
        return
    if not (a.start and a.end):
        p.error("give --start and --end")
    codes = a.types or load_city(a.city).get("irvine_type_codes", [])
    if not codes:
        sys.exit("No type codes: set irvine_type_codes in cities.json or pass --types.")
    run(a.city, a.start, a.end, codes, a.max_records, a.window_days)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
