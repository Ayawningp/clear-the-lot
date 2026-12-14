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
        page = yield page, etrakit.parse_list(page, group)

    def open_row(self, group, state, row):
        self.requests += 1
        page = permit_view(row["number"]) if group == "permits" else PROJECT_VIEW
        return state, etrakit.parse_detail(page, group)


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
