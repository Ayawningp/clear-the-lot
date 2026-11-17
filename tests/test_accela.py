"""accela.py parsing, on made-up HTML shaped like an Accela Citizen Access page. No network."""
import accela

# Made-up record. The staff name and comment are invented; the test checks they are dropped.
HISTORY = """<tr><td class='ACA_ALeft' width='770px' >Application Submittal</td></tr><tr><td>Marked as <span style="x">Accepted</span> on <span style="x">09/16/2026</span> by <span style="x">Test Clerk</span></td></tr><tr><td class='ACA_ALeft' width='770px' >Building Review</td></tr><tr><td>Marked as <span style="x">Revision Required</span> on <span style="x">10/07/2026</span> by <span style="x">TC</span></td></tr><tr><td><span class='ACA_Comments'>Comment:</span></td><td><span>Called Test Person 555-0100.<br>Second line about Test Person.</span></td></tr><tr><td>Marked as <span style="x">Approved</span> on <span style="x">11/05/2026</span> by <span style="x">TC</span></td></tr><tr><td class='ACA_ALeft' width='770px' >Permit Issuance</td></tr><tr><td>Marked as <span style="x">Issued</span> on <span style="x">11/12/2026</span> by <span style="x">Test Clerk</span></td></tr><tr><td class='ACA_ALeft' width='770px' >Inspections</td></tr><tr><td>Marked as <span style="x">TBD</span> on <span style="x">TBD</span> by <span style="x">TBD</span></td></tr>"""

LIST = """
<tr class="ACA_TabRow_Odd ACA_TabRow_Odd_FontSize"><td>
<span id="x_ctl02_lblUpdatedTime">09/16/2026</span>
<a id="x_ctl02_hlPermitNumber" href="/TEST/Cap/CapDetail.aspx?Module=Building&amp;capID1=A&amp;capID2=B&amp;capID3=C">
<span id="x_ctl02_lblPermitNumber1">T-1</span></a><input type="hidden" ID="RecordId" value="A-B-C" />
<span id="x_ctl02_lblType">Residential New Building</span>
<span id="x_ctl02_lblProjectName">Test Project</span>
<span id="x_ctl02_lblAddress">1 TEST ST TESTVILLE CA 90000</span>
<span id="x_ctl02_lblStatus">Issued</span></td></tr>
"""


def test_history_keeps_step_result_date_only():
    steps = accela.parse_steps(HISTORY)
    assert steps == [
        {"step": "Application Submittal", "result": "Accepted", "date": "2026-09-16"},
        {"step": "Building Review", "result": "Revision Required", "date": "2026-10-07"},
        {"step": "Building Review", "result": "Approved", "date": "2026-11-05"},
        {"step": "Permit Issuance", "result": "Issued", "date": "2026-11-12"},
    ]
    assert "Test" not in str(steps) and "555" not in str(steps)  # no staff name, no comment text


def test_first_and_last_matching_date():
    steps = accela.parse_steps(HISTORY)
    assert accela.first_date(steps, [["Permit Issuance", "Issued"]]) == "2026-11-12"
    assert accela.first_date(steps, [["", "Approved"]], last=True) == "2026-11-05"
    assert accela.first_date(steps, [["Permit Issuance", "Finaled"]]) == ""


def test_list_row():
    (row,) = accela.parse_list(LIST)
    assert row["opened"] == "2026-09-16"
    assert row["type"] == "Residential New Building"
    assert row["status"] == "Issued"
    assert row["detail"].endswith("capID1=A&capID2=B&capID3=C")
    assert "Test Project" not in str(row)  # project names can be a person's surname


def test_split_address_for_search_form():
    # Made-up addresses. The type word goes (the portal keeps it in a drop-down); a name
    # with no type word is kept whole; a direction goes to its own field.
    assert accela.split_address("12 Example Road") == ("12", "", "EXAMPLE")
    assert accela.split_address("345 Test Ridge") == ("345", "", "TEST RIDGE")
    assert accela.split_address("6 N. Sample Ave") == ("6", "N", "SAMPLE")
    assert accela.split_address("7 Via Prueba Drive") == ("7", "", "VIA PRUEBA")
    assert accela.split_address("PO Box 1") == ("", "", "")
    assert accela.split_address("") == ("", "", "")


SINGLE = """<span id="ctl00_PlaceHolderMain_lblPermitNumber">T-2</span>
<span id="ctl00_PlaceHolderMain_lblPermitType">Residential New Building</span>
<span id="ctl00_PlaceHolderMain_lblRecordStatus">Finaled</span>"""


def test_single_result_page():
    url = "https://example.test/TEST/Cap/CapDetail.aspx?Module=Building&capID1=A&capID2=B&capID3=C"
    row = accela.single_result(SINGLE, url)
    assert row["id"] == "A-B-C"  # same id a list row would give, so the cache key matches
    assert row["detail"] == "/TEST/Cap/CapDetail.aspx?Module=Building&capID1=A&capID2=B&capID3=C"
    assert row["type"] == "Residential New Building" and row["status"] == "Finaled"
    assert row["opened"] == ""  # the record page has no opened date
    assert "T-2" not in str(row)  # record numbers are never kept


def test_address_key_ignores_case_and_type_spelling():
    assert accela.addr_search_key("12 Example Road") == accela.addr_search_key("12 EXAMPLE RD")
