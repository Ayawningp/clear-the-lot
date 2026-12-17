"""irvine.py parsing and window splitting. Made-up pages; no network, no real records."""
import datetime as dt

import irvine

RESULTS = """<html><title>Search Results</title><b>Permit Search Results</b><table>
<tr><th>Permit#:</th><th>App. Date</th><th>Street Address</th><th>Type</th><th>Description</th><th>Map</th><th>Lot</th></tr>
<tr><td><a href="Default.asp?Build=PM.pmPermit.MainTab&amp;SetKey=X1">TEST-0001</a></td><td>01/05/2025</td>
<td>1 EXAMPLE WAY</td><td>Residential Accessory Dwelling Unit</td><td>made-up description</td><td>1</td><td>2</td></tr>
</table></html>"""

PERMIT = """<html><title>Permit</title><table>
<tr><td class="DataLabel">Type</td><td>Residential Accessory Dwelling Unit</td></tr>
<tr><td class="DataLabel">Status</td><td>Issued</td></tr>
<tr><td class="DataLabel">Applicant</td><td>MADE UP PERSON</td></tr>
<tr><td class="DataLabel">Owner</td><td>MADE UP OWNER</td></tr>
<tr><td class="DataLabel">Parcel Info</td><td>APN: <b>00011122</b> Map: <b>12-345 </b> Lot: <b>12</b></td></tr>
<tr><th>Applied</th><th>Approved</th><th>Issued</th><th>Final</th><th>Expires</th></tr>
<tr><td>01/05/2025</td><td>03/01/2025</td><td>03/10/2025</td><td></td><td>09/10/2025</td></tr>
</table></html>"""


def test_parse_results_and_permit_keep_only_our_fields():
    kind, rows = irvine.parse_results(RESULTS)
    assert kind == "rows" and len(rows) == 1
    assert rows[0]["applied"] == "2025-01-05" and rows[0]["link"].endswith("SetKey=X1")
    p = irvine.parse_permit(PERMIT)
    assert p == {"applied": "2025-01-05", "approved": "2025-03-01", "issued": "2025-03-10",
                 "finaled": "", "expires": "2025-09-10", "status": "Issued",
                 "type": "Residential Accessory Dwelling Unit", "apn": "00011122"}
    row = irvine.to_row(rows[0], p, "radu")
    assert set(row) == set(irvine.FIELDS)
    text = " ".join(row.values())
    for secret in ("MADE UP", "EXAMPLE", "TEST-0001", "00011122", "description"):
        assert secret not in text


def test_page_kinds_and_windows():
    assert irvine.parse_results("Your search returned no records, please change")[0] == "none"
    assert irvine.parse_results("<p>Invalid Search criteria.</p>")[0] == "invalid"
    assert irvine.parse_results("<title>Search</title> the form again")[0] == "broad"
    a, b = dt.date(2025, 1, 1), dt.date(2025, 1, 31)
    assert irvine.halves(a, b) == [(a, dt.date(2025, 1, 16)), (dt.date(2025, 1, 17), b)]
    assert irvine.months("2024-12", "2025-01") == [(dt.date(2024, 12, 1), dt.date(2024, 12, 31)), (a, b)]


def test_chunks_cover_the_month_without_gaps_or_overlap():
    import datetime as dt
    from irvine import chunks
    w = chunks(dt.date(2023, 2, 1), dt.date(2023, 2, 28), 7)
    assert w[0] == (dt.date(2023, 2, 1), dt.date(2023, 2, 7))
    assert w[-1] == (dt.date(2023, 2, 22), dt.date(2023, 2, 28))
    assert all(b + dt.timedelta(days=1) == c for (_, b), (c, _) in zip(w, w[1:]))
