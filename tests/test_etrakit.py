"""etrakit.py parsing, privacy and caching, on made-up HTML shaped like an eTRAKiT page. No network.

Every name, phone number, address, parcel number and record number below is invented.
"""
import csv
import json

import pytest

import etrakit
from clean import norm_address, norm_apn
from energov import FIELDS
from extract import _hash

PII = ["Pat Example", "555-0100", "Test Owner", "1 TEST WAY", "123-456-78", "Remodel for Pat",
       "B26-0001", "B26-0002", "PLN26-001", "Example Project"]

PERMIT_LIST = """
<table id="ctl00_cplMain_rgSearchRslts_ctl00" class="rgMasterTable">
<thead><tr><th scope="col">Permit Number</th><th scope="col">Permit Type</th>
<th scope="col">Permit Sub Type</th><th scope="col">Address</th><th scope="col" style="display:none;">RECORDID</th></tr></thead>
<tbody>
<tr class="rgRow" id="ctl00_cplMain_rgSearchRslts_ctl00__0"><td>B26-0001</td><td><span>BLDG SFD</span></td>
<td><span>NEW</span></td><td><span>1 TEST WAY</span></td><td style="display:none;"><span>X1</span></td></tr>
<tr class="rgAltRow" id="ctl00_cplMain_rgSearchRslts_ctl00__1"><td>B26-0002</td><td><span>ELECTRICAL</span></td>
<td><span>RES</span></td><td><span>2 TEST WAY</span></td><td style="display:none;"><span>X2</span></td></tr>
</tbody></table>
<script>$create(Telerik.Web.UI.RadGrid, {"UniqueID":"ctl00$cplMain$rgSearchRslts","_clientKeyValues":{"0":{"PERMIT_NO":"B26-0001"},"1":{"PERMIT_NO":"B26-0002"}},"x":1});</script>
<span id="cplMain_lblMoreResults" class="x"> </span>
"""

PROJECT_LIST = """
<table id="ctl00_cplMain_rgSearchRslts_ctl00">
<thead><tr><th>Project Number</th><th>PROJECT_NAME</th><th>PROJECTTYPE</th><th>PROJECTSUBTYPE</th>
<th>Address</th><th>APPLIED</th><th>STATUS</th><th>RECORDID</th></tr>
<tr class="rgPager"><td><table><tr><td>pager</td></tr></table></td></tr></thead>
<tr class="rgRow" id="ctl00_cplMain_rgSearchRslts_ctl00__0"><td>PLN26-001</td><td>Example Project</td>
<td>ADMINISTRATIVE DEVELOPMENT PERMIT</td><td>NEW</td><td>1 TEST WAY</td><td>11/2/2026</td><td>UNDER REVIEW</td><td>X</td></tr>
</table>
<script>{"_clientKeyValues":{"0":{"PROJECT_NO":"PLN26-001"}},"y":2}</script>
"""


def permit_view(number="B26-0001", issued="3/19/2026"):
    return f"""
<span id="cplMain_lblPermitNo">{number}</span>
<div id="cplMain_RadPageViewPermitInfo">
<span id="cplMain_ctl07_lblPermitTypeLbl">Type:</span><span id="cplMain_ctl07_lblPermitType">BLDG SFD</span>
<span id="cplMain_ctl07_lblPermitSubtypeLbl">Subtype:</span><span id="cplMain_ctl07_lblPermitSubtype">NEW</span>
<span id="cplMain_ctl07_lblPermitDescLbl">Short Description:</span><span id="cplMain_ctl07_lblPermitDesc">Remodel for Pat Example, call 555-0100</span>
<span id="cplMain_ctl07_lblPermitStatusLbl">Status:</span><span id="cplMain_ctl07_lblPermitStatus">ISSUED</span>
<span id="cplMain_ctl07_lblPermitAppliedDateLbl">Applied Date:</span><span id="cplMain_ctl07_lblPermitAppliedDate">1/2/2026</span>
<span id="cplMain_ctl07_lblPermitApprovedDate">2/27/2026</span>
<span id="cplMain_ctl07_lblPermitIssuedDate">{issued}</span>
<span id="cplMain_ctl07_lblPermitFinaledDate"></span>
<span id="cplMain_ctl07_lblPermitExpirationDate">9/15/2026</span>
<span id="cplMain_ctl07_lblPermitNotes">Owner Test Owner says hello</span>
</div>
<div id="cplMain_RadPageViewSiteInfo">
<a id="cplMain_ctl08_hlSiteAddress" title="View on Map" onClick="Javascript:openBingMap(&#39;../MS_vMap.aspx?Group=permit&amp;ActivityNo={number}&#39;, 685,520); return false;">1 TEST WAY<img src='../im/open_a_map.png' alt='map' /></a>
<a title="Go to Parcel" class="applbl" href="parcel.aspx?activityNo=CRW:00000001">123-456-78</a>
</div>
<table id="ctl00_cplMain_ctl08_rgContactInfo_ctl00"><tr><td>Pat Example</td><td>555-0100</td></tr></table>
"""


PROJECT_VIEW = """
<span id="cplMain_lblActivityNo">PLN26-001</span>
<span id="cplMain_ctl06_lblProjectDesc">Example Project for Pat Example</span>
<span id="cplMain_ctl06_lblProjectType">ADMINISTRATIVE DEVELOPMENT PERMIT</span>
<span id="cplMain_ctl06_lblProjectsubtype">NEW</span>
<span id="cplMain_ctl06_lblProjectPlanner">Test Planner</span>
<span id="cplMain_ctl06_lblProjectstatus">APPROVED</span>
<span id="cplMain_ctl06_lblProjectAppliedDate">11/2/2026</span>
<span id="cplMain_ctl06_lblProjectApprovedDate">12/1/2026</span>
<span id="cplMain_ctl06_lblProjectClosedDate"></span>
<span id="cplMain_ctl06_lblProjectExpiredDate"></span>
<a id="cplMain_ctl07_hlSiteAddress" onClick="openBingMap(&#39;../MS_vMap.aspx?Group=project&amp;ActivityNo=PLN26-001&#39;)">1 TEST WAY</a>
<a title="Go to Parcel" href="parcel.aspx?activityNo=CRW:1">123-456-78</a>
"""


def test_permit_list_keeps_number_type_subtype_only():
    rows = etrakit.parse_list(PERMIT_LIST, "permits")
    assert rows == [
        {"index": 0, "number": "B26-0001", "type": "BLDG SFD", "subtype": "NEW"},
        {"index": 1, "number": "B26-0002", "type": "ELECTRICAL", "subtype": "RES"},
    ]
    assert "TEST WAY" not in str(rows)  # the address column is never read


def test_project_list_reads_applied_and_status_not_name():
    (row,) = etrakit.parse_list(PROJECT_LIST, "plans")
    assert row["applied"] == "2026-11-02" and row["status"] == "UNDER REVIEW"
    assert row["type"] == "ADMINISTRATIVE DEVELOPMENT PERMIT"
    assert "Example Project" not in str(row) and "TEST WAY" not in str(row)


def test_permit_view_dates_blank_when_missing():
    d = etrakit.parse_detail(permit_view(), "permits")
    assert (d["applied"], d["approved"], d["issued"], d["finaled"], d["expires"]) == \
        ("2026-01-02", "2026-02-27", "2026-03-19", "", "2026-09-15")
    assert d["activity_no"] == "B26-0001"
    assert "Pat" not in str(d) and "555" not in str(d) and "Owner" not in str(d)


def test_permit_row_columns_and_hashes():
    row = etrakit.to_row("B26-0001", etrakit.parse_detail(permit_view(), "permits"), "permits")
    assert list(row) == FIELDS
    assert row["apn_key"] == _hash(norm_apn("123-456-78"), digits_only=True)  # as energov.py
    assert row["addr_key"] == _hash(norm_address("1 TEST WAY"), digits_only=False)
    assert row["completed"] == ""  # the permit's Approved Date has no column: not kept
    assert row["issued"] == "2026-03-19" and row["apply_month"] == "2026-01"
    assert not any(p in str(row) for p in PII)


def test_plan_row_completed_is_approved_date():
    row = etrakit.to_row("PLN26-001", etrakit.parse_detail(PROJECT_VIEW, "plans"), "plans")
    assert row["completed"] == "2026-12-01" and row["issued"] == "" and row["finaled"] == ""
    assert row["case_type"] == "ADMINISTRATIVE DEVELOPMENT PERMIT" and row["status"] == "APPROVED"
    assert not any(p in str(row) for p in PII) and "Test Planner" not in str(row)


def test_block_and_captcha_detection():
    assert etrakit.blocked('<script src="https://www.google.com/recaptcha/api.js"></script>'
                           '<div id="cplMain_UpdatePanelreCAPTCHA"> </div>') == ""
    assert etrakit.blocked('<div class="g-recaptcha" data-sitekey="abc"></div>')


def test_type_filter():
    assert etrakit.wanted({"type": "BLDG SFD", "subtype": "NEW"}, None)
    assert etrakit.wanted({"type": "BLDG SFD", "subtype": "NEW"}, ["BLDG SFD / NEW"])
    assert etrakit.wanted({"type": "BLDG SFD", "subtype": "NEW"}, ["BLDG SFD"])
    assert not etrakit.wanted({"type": "ELECTRICAL", "subtype": "RES"}, ["BLDG SFD"])


def test_password_field_never_posted():
    f = etrakit.form_fields('<input name="a" type="hidden" value="1" />'
                            '<input name="pw" type="password" value="x" />')
    assert f == {"a": "1"}


# ------------------------------------------------------------ a whole run, with a fake portal

class FakePortal:
    """Stands in for etrakit.ETrakit: two permits and one project, counted requests."""
    def __init__(self, city):
        self.requests = 0

    def search(self, group, field, oper, value):
        self.requests += 2  # the form, then the search
        page = PERMIT_LIST if group == "permits" else PROJECT_LIST
        yield page, etrakit.parse_list(page, group)

    def open_row(self, group, list_page, row):
        self.requests += 1
        page = permit_view(row["number"]) if group == "permits" else PROJECT_VIEW
        return etrakit.parse_detail(page, group)


@pytest.fixture
def portal(tmp_path, monkeypatch):
    city = {"name": "Testville", "platform": "etrakit", "base_url": "https://example.test/etrakit",
            "inventory_only": True, "test_sample_allowed": True, "etrakit_permit_prefixes": ["B"]}
    (tmp_path / "cities.json").write_text(json.dumps({"_readme": "", "testville": city}))
    monkeypatch.setattr(etrakit, "PORTAL", tmp_path)
    monkeypatch.setattr(etrakit, "ETrakit", FakePortal)
    return tmp_path


def test_inventory_only_refused_without_test_sample(portal):
    with pytest.raises(SystemExit):
        etrakit.run("testville", "2025-11", "2025-11", False, 5, test_sample=False)
    with pytest.raises(SystemExit):  # a test sample is small
        etrakit.run("testville", "2025-11", "2025-11", False, 50, test_sample=True)


def test_output_and_cache_hold_only_allowed_columns(portal):
    etrakit.run("testville", "2025-11", "2025-11", False, 5, test_sample=True)
    files = [portal / "cache" / "testville" / "records.csv",
             portal / "testville_permits.csv", portal / "testville_plans.csv"]
    for f in files:
        text = f.read_text(encoding="utf-8")
        with open(f, newline="", encoding="utf-8") as fh:
            assert csv.DictReader(fh).fieldnames == FIELDS
        assert not any(p in text for p in PII), f.name
    with open(files[1], newline="", encoding="utf-8") as fh:
        assert len(list(csv.DictReader(fh))) == 2
    # Only the done list sits beside records.csv, and it holds unit names, not record numbers.
    assert sorted(p.name for p in (portal / "cache" / "testville").iterdir()) == ["done.txt", "records.csv"]


def test_rerun_requests_nothing(portal, capsys):
    # The project listed is applied in 2026-11; ask for 2025 so its month closes, and 2025's
    # permit numbers ("B25-") so the year closes too.
    etrakit.run("testville", "2025-11", "2025-11", False, 5, test_sample=True)
    done = (portal / "cache" / "testville" / "done.txt").read_text().split()
    assert done == ["permits:B25", "plans:2025-11"]
    capsys.readouterr()
    etrakit.run("testville", "2025-11", "2025-11", False, 5, test_sample=True)
    assert "0 requests sent" in capsys.readouterr().out


def test_max_records_stops_and_resumes(portal, capsys):
    etrakit.run("testville", "2025-11", "2025-11", False, 1, test_sample=True, kinds=("permits",))
    assert "Stopped at --max-records 1" in capsys.readouterr().out
    etrakit.run("testville", "2025-11", "2025-11", False, 1, test_sample=True, kinds=("permits",))
    etrakit.run("testville", "2025-11", "2025-11", False, 1, test_sample=True, kinds=("permits",))
    with open(portal / "testville_permits.csv", newline="", encoding="utf-8") as fh:
        assert len(list(csv.DictReader(fh))) == 2


PAGER = ('<input type="submit" name="ctl00$cplMain$rgSearchRslts$ctl00$ctl03$ctl01$btnPagePrev" value="" '
         'disabled="disabled" class="aspNetDisabled PagerButton PrevPage" />'
         '<input type="submit" name="ctl00$cplMain$rgSearchRslts$ctl00$ctl03$ctl01$btnPageNext" value="" '
         'onclick="changePage(&#39;next&#39;); return false;" class="PagerButton NextPage" />')


def test_next_page_button():
    assert etrakit.next_button(PAGER) == "ctl00$cplMain$rgSearchRslts$ctl00$ctl03$ctl01$btnPageNext"
    last = PAGER.replace('value="" onclick', 'value="" disabled="disabled" onclick')
    assert etrakit.next_button(last) == ""
    assert etrakit.next_button(PERMIT_LIST) == ""


# ------------------------------------------------------------ a fake eTRAKiT server (form state)
#
# It answers the same postbacks the real portal does, keeping its "view state" in a hidden
# field, and copies two behaviours seen on San Clemente's portal on 2026-12-14:
#   1. A record with no site address, opened from the PREVIOUS record's view, shows the previous
#      record's address and map link (the view state carries them over). Opened from a list
#      page, it shows none. Its own number label (lblActivityNo) is always right.
#   2. Any search lists at most CAP rows, in no date order, with the note "Your search returned
#      CAP of N total records."; 20 rows a page; a "next page" submit button.
#   3. A search posted from a results page keeps that page's number (the grid's page index);
#      a fresh load of the form starts at page 1 and offers the session's last field's operators.
# Every number, date and address below is invented.

PAGE_SIZE = 20
NEXT = "ctl00$cplMain$rgSearchRslts$ctl00$ctl03$ctl01$btnPageNext"


def _rec(number, typ, applied, address):
    return {"number": number, "type": typ, "applied": applied, "address": address}


class FakeServer:
    def __init__(self, plans=(), permits=(), cap=1000):
        self.data = {"project": list(plans), "permit": list(permits)}
        self.cap, self.requests, self.searches, self.field_changes = cap, 0, [], 0
        self.session_field = {"project": "", "permit": ""}  # the session remembers the field

    # -- what the client sees
    def __call__(self, url, fields=None):
        self.requests += 1
        kind = "project" if url.endswith("project.aspx") else "permit"
        if fields is None:
            field = self.session_field[kind]
            return (f'<input type="hidden" name="__VIEWSTATE" value="list|{field}|||0|" />'
                    + self.form(kind, field))
        st = dict(zip(("view", "field", "oper", "value", "page", "carry"),
                      fields["__VIEWSTATE"].split("|")))
        if fields.get("__EVENTTARGET") == "ctl00$cplMain$btnSearch":
            # Like ASP.NET event validation: the operator must be one the posted page offered.
            assert fields["ctl00$cplMain$ddSearchOper"] in self.operators(st["field"]), "invalid postback"
            st.update(field=fields["ctl00$cplMain$ddSearchBy"], oper=fields["ctl00$cplMain$ddSearchOper"],
                      value=fields["ctl00$cplMain$txtSearchString"])  # the page index is kept
            self.session_field[kind] = st["field"]
            self.searches.append((st["oper"], st["value"]))
            return self.list_page(kind, st)
        if fields.get("__EVENTTARGET") == "ctl00$cplMain$ddSearchBy":  # field changed: its operators
            self.field_changes += 1
            field = fields["ctl00$cplMain$ddSearchBy"]
            self.session_field[kind] = field
            return (f'<input type="hidden" name="__VIEWSTATE" value="list|{field}|||0|" />'
                    + self.form(kind, field))
        if NEXT in fields:
            st["page"] = str(int(st["page"]) + 1)
            return self.list_page(kind, st)
        if fields.get("__EVENTTARGET") == etrakit.GRID:
            i = int(fields["__EVENTARGUMENT"].split(";")[1])
            rec = self.results(kind, st)[0][int(st["page"]) * PAGE_SIZE + i]
            return self.view_page(kind, st, rec)
        raise AssertionError("unexpected postback")

    def results(self, kind, st):
        rows = self.data[kind]
        if st["oper"] == "AT LEAST":
            m, d, y = map(int, st["value"].split("/"))
            rows = [r for r in rows if r["applied"] >= f"{y}-{m:02d}-{d:02d}"]
        elif st["oper"] == "CONTAINS":
            rows = [r for r in rows if st["value"] in r["number"]]
        elif st["oper"] == "BEGINS WITH":
            rows = [r for r in rows if r["number"].startswith(st["value"])]
        rows = sorted(rows, key=lambda r: r["number"][::-1])  # no date order
        return rows[:self.cap], len(rows)

    # -- pages
    def _state(self, st):
        return "|".join(st.get(k, "") for k in ("view", "field", "oper", "value", "page", "carry"))

    @staticmethod
    def operators(field):
        """A results page offers only its own field's operators; the fresh form offers all."""
        if field.endswith("APPLIED"):
            return ("EQUALS", "AT LEAST", "AT MOST")
        return ("BEGINS WITH", "CONTAINS", "EQUALS", "AT LEAST", "AT MOST")

    def form(self, kind, field=""):  # the search form, on every page as on the portal
        opts = "".join(f'<option value="{o}">{o}</option>' for o in
                       ("Project_Main.PROJECT_NO", "Project_Main.APPLIED", "Permit_Main.PERMIT_NO"))
        ops = "".join(f'<option value="{o}">{o}</option>' for o in
                      self.operators(field))
        return (f'<select name="ctl00$cplMain$ddSearchBy">{opts}</select>'
                f'<select name="ctl00$cplMain$ddSearchOper">{ops}</select>')

    def grid(self, kind, st):
        rows, total = self.results(kind, st)
        page = int(st["page"])
        shown = rows[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]
        key = "PROJECT_NO" if kind == "project" else "PERMIT_NO"
        # The list shows the applied date as m/d/yyyy.
        trs = "".join(f'<tr id="ctl00_cplMain_rgSearchRslts_ctl00__{i}"><td>{r["number"]}</td><td>{r["type"]}</td>'
                      f'<td>{int(r["applied"][5:7])}/{int(r["applied"][8:])}/{r["applied"][:4]}</td></tr>'
                      for i, r in enumerate(shown))
        keys = json.dumps({str(i): {key: r["number"]} for i, r in enumerate(shown)})
        last = (page + 1) * PAGE_SIZE >= len(rows)
        note = f"Your search returned {len(rows):,} of {total:,} total records." if total > len(rows) \
            else f"Your search returned {total:,} total record(s)."
        heads = "<th>Number</th><th>PROJECTTYPE</th><th>APPLIED</th>" if kind == "project" \
            else "<th>Permit Number</th><th>Permit Type</th><th>Other</th>"
        return (f'<table id="ctl00_cplMain_rgSearchRslts_ctl00"><thead><tr>{heads}</tr></thead>{trs}</table>'
                f'<script>{{"_clientKeyValues":{keys},"z":0}}</script>'
                f'<input type="submit" name="{NEXT}" value="" {"disabled=\"disabled\" " if last else ""}/>'
                f'<span id="cplMain_lblMoreResults">{note}</span>')

    def list_page(self, kind, st):
        st = {**st, "view": "list"}
        return (f'<input type="hidden" name="__VIEWSTATE" value="{self._state(st)}" />'
                + self.form(kind, st["field"]) + self.grid(kind, st))

    def view_page(self, kind, st, rec):
        carry = st.get("carry", "") if st["view"] == "view" else ""
        if rec["address"]:
            carry = f'{rec["number"]}~{rec["address"]}'
        shown_no, shown_addr = carry.split("~") if carry else ("", "")
        st = {**st, "view": "view", "carry": carry}
        lbl = "Project" if kind == "project" else "Permit"
        t, a, s = ("lblProjectType", "lblProjectAppliedDate", "lblProjectstatus") if kind == "project" \
            else ("lblPermitType", "lblPermitAppliedDate", "lblPermitStatus")
        y, m, d = rec["applied"].split("-")
        link = (f'<a id="cplMain_ctl08_hlSiteAddress" title="View on Map" onClick="openBingMap(&#39;'
                f'../MS_vMap.aspx?Group={lbl}&amp;ActivityNo={shown_no}&#39;)">{shown_addr}</a>'
                if shown_no else '<a id="cplMain_ctl08_hlSiteAddress" title="View on Map"></a>')
        parcel = '<a title="Go to Parcel" href="parcel.aspx">000-000-00</a>' if rec["address"] else ""
        return (f'<input type="hidden" name="__VIEWSTATE" value="{self._state(st)}" />'
                f'<span id="cplMain_{"lblActivityNo" if kind == "project" else "lblPermitNo"}">{rec["number"]}</span>'
                f'<span id="cplMain_ctl07_{t}">{rec["type"]}</span>'
                f'<span id="cplMain_ctl07_{s}">APPROVED</span>'
                f'<span id="cplMain_ctl07_{a}">{int(m)}/{int(d)}/{y}</span>'
                f'{link}{parcel}' + self.grid(kind, st))


REAL_CLIENT = etrakit.ETrakit


def fake_client(server):
    client = REAL_CLIENT.__new__(REAL_CLIENT)
    client.base, client.delay, client.requests, client.last_list = "https://example.test/etrakit", 0, 0, {}
    client._call = server
    return client


def _plans(n, yy="26", every_third_no_address=True, typ="ADMINISTRATIVE DEVELOPMENT PERMIT", letters="TST"):
    return [_rec(f"{letters}{yy}-{k:03d}", typ, f"20{yy}-{1 + k % 12:02d}-{1 + k % 27:02d}",
                 "" if every_third_no_address and k % 3 == 2 else f"{k} TEST WAY")
            for k in range(n)]


def test_view_state_carries_previous_address_over():
    """Reproduces the 2026-12-14 stop: a record with no address, clicked from the previous
    record's view, shows the previous record's map link and address."""
    server = FakeServer(plans=_plans(3))
    c = fake_client(server)
    gen = c.search("plans", "Project_Main.APPLIED", "AT LEAST", "1/1/2026")
    page, rows = next(gen)
    byno = {r["number"]: r for r in rows}
    with_addr, without = byno["TST26-001"], byno["TST26-002"]
    url = "https://example.test/etrakit/Search/project.aspx"
    f = {**etrakit.form_fields(page), "__EVENTTARGET": etrakit.GRID,
         "__EVENTARGUMENT": f"RowClick;{with_addr['index']}"}
    view = server(url, f)
    f = {**etrakit.form_fields(view), "__EVENTTARGET": etrakit.GRID,
         "__EVENTARGUMENT": f"RowClick;{without['index']}"}
    d = etrakit.parse_detail(server(url, f), "plans")
    assert d["map_no"] == "TST26-001"  # stale: the old check stopped here ("not the row clicked")
    assert d["activity_no"] == "TST26-002"  # the record's own label is right
    assert d["address"] == "" and d["apn"] == ""  # the stale address is never kept
    etrakit.check_opened(d, without)  # and the row check passes on the label


def test_check_opened_stops_on_wrong_record_and_reads_cut_type_names():
    row = {"number": "TST26-002", "type": "ADMINISTRATIVE DEVELOPMENT PER...", "applied": "2026-03-03"}
    with pytest.raises(SystemExit):
        etrakit.check_opened({"activity_no": "TST26-001", "map_no": "", "type": "", "applied": ""}, row)
    # No number on the view at all: the cut list type matches the full one, and the date.
    etrakit.check_opened({"activity_no": "", "map_no": "", "type": "ADMINISTRATIVE DEVELOPMENT PERMIT",
                          "applied": "2026-03-03"}, row)
    with pytest.raises(SystemExit):
        etrakit.check_opened({"activity_no": "", "map_no": "", "type": "ADMINISTRATIVE DEVELOPMENT PERMIT",
                              "applied": "2026-03-04"}, row)


def test_capped_total():
    assert etrakit.capped_total("Your search returned 1,000 of 2,114 total records. Please refine") == 2114
    assert etrakit.capped_total("Your search returned 1,000 of 1,000 total records.") == 0
    assert etrakit.capped_total("") == 0


@pytest.fixture
def served(tmp_path, monkeypatch):
    city = {"name": "Testville", "platform": "etrakit", "base_url": "https://example.test/etrakit",
            "etrakit_permit_prefixes": ["B"],
            "etrakit_plans_types": ["ADMINISTRATIVE DEVELOPMENT PERMIT"],
            "etrakit_permits_types": ["BLDG SFD"]}
    (tmp_path / "cities.json").write_text(json.dumps({"testville": city}))
    monkeypatch.setattr(etrakit, "PORTAL", tmp_path)
    holder = {}

    def make(server):
        holder["server"] = server
        monkeypatch.setattr(etrakit, "ETrakit", lambda city: fake_client(server))
        return server
    return make


def _cached(tmp_path):
    with open(tmp_path / "cache" / "testville" / "records.csv", newline="", encoding="utf-8") as fh:
        return {r["record_key"]: r for r in csv.DictReader(fh)}


def test_run_crosses_pages_and_keeps_each_records_own_address(served, tmp_path):
    """45 cases over 3 results pages; every third has no address. All open, each with its own
    address hash or none, never the previous record's."""
    plans = _plans(45)
    server = served(FakeServer(plans=plans))
    etrakit.run("testville", "2026-01", "2026-12", False, 100, False, kinds=("plans",))
    rows = _cached(tmp_path)
    assert len(rows) == 45
    for r in plans:
        got = rows[etrakit.record_key(r["number"])]
        assert got["addr_key"] == _hash(norm_address(r["address"]), digits_only=False)
        assert got["applied"] == r["applied"]
    assert server.requests == 1 + 1 + 2 + 45  # form, search, 2 more pages, 45 clicks


def test_capped_date_search_falls_back_to_number_years(served, tmp_path, capsys):
    """The date search is cut short at 30 rows, so the run searches numbers by year: '25-' and
    '26-' (35 rows, cut short too, so '26-0', then '26-00' to '26-03'), then '24-', because one
    case applied in January 2025 carries a 2024 number. Every wanted case is opened."""
    plans = (_plans(35, "26") + _plans(12, "25", typ="SIGN", letters="SG") + _plans(5, "25")
             + [_rec("TST24-099", "ADMINISTRATIVE DEVELOPMENT PERMIT", "2025-01-05", "9 TEST WAY"),
                _rec("TST24-001", "ADMINISTRATIVE DEVELOPMENT PERMIT", "2024-06-01", "1 TEST WAY")])
    server = served(FakeServer(plans=plans, cap=30))
    etrakit.run("testville", "2025-01", "2026-12", False, 500, False, kinds=("plans",))
    rows = _cached(tmp_path)
    want = [r for r in plans if r["type"] != "SIGN" and r["applied"] >= "2025-01-01"]
    assert {etrakit.record_key(r["number"]) for r in want} == set(rows)
    out = capsys.readouterr().out
    assert "the portal's total: 53" in out and "COVERAGE INCOMPLETE" not in out
    assert server.searches[0] == ("AT LEAST", "1/1/2025")
    assert ("CONTAINS", "24-") in server.searches and ("CONTAINS", "23-") not in server.searches
    assert ("CONTAINS", "26-03") in server.searches
    assert server.field_changes == 1  # once, from the date field to the number field
    done = (tmp_path / "cache" / "testville" / "done.txt").read_text().split()
    assert "plans:2025-01" in done


def test_permit_prefix_cut_short_is_split_before_any_click(served, tmp_path):
    permits = [_rec(f"B26-{k:04d}", "BLDG SFD" if k % 2 else "ELECTRICAL", "2026-02-03",
                    "" if k % 5 == 4 else f"{k} TEST WAY") for k in range(45)]
    server = served(FakeServer(permits=permits, cap=30))
    etrakit.run("testville", "2026-01", "2026-12", False, 500, False, kinds=("permits",))
    rows = _cached(tmp_path)
    assert len(rows) == 22  # every BLDG SFD, across 'B26-00' to 'B26-004'
    assert server.searches[:2] == [("BEGINS WITH", "B26-"), ("BEGINS WITH", "B26-0")]
    for r in permits:
        if r["type"] == "BLDG SFD":
            got = rows[etrakit.record_key(r["number"])]
            assert got["addr_key"] == _hash(norm_address(r["address"]), digits_only=False)


def test_new_search_starts_on_page_one(served, tmp_path):
    """Two number searches in a row, the first over three pages: the second must list all its
    rows from page 1 (on 2026-12-14 it opened on the first search's last page number)."""
    plans = _plans(45, "26") + _plans(45, "25")
    served(FakeServer(plans=plans, cap=50))
    etrakit.run("testville", "2025-01", "2026-12", False, 500, False, kinds=("plans",))
    assert len(_cached(tmp_path)) == 90


def test_first_page_check_stops_on_a_later_page():
    server = FakeServer(plans=_plans(45, "26"))
    st = {"view": "list", "field": "Project_Main.PROJECT_NO", "oper": "CONTAINS", "value": "26-", "page": "2"}
    with pytest.raises(SystemExit, match="not page 1"):
        etrakit.check_first_page(server.list_page("project", st), "plans")
    etrakit.check_first_page(server.list_page("project", {**st, "page": "0"}), "plans")
