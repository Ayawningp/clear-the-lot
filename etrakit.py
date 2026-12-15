"""Pull permit and planning (project) records from a city's public CentralSquare eTRAKiT portal.

Prototype. Read-only: it runs the same public search and opens the same public record view a
visitor would, without logging in. It files nothing and contacts no one.

How an eTRAKiT portal differs from Tyler EnerGov (energov.py) and Accela (accela.py), as seen
on San Clemente's portal on 2026-12-13 (16 requests, by hand, before this was written):
  * the search takes ONE field at a time. Permits can be searched by permit number, address,
    type or subtype, but NOT by date or parcel. Projects (planning cases) can also be searched
    by APPLIED date ("at least" / "at most" a date).
  * the permit results list holds no dates at all (number, type, subtype, address); the project
    list holds the applied date and status. Every other date is on the record's own view, which
    opens with one more request per record (a click on the row; an ASP.NET postback).
  * so, by month:
      plans   -> search APPLIED "at least" the first day of --start, keep the listed rows
                 applied in the range, open each one. Any search lists at most 1,000 rows
                 (San Clemente, 2026-12-14); when the date search is cut short, search by
                 project-number year instead and check the count (see _walk_plans).
      permits -> search permit numbers by year ("B26-" = 2026, the number pattern the portal's
                 own search help gives), keep the listed rows of the wanted types, open each
                 one. A month range therefore costs whole years of the chosen types; the
                 applied month is only known once a record is opened. The permit search
                 lists at most 25 rows (San Clemente, 2026-12-14: "25 of 2,419" for "B26-"),
                 so a list cut short is searched again one digit longer ("B26-0", "B26-1",
                 ...) at once, down to about ten numbers a search ("B26-000").
  * rows are clicked from their list page's form state, never from the previous record's
    view: a view's state can carry the previous record's address and map link over to a
    record that has none (San Clemente, 2026-12-14; see parse_detail).
  * the parcel search lists parcels, and a parcel's view showed no list of permits or projects
    (San Clemente, 2026-12-13), so there is no parcel mode yet (--parcels-from says so).

Polite by design (ground rules: no scraping at volume):
  * robots.txt is read before anything else and obeyed; a 403 on it stops the run
  * one request every `delay_seconds` from cities.json (10 for these cities)
  * every opened record is cached at once, so a re-run never re-opens it (--refresh to force),
    and a finished, closed month or year is not searched again
  * --max-records caps a run; stops on HTTP 403/429, on a CAPTCHA, or on a block-like page;
    backs off for minutes on a dropped connection

Privacy: the record view shows owner, applicant and contractor names, phone numbers,
descriptions and notes. None is read into a row: we match the type, status and date labels by
their ids and nothing else. The parcel number and site address are read only to hash them with
extract._hash, exactly as energov.py does. Record numbers, project names and descriptions are
never written to disk; the cache holds the same columns as the output (FIELDS in energov.py).

Cities with "inventory_only" in data/portal/cities.json are refused, except for a small test
(--test-sample, at most 10 records) on a city whose entry has "test_sample_allowed": true.

Run:
  python etrakit.py --city san_clemente --start 2026-11 --end 2026-11 --test-sample --max-records 3
  python etrakit.py --city san_clemente --start 2026-11 --end 2026-11 --list-types
"""
import argparse
import calendar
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

from clean import norm_address, norm_apn
from energov import FIELDS, months, read_csv, write_csv
from extract import _hash

ROOT = Path(__file__).parent
PORTAL = ROOT / "data" / "portal"
UA = "Mozilla/5.0 (research prototype; low-rate)"  # the same as energov.py
GRID = "ctl00$cplMain$rgSearchRslts"
TEST_SAMPLE_MAX = 10

# The two record groups. `page` = the search page; `key` = the data key the results grid
# publishes for each row; `labels` = the ids of the record view's spans (suffixes after
# "cplMain_ctlNN_"), read on San Clemente 2026-12-13.
GROUPS = {
    "permits": {"page": "permit", "key": "PERMIT_NO", "number_field": "Permit_Main.PERMIT_NO",
                "number_label": "lblPermitNo",
                "labels": {"type": "lblPermitType", "subtype": "lblPermitSubtype",
                           "status": "lblPermitStatus", "applied": "lblPermitAppliedDate",
                           "approved": "lblPermitApprovedDate", "issued": "lblPermitIssuedDate",
                           "finaled": "lblPermitFinaledDate", "expires": "lblPermitExpirationDate"}},
    "plans": {"page": "project", "key": "PROJECT_NO", "date_field": "Project_Main.APPLIED",
              "number_field": "Project_Main.PROJECT_NO", "number_label": "lblActivityNo",
              "labels": {"type": "lblProjectType", "subtype": "lblProjectsubtype",
                         "status": "lblProjectstatus", "applied": "lblProjectAppliedDate",
                         "approved": "lblProjectApprovedDate", "closed": "lblProjectClosedDate",
                         "expires": "lblProjectExpiredDate"}},
}
# Results-grid columns we read, by header with spaces and underscores removed. Every other
# column (address, project name, record id) is never read.
LIST_COLUMNS = {"PERMITTYPE": "type", "PROJECTTYPE": "type", "PERMITSUBTYPE": "subtype",
                "PROJECTSUBTYPE": "subtype", "APPLIED": "applied", "STATUS": "status"}


# ---------------------------------------------------------------- parsing (no network)

def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def _iso(mdy: str) -> str:
    """'1/2/2026' -> '2026-01-02'. Blank when the portal shows no date (never guessed)."""
    try:
        return dt.datetime.strptime(mdy.strip().split(" ")[0], "%m/%d/%Y").date().isoformat()
    except (ValueError, IndexError):
        return ""


def form_fields(page: str) -> dict:
    """Every field a browser posts back from an ASP.NET page (hidden state included).
    Login fields are posted empty, as a browser that is not logged in does."""
    out = {}
    for tag in re.findall(r"<input[^>]*>", page):
        name = re.search(r'name="([^"]*)"', tag)
        kind = re.search(r'type="([^"]*)"', tag)
        kind = kind.group(1).lower() if kind else "text"
        if not name or kind in ("submit", "button", "image", "password"):
            continue
        if kind in ("checkbox", "radio") and "checked" not in tag:
            continue
        value = re.search(r'value="([^"]*)"', tag)
        out[html.unescape(name.group(1))] = html.unescape(value.group(1)) if value else ""
    for name, body in re.findall(r'<select[^>]*name="([^"]*)"[^>]*>(.*?)</select>', page, re.S):
        sel = (re.search(r'<option[^>]*selected[^>]*value="([^"]*)"', body)
               or re.search(r'<option[^>]*value="([^"]*)"', body))
        out[html.unescape(name)] = html.unescape(sel.group(1)) if sel else ""
    return out


def search_options(page: str) -> list[str]:
    """The fields the search form offers (values of its 'search by' drop-down)."""
    m = re.search(r'<select[^>]*name="ctl00\$cplMain\$ddSearchBy"[^>]*>(.*?)</select>', page, re.S)
    return re.findall(r'<option[^>]*value="([^"]*)"', m.group(1)) if m else []


def search_operators(page: str) -> list[str]:
    """The operators the search form offers (values of its operator drop-down)."""
    m = re.search(r'<select[^>]*name="ctl00\$cplMain\$ddSearchOper"[^>]*>(.*?)</select>', page, re.S)
    return re.findall(r'<option[^>]*value="([^"]*)"', m.group(1)) if m else []


def blocked(page: str) -> str:
    """Why a page looks like a block, or ''. The api.js include alone is not a CAPTCHA: San
    Clemente's search page loads it on every visit with an empty reCAPTCHA panel."""
    if re.search(r'class="g-recaptcha"|data-sitekey=', page):
        return "the portal shows a CAPTCHA"
    if re.search(r"(?i)access denied|request rejected|too many requests", page[:5000]):
        return "the portal answered with a block page"
    return ""


def parse_list(page: str, group: str) -> list[dict]:
    """Rows of one results page: the grid's data key (record number, used for the next
    request and hashed, never saved) and the type, subtype, applied and status columns."""
    keys = re.search(r'"_clientKeyValues":(\{.*?\}\})', page)
    keys = json.loads(keys.group(1)) if keys else {}
    # Not one regex over the whole <table>: the grid nests a pager table inside it, which
    # would end a lazy match early (San Clemente's project list, 2026-12-13).
    start = page.find('id="ctl00_cplMain_rgSearchRslts_ctl00"')
    if start < 0:
        return []
    heads = re.findall(r'<th[^>]*class="[^"]*rgHeader[^"]*"[^>]*>(.*?)</th>', page[start:], re.S) \
        or re.findall(r'<th[^>]*scope="col"[^>]*>(.*?)</th>', page[start:], re.S) \
        or re.findall(r"<th[^>]*>(.*?)</th>", page[start:page.find("rgSearchRslts_ctl00__0", start)], re.S)
    heads = [re.sub(r"[\s_]", "", _text(h)).upper() for h in heads]
    rows = []
    for idx, tr in re.findall(r'<tr[^>]*id="ctl00_cplMain_rgSearchRslts_ctl00__(\d+)"[^>]*>(.*?)</tr>',
                              page[start:], re.S):
        number = (keys.get(idx) or {}).get(GROUPS[group]["key"], "")
        if not number:
            continue
        cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        row = {"index": int(idx), "number": number}
        for h, c in zip(heads, cells):
            if h in LIST_COLUMNS:
                row[LIST_COLUMNS[h]] = _iso(_text(c)) if h == "APPLIED" else _text(c)
        rows.append(row)
    return rows


def more_results_note(page: str) -> str:
    """The portal's own note when a search found more rows than it lists, or ''."""
    m = re.search(r'id="cplMain_lblMoreResults"[^>]*>(.*?)</span>', page, re.S)
    return _text(m.group(1)) if m else ""


PAGE_ROWS = 20


def listed_count(note: str) -> int:
    """How many rows the search lists, from the portal's note: 'Your search returned 546 total
    record(s).' -> 546; 'returned 1,000 of 2,115 total records' -> 1000; -1 with no count."""
    m = re.search(r"returned\s+([\d,]+)", note or "")
    return int(m.group(1).replace(",", "")) if m else -1


def check_first_page(page: str, group: str) -> None:
    """The first results page of a search must hold the first rows: 20, or all of them when
    fewer. On 2026-12-14 a search posted from the previous search's last results page opened
    on that page number (San Clemente: 'CONTAINS 25-', 546 cases, came up on page 28 with its
    last 6 rows), so whole lists were skipped without any error."""
    listed, shown = listed_count(more_results_note(page)), len(parse_list(page, group))
    if listed >= 0 and shown != min(PAGE_ROWS, listed):
        sys.exit(f"The {group} search's first results page is not page 1 "
                 f"({shown} rows shown of {listed}). Stopping.")


def next_button(page: str) -> str:
    """The name of the results grid's "next page" button, or '' on the last page. Seen on San
    Clemente 2026-12-13: <input type="submit" name="...rgSearchRslts$ctl00$ctl03$ctl01$btnPageNext"
    onclick="changePage('next')" ...>, with disabled="disabled" when there is no next page;
    20 rows a page. Posting this button (as a browser without JavaScript does) turns the page:
    tried on San Clemente's project list on 2026-12-14 (pages 2 and 3, rows new and in order).
    The caller also stops when a page brings no new rows."""
    m = re.search(r'<input[^>]*name="([^"]*rgSearchRslts\$[^"]*\$btnPageNext)"[^>]*>', page)
    return html.unescape(m.group(1)) if m and "disabled" not in m.group(0) else ""


def parse_detail(page: str, group: str) -> dict:
    """The record view: type, subtype, status and dates by their label ids; the parcel number
    and site address only so they can be hashed. Names, contacts, descriptions and notes sit
    in the same page and are never read.

    The record's own number is a label: `cplMain_lblActivityNo` on a project view,
    `cplMain_lblPermitNo` on a permit view (San Clemente, 2026-12-14).
    The map link beside the address also carries a record number, but it can be STALE: when a
    record without a site address was opened from the previous record's view, the portal kept
    the previous record's address text and map link (ASP.NET view state carried over; seen on
    San Clemente 2026-12-14). So the address and parcel number are kept only when the map link
    names this same record; otherwise both are left blank (unknown), never borrowed."""
    out = {}
    for field, suffix in GROUPS[group]["labels"].items():
        m = re.search(r'id="cplMain_ctl\d+_%s"[^>]*>(.*?)</span>' % suffix, page, re.S)
        value = _text(m.group(1)) if m else ""
        out[field] = value if field in ("type", "subtype", "status") else _iso(value)
    # The record numbers are used only in memory, to check the right record opened.
    own = re.search(r'id="cplMain_%s"[^>]*>(.*?)</' % GROUPS[group]["number_label"], page, re.S)
    act = re.search(r'id="cplMain_ctl\d+_hlSiteAddress"[^>]*?ActivityNo=([^&\'"]+)', page)
    out["activity_no"] = _text(own.group(1)) if own else ""
    out["map_no"] = html.unescape(act.group(1)) if act else ""
    apn = re.search(r'title="Go to Parcel"[^>]*>(.*?)</a>', page, re.S)
    addr = re.search(r'id="cplMain_ctl\d+_hlSiteAddress"[^>]*>(.*?)</a>', page, re.S)
    same = out["map_no"] and out["map_no"] == (out["activity_no"] or out["map_no"])
    out["apn"] = _text(apn.group(1)) if apn and same else ""
    out["address"] = _text(addr.group(1)) if addr and same else ""
    return out


def same_type(listed: str, viewed: str) -> bool:
    """The list cuts long type names ('ADMINISTRATIVE DEVELOPMENT PER...'); the view does not."""
    if listed.endswith("..."):
        return viewed.startswith(listed[:-3])
    return listed == viewed


def capped_total(note: str) -> int:
    """The total in the portal's note 'Your search returned 1,000 of 2,114 total records', when
    the list is cut short; 0 when it is not (no note, or as many shown as found)."""
    m = re.search(r"returned\s+([\d,]+)\s+of\s+([\d,]+)", note or "")
    if not m:
        return 0
    shown, total = (int(x.replace(",", "")) for x in m.groups())
    return total if total > shown else 0


def record_key(number: str) -> str:
    return hashlib.sha256(number.encode()).hexdigest()[:16]


def to_row(number: str, d: dict, group: str) -> dict:
    """Keep type, status and dates. Hash the identifiers. Drop everything else.
    Permits: the portal's 'Approved Date' (plan check approval) has no column in FIELDS, so it
    is not kept; `completed` stays blank. Plans: `completed` = the project's 'Approved' date
    (the entitlement date portal_link.py uses); the 'Closed' date has no column."""
    return {
        "record_key": record_key(number),
        "module": group,
        "apply_month": d.get("applied", "")[:7],
        "case_type": d.get("type", ""),
        "work_class": d.get("subtype", ""),
        "status": d.get("status", ""),
        "applied": d.get("applied", ""),
        "issued": d.get("issued", "") if group == "permits" else "",
        "finaled": d.get("finaled", "") if group == "permits" else "",
        "completed": d.get("approved", "") if group == "plans" else "",
        "expires": d.get("expires", ""),
        "apn_key": _hash(norm_apn(d.get("apn")), digits_only=True),
        "addr_key": _hash(norm_address(d.get("address")), digits_only=False),
    }


def wanted(row: dict, types: list[str] | None) -> bool:
    """A listed row is opened if its type (or "TYPE / SUBTYPE") is in the city's list.
    None = every type (only allowed with --test-sample)."""
    if types is None:
        return True
    return row.get("type") in types or f"{row.get('type')} / {row.get('subtype')}" in types


# ---------------------------------------------------------------- network

class ETrakit:
    def __init__(self, city: dict):
        self.base = city["base_url"].rstrip("/")  # e.g. https://cdweb.san-clemente.org/etrakit
        self.origin = "/".join(self.base.split("/")[:3])
        self.delay = city.get("delay_seconds", 10)
        self.requests = 0
        self.last_list = {}  # group -> the latest results page (a list page, never a record view)
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.check_robots()

    def check_robots(self) -> None:
        """Read robots.txt first and obey it. No file (404) = no rule."""
        try:
            with self.opener.open(urllib.request.Request(self.origin + "/robots.txt",
                                                         headers={"User-Agent": UA}), timeout=60) as r:
                rules = r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429):
                sys.exit(f"robots.txt answered HTTP {e.code}: treated as a block. Stopping.")
            rules = ""
        except OSError as e:
            sys.exit(f"Cannot reach {self.origin} ({e}). Stopping.")
        self.requests += 1
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(rules.splitlines())
        for page in ("permit", "project"):
            if not rp.can_fetch(UA, f"{self.base}/Search/{page}.aspx"):
                sys.exit(f"robots.txt disallows {self.base}/Search/{page}.aspx. Stopping.")
        self.delay = max(self.delay, rp.crawl_delay(UA) or 0)
        time.sleep(self.delay)

    def _call(self, url: str, fields: dict | None = None) -> str:
        data = urllib.parse.urlencode(fields).encode() if fields is not None else None
        h = {"User-Agent": UA, "Origin": self.origin, "Referer": url}
        if data:
            h["Content-Type"] = "application/x-www-form-urlencoded"
        req = urllib.request.Request(url, data=data, headers=h)
        for attempt in (1, 2, 3):
            try:
                with self.opener.open(req, timeout=90) as resp:
                    out = resp.read().decode("utf-8", "replace")
                break
            except urllib.error.HTTPError as e:
                if e.code in (403, 429):
                    sys.exit(f"HTTP {e.code}: the portal may be blocking us. Stopping; do not retry soon.")
                if attempt == 3:
                    sys.exit(f"HTTP {e.code} three times on {url.split('?')[0]}. Stopping.")
                time.sleep(30)
            except OSError as e:  # dropped or reset connection, timeout: back off for minutes
                if attempt == 3:
                    sys.exit(f"Network error three times: {e}. Stopping.")
                print(f"  connection problem ({e}); waiting {90 * attempt}s", flush=True)
                time.sleep(90 * attempt)
        self.requests += 1
        time.sleep(self.delay)
        why = blocked(out)
        if why:
            sys.exit(f"Stopping: {why}. We do not get around CAPTCHAs or blocks.")
        return out

    def search(self, group: str, field: str, oper: str, value: str):
        """Yield (list page html, rows) for one search, a results page at a time. Search values
        (record-number pieces, dates) carry nothing personal.

        Every row is clicked from its LIST page's form state, and the next page is asked for
        from the list page too, never from a record view: a record view's state can carry the
        previous record's address over (see parse_detail). Paging from a list page and clicking
        rows from it was tested on San Clemente on 2026-12-14. A new search starts from a fresh
        load of the search form: posted from the last results page of the previous search, it
        opened on that page number, not page 1 (San Clemente 2026-12-14; see check_first_page)."""
        url = f"{self.base}/Search/{GROUPS[group]['page']}.aspx"
        form = self._call(url)
        # The operator list follows the chosen field: after a date search it offers only EQUALS,
        # AT LEAST and AT MOST, even on a fresh load of the form in the same session (San
        # Clemente 2026-12-14). Choosing another field posts the page back (the drop-down's own
        # onchange) and brings that field's operators, so do the same, once.
        if field in search_options(form) and search_operators(form) and oper not in search_operators(form):
            fields = form_fields(form)
            fields.update({"__EVENTTARGET": "ctl00$cplMain$ddSearchBy", "__EVENTARGUMENT": "",
                           "ctl00$cplMain$ddSearchBy": field})
            form = self._call(url, fields)
        if field not in search_options(form):
            sys.exit(f"The {group} search does not offer '{field}' (offers {search_options(form)}).")
        if search_operators(form) and oper not in search_operators(form):
            sys.exit(f"The {group} search does not offer the operator '{oper}' "
                     f"(offers {search_operators(form)}).")
        fields = form_fields(form)
        fields.update({"__EVENTTARGET": "ctl00$cplMain$btnSearch", "__EVENTARGUMENT": "",
                       "ctl00$cplMain$ddSearchBy": field, "ctl00$cplMain$ddSearchOper": oper,
                       "ctl00$cplMain$txtSearchString": value})
        page, seen, n = self._call(url, fields), set(), 1
        check_first_page(page, group)
        while True:
            self.last_list[group] = page
            rows = [r for r in parse_list(page, group) if r["number"] not in seen]
            seen.update(r["number"] for r in rows)
            print(f"  {group} search {oper} '{value}' page {n}: {len(rows)} rows", flush=True)
            yield page, rows
            button = next_button(page)
            if not rows or not button:
                return
            fields = form_fields(page)
            fields.update({"__EVENTTARGET": "", "__EVENTARGUMENT": "", button: ""})
            page, n = self._call(url, fields), n + 1

    def open_row(self, group: str, list_page: str, row: dict) -> dict:
        """Click one results row from its list page's state (one request). Returns the parsed
        view. Stops if the view that opens is not the record clicked."""
        url = f"{self.base}/Search/{GROUPS[group]['page']}.aspx"
        fields = form_fields(list_page)
        fields.update({"__EVENTTARGET": GRID, "__EVENTARGUMENT": f"RowClick;{row['index']}"})
        d = parse_detail(self._call(url, fields), group)
        check_opened(d, row)
        return d


def check_opened(d: dict, row: dict) -> None:
    """The view must be the row clicked: by the record's own number label; failing that, by
    the map link's number; failing both, by type (and applied date when listed)."""
    number = d["activity_no"] or d["map_no"]
    if number:
        if number != row["number"]:
            sys.exit("The record view that opened is not the row clicked. Stopping.")
        return
    if not row.get("type") or not same_type(row["type"], d["type"]) \
            or (row.get("applied") and row["applied"] != d["applied"]):
        sys.exit("The record view that opened does not match the row clicked. Stopping.")


# ---------------------------------------------------------------- runs

def load_city(key: str, test_sample: bool) -> dict:
    cities = json.loads((PORTAL / "cities.json").read_text(encoding="utf-8"))
    if key not in cities or key.startswith("_"):
        sys.exit(f"Unknown city '{key}'. Known: {[k for k in cities if not k.startswith('_')]}")
    city = cities[key]
    if city.get("platform") != "etrakit":
        sys.exit(f"{key} is not an eTRAKiT portal.")
    if city.get("fetch_blocked"):
        sys.exit(f"{key}: {city['fetch_blocked']}")
    if not city.get("base_url"):
        sys.exit(f"{key} has no base_url in cities.json: the portal address is not recorded.")
    if city.get("inventory_only") and not (test_sample and city.get("test_sample_allowed")):
        sys.exit(f"{key} is in the portal inventory only. Before pulling: read the terms of use "
                 "(terms_checked, terms_notes), fill the type lists, then remove 'inventory_only' "
                 "in data/portal/cities.json. A small test is possible with --test-sample if the "
                 "entry has \"test_sample_allowed\": true.")
    return city


def _types(city: dict, group: str, test_sample: bool) -> list[str] | None:
    types = city.get(f"etrakit_{group}_types")
    if types is None and not test_sample:
        sys.exit(f"No etrakit_{group}_types list for {city['name']} in cities.json. Run a "
                 "--test-sample with --list-types first, then fill the list (ASSUMPTION).")
    return types


def _cache(city_key: str, refresh: bool):
    cache = PORTAL / "cache" / city_key
    cache.mkdir(parents=True, exist_ok=True)
    rec_f, done_f = cache / "records.csv", cache / "done.txt"
    records = {r["record_key"]: r for r in read_csv(rec_f)} if rec_f.exists() and not refresh else {}
    done = set(done_f.read_text().split()) if done_f.exists() and not refresh else set()
    return cache, records, done


class _Cap(Exception):
    pass


def _harvest(client, cache, records, group, gen, keep, budget, split=False, listed=None) -> str:
    """Walk a search, open every kept row not cached yet, save each at once. Rows are clicked
    from their own list page (see ETrakit.search). Returns '' when the whole list was walked,
    else the portal's note that it was cut short. With split=True a list that is cut short is
    left at once, before any row is opened or page turned, so the caller can search again in
    smaller pieces. `listed` (in memory only) collects number -> applied of every row listed."""
    for n, (page, rows) in enumerate(gen):
        note = more_results_note(page) if n == 0 else note
        if n == 0 and note:
            print(f"  portal note: {note}", flush=True)
            if split and capped_total(note):
                gen.close()
                return note
        if listed is not None:
            listed.update((r["number"], r.get("applied", "")) for r in rows)
        for r in rows:
            if not keep(r) or record_key(r["number"]) in records:
                continue
            if budget["left"] <= 0:
                raise _Cap
            d = client.open_row(group, page, r)
            row = to_row(r["number"], d, group)
            records[row["record_key"]] = row
            write_csv(cache / "records.csv", list(records.values()))
            budget["left"] -= 1
    return note if capped_total(note) else ""


def _walk_plans(client, cache, records, d_from, d_to, types, budget, today) -> bool:
    """Planning cases applied from d_from to d_to. True when every case was listed.

    First one search, APPLIED at least d_from. If the portal lists it whole, walk it. If it is
    cut short (any search lists at most 1,000 rows, in no date order; San Clemente 2026-12-14),
    search by project number instead: the numbers carry a two-digit year after letters
    ('ADP26-001'; ASSUMPTION, seen on San Clemente 2026-12-14, not stated by the city), so
    'PROJECT_NO contains 26-' lists one year of numbers, all types. Years from d_from's to
    this year; then earlier years (a case applied in January can carry last year's number),
    until the cases listed with an applied date on or after d_from add up to the total the
    portal gave for the date search. If they never do, coverage is reported incomplete."""
    keep = lambda r: d_from.isoformat() <= r.get("applied", "") <= d_to.isoformat() and wanted(r, types)
    gen = client.search("plans", GROUPS["plans"]["date_field"], "AT LEAST",
                        f"{d_from.month}/{d_from.day}/{d_from.year}")
    note = _harvest(client, cache, records, "plans", gen, keep, budget, split=True)
    if not note:
        return True
    total = capped_total(note)
    print(f"  the date search is cut short ({total} cases applied since {d_from}); "
          "searching by project-number year instead", flush=True)
    listed, whole = {}, True
    years = list(range(d_from.year, today.year + 1)) + [d_from.year - k for k in (1, 2, 3)]
    for year in years:
        found = sum(1 for a in listed.values() if a >= d_from.isoformat())
        if year < d_from.year and found >= total:
            break
        whole &= _walk_number(client, cache, records, f"{year % 100:02d}-", keep, budget, listed)
    found = sum(1 for a in listed.values() if a >= d_from.isoformat())
    print(f"  planning cases listed with an applied date on or after {d_from}: {found}; "
          f"the portal's total: {total}", flush=True)
    if found < total:
        print("  COVERAGE INCOMPLETE: some planning cases were not listed by any number search.")
    return whole and found >= total


def _walk_number(client, cache, records, piece: str, keep, budget, listed) -> bool:
    """Planning cases whose number contains `piece` ('26-'); one digit longer if cut short."""
    gen = client.search("plans", GROUPS["plans"]["number_field"], "CONTAINS", piece)
    if not _harvest(client, cache, records, "plans", gen, keep, budget, split=len(piece) < 8,
                    listed=listed):
        return True
    if len(piece) >= 8:
        print(f"  list for '{piece}' still cut short; coverage incomplete.")
        return False
    return all([_walk_number(client, cache, records, piece + d, keep, budget, listed)
                for d in "0123456789"])


def run(city_key: str, start: str, end: str, refresh: bool, max_records: int,
        test_sample: bool, kinds=("plans", "permits")) -> None:
    city = load_city(city_key, test_sample)
    if test_sample and max_records > TEST_SAMPLE_MAX:
        sys.exit(f"--test-sample opens at most {TEST_SAMPLE_MAX} records (--max-records).")
    cache, records, done = _cache(city_key, refresh)
    today = dt.date.today()
    y0, m0 = map(int, start.split("-"))
    y1, m1 = map(int, end.split("-"))
    d_from, d_to = dt.date(y0, m0, 1), dt.date(y1, m1, calendar.monthrange(y1, m1)[1])
    client, budget, complete = None, {"left": max_records}, True
    try:
        if "plans" in kinds:
            units = [f"plans:{y}-{m:02d}" for y, m in months(start, end)]
            if not all(u in done for u in units):
                types = _types(city, "plans", test_sample)
                client = client or ETrakit(city)
                if _walk_plans(client, cache, records, d_from, d_to, types, budget, today):
                    # A month is finished once it has ended and its whole list was walked.
                    done.update(u for u, (y, m) in zip(units, months(start, end))
                                if dt.date(y, m, calendar.monthrange(y, m)[1]) < today)
        if "permits" in kinds:
            types = None
            for year in range(y0, y1 + 1):
                for prefix in city.get("etrakit_permit_prefixes", []):
                    unit = f"permits:{prefix}{year % 100:02d}"
                    if unit in done:
                        continue
                    types = types if types is not None else _types(city, "permits", test_sample)
                    client = client or ETrakit(city)
                    walked = _walk_prefix(client, cache, records, f"{prefix}{year % 100:02d}-",
                                          types, budget)
                    if walked and year < today.year:
                        done.add(unit)
            if not city.get("etrakit_permit_prefixes"):
                print("No etrakit_permit_prefixes in cities.json: permits skipped.")
    except _Cap:
        complete = False
    (cache / "done.txt").write_text("\n".join(sorted(done)))
    build(city_key)
    print(f"{client.requests if client else 0} requests sent to {city['name']}'s portal; "
          f"{max_records - budget['left']} records opened.")
    if not complete:
        print(f"Stopped at --max-records {max_records}. Run again to continue from the cache.")


def _walk_prefix(client, cache, records, prefix: str, types, budget) -> bool:
    """Permits whose number begins with `prefix`. If the portal says the list is cut short,
    search again one digit longer ('B26-0', 'B26-1', ...) so no row is missed."""
    gen = client.search("permits", GROUPS["permits"]["number_field"], "BEGINS WITH", prefix)
    if not _harvest(client, cache, records, "permits", gen, lambda r: wanted(r, types), budget,
                    split=len(prefix) <= 12):
        return True
    if len(prefix) > 12:
        print(f"  list for {prefix} still cut short; coverage incomplete.")
        return False
    return all([_walk_prefix(client, cache, records, prefix + d, types, budget) for d in "0123456789"])


def build(city_key: str) -> None:
    """The output files from the cache: the same columns energov.py writes."""
    f = PORTAL / "cache" / city_key / "records.csv"
    rows = read_csv(f) if f.exists() else []
    rows.sort(key=lambda r: (r["applied"], r["record_key"]))
    for group in ("plans", "permits"):
        out = PORTAL / f"{city_key}_{group}.csv"
        part = [r for r in rows if r["module"] == group]
        write_csv(out, part)
        print(f"{group}: {len(part)} rows -> data/portal/{out.name}", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--city", required=True)
    p.add_argument("--start", help="first applied month, YYYY-MM")
    p.add_argument("--end", help="last applied month, YYYY-MM")
    p.add_argument("--kinds", nargs="+", default=["plans", "permits"], choices=["plans", "permits"])
    p.add_argument("--refresh", action="store_true", help="ignore the cache and re-request")
    p.add_argument("--max-records", type=int, default=100, help="most records to open in one run")
    p.add_argument("--test-sample", action="store_true",
                   help=f"small test on an inventory-only city that allows it (at most {TEST_SAMPLE_MAX} records)")
    p.add_argument("--parcels-from", type=Path, help="not available on eTRAKiT yet (see the docstring)")
    p.add_argument("--build-only", action="store_true", help="rebuild the CSVs from the cache; no requests")
    p.add_argument("--list-types", action="store_true", help="print the types and statuses found")
    a = p.parse_args()
    if a.parcels_from:
        sys.exit("No parcel mode on eTRAKiT: the permit search has no parcel field, and a parcel's "
                 "view on San Clemente's portal listed no permits (2026-12-13). The permit search "
                 "does take an address; an address mode is not built.")
    if a.build_only:
        build(a.city)
    elif a.start and a.end:
        run(a.city, a.start, a.end, a.refresh, a.max_records, a.test_sample, a.kinds)
    elif not a.list_types:
        p.error("give --start and --end")
    if a.list_types:
        from energov import list_types
        list_types(a.city, a.kinds)
