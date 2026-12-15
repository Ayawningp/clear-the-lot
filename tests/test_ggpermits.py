"""ggpermits.py on invented pages in the shape of Garden Grove's permit search (2026-12-14).
Every number, date, address and name below is invented."""

import csv
import json

import pytest

import ggpermits as gg
from accela import addr_search_key
from clean import norm_address
from extract import _hash


def results_page(rows, legacy=0):
    trs = "".join(f'<tr>\n<th class="nowrap" scope="row">\n<a href="/buildingpermit/projects/x">{n}</a>\n</th>\n'
                  f'<td>2030-01-02 03:04:05 -0800</td>\n<td>{s}</td>\n<td>{t}</td>\n<td>BUILD A THING FOR JANE DOE</td>\n</tr>\n'
                  for n, s, t in rows)
    old = "".join("<tr><td>X1</td><td>1/1/1999</td><td>Finaled</td><td>OLD</td><td>$1</td></tr>" for _ in range(legacy))
    return ('<input type="text" name="search" placeholder="Address or Permit#" />'
            '<table><caption>New system results</caption><thead><tr><th>permit number</th><th>date</th>'
            f'<th>status</th><th>work type</th><th>work description</th></tr></thead><tbody>{trs}</tbody></table>'
            '<table><caption>Search results</caption><thead><tr><th>permit number</th><th>issued</th>'
            f'<th>status</th><th>work description</th><th>fees</th></tr></thead><tbody>{old}</tbody></table>')


def view_page(number, address, typ="ADU: New Detached", created="2030-11-12 03:37:53 -0800",
              issued="03/25/2031", status="Finaled"):
    return ('<input type="text" name="search" value="x" placeholder="Address or Permit#" />'
            f'<p>\n<label>Project</label>\nA-000001\n<br>\nPermit#\n{number}\n</p>'
            f'<p>\n<label>address:</label>\n{address}\n<br>\n</p>'
            f'<p>\n<label>status:</label>\n{status}\n</p>'
            f'<p>\n<label>created on:</label>\n{created}\n</p>'
            f'<p>\n<label>issued on:</label>\n{issued}\n</p>'
            '<p>\n<label>expiration:</label>\n05/19/2032\n</p>'
            '<p>\n<label>contractor:</label>\nACME BUILDERS LLC\n<br>\n</p>'
            f'<p>\n<label>work type:</label>\n{typ}\n</p>'
            '<p>\n<label>work description</label>\nBUILD A THING FOR JANE DOE\n</p>'
            '<h3>inspections:</h3><table><tr><th>date</th><th>status</th><th>requested inspection</th>'
            '<th>assigned to</th><th>inspector phone</th></tr><tr><td>1/1/2031</td><td>Pass</td>'
            '<td>Final</td><td>JOHN ROE</td><td>(000) 000-0000</td></tr></table>')


def test_parse_view_reads_labels_only():
    d = gg.parse_view(view_page("2031-00007", "1 TEST WAY"))
    assert d == {"number": "2031-00007", "project": "A-000001", "status": "Finaled", "applied": "2030-11-12",
                 "issued": "2031-03-25", "expires": "2032-05-19", "type": "ADU: New Detached",
                 "address": "1 TEST WAY"}
    assert gg.is_view(view_page("2031-00007", "1 TEST WAY"))


def test_parse_results_new_system_rows_and_legacy_count():
    rows, legacy = gg.parse_results(results_page([("2031-00001", "Issued", "ADU: Conversion"),
                                                  ("2031-00002", "Finaled", "")], legacy=2))
    assert rows == [{"number": "2031-00001", "status": "Issued", "type": "ADU: Conversion"},
                    {"number": "2031-00002", "status": "Finaled", "type": ""}]
    assert legacy == 2
    assert not gg.is_view(results_page([]))


def test_row_holds_no_names_descriptions_or_numbers():
    row = gg.to_row(gg.parse_view(view_page("2031-00007", "1 TEST WAY")))
    assert set(row) == set(gg.FIELDS)
    text = json.dumps(row)
    for secret in ("2031-00007", "TEST WAY", "ACME", "JANE", "JOHN", "000-0000", "A-000001"):
        assert secret not in text
    assert (row["case_type"], row["work_class"]) == ("ADU", "New Detached")
    assert row["addr_key"] == _hash(norm_address("1 TEST WAY"), digits_only=False)


class FakeSite:
    def __init__(self, by_address, views):
        self.by_address, self.views, self.terms = by_address, views, []

    def __call__(self, client, term):
        self.terms.append(term)
        client.requests += 1
        if term in self.views:
            return self.views[term]
        return self.by_address.get(term, results_page([]))


@pytest.fixture
def setup(tmp_path, monkeypatch):
    portal, raw = tmp_path / "portal", tmp_path / "raw"
    portal.mkdir(), raw.mkdir()
    city = {"name": "Testville", "platform": "ggcity", "base_url": "https://example.test/buildingpermit",
            "housing_permit_types": ["ADU", "SFD"]}
    (portal / "cities.json").write_text(json.dumps({"testville": city}))
    with open(raw / "testville_tablea2.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["YEAR", "STREET_ADDRESS", "UNIT_CAT", "BP_ISSUE_DT1"])
        w.writeheader()
        w.writerows([{"YEAR": "2031", "STREET_ADDRESS": "1 TEST WAY", "UNIT_CAT": "ADU", "BP_ISSUE_DT1": "2031-03-25"},
                     {"YEAR": "2031", "STREET_ADDRESS": "2 TEST WAY", "UNIT_CAT": "SFD", "BP_ISSUE_DT1": "2031-04-01"},
                     {"YEAR": "2031", "STREET_ADDRESS": "3 TEST WAY", "UNIT_CAT": "ADU", "BP_ISSUE_DT1": "2031-05-01"},
                     {"YEAR": "2019", "STREET_ADDRESS": "4 TEST WAY", "UNIT_CAT": "ADU", "BP_ISSUE_DT1": "2019-05-01"},
                     {"YEAR": "2031", "STREET_ADDRESS": "5 TEST WAY", "UNIT_CAT": "ADU", "BP_ISSUE_DT1": ""}])
    monkeypatch.setattr(gg, "PORTAL", portal)
    monkeypatch.setattr(gg, "RAW", raw)
    monkeypatch.setattr(gg.GGPermits, "check_robots", lambda self: setattr(self, "requests", 1))
    site = FakeSite(
        by_address={"1 TEST WAY": results_page([("2031-00001", "Finaled", "ADU: New Detached"),
                                                ("2031-00002", "Finaled", "Revision"),
                                                ("2031-00003", "Canceled", "New Water Meter")]),
                    "3 TEST WAY": results_page([], legacy=1)},
        views={"2031-00001": view_page("2031-00001", "1 TEST WAY"),
               "2 TEST WAY": view_page("2031-00009", "2 TEST WAY", typ="SFD: New", issued="04/01/2031")})
    monkeypatch.setattr(gg.GGPermits, "search", lambda self, term: site(self, term))
    return portal, site


def test_run_opens_wanted_permits_and_writes_hashes(setup, capsys):
    portal, site = setup
    gg.run("testville", 2023, 100, 100)
    # 1 TEST WAY: list, then open its ADU; 2 TEST WAY: one match shows the view itself (no
    # second request); 3 TEST WAY: older records only. 4 (2019) and 5 (no permit date) skipped.
    assert sorted(site.terms) == ["1 TEST WAY", "2 TEST WAY", "2031-00001", "3 TEST WAY"]
    assert site.terms.index("2031-00001") == site.terms.index("1 TEST WAY") + 1
    with open(portal / "testville_permits.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert sorted(r["case_type"] for r in rows) == ["ADU", "SFD"]
    hits = (portal / "cache" / "testville" / "address_hits.csv").read_text()
    assert addr_search_key("1 TEST WAY") in hits and addr_search_key("2 TEST WAY") in hits
    on_disk = "".join(p.read_text() for p in (portal / "cache" / "testville").iterdir()) \
        + (portal / "testville_permits.csv").read_text()
    for secret in ("TEST WAY", "2031-0000", "JANE", "ACME"):
        assert secret not in on_disk
    assert "1 only older records" in capsys.readouterr().out.replace("(", "")


def test_rerun_sends_only_robots(setup):
    portal, site = setup
    gg.run("testville", 2023, 100, 100)
    site.terms.clear()
    gg.run("testville", 2023, 100, 100)
    assert site.terms == []


def test_list_types_opens_nothing(setup, capsys):
    portal, site = setup
    gg.run("testville", 2023, 100, 100, list_types=True)
    assert "2031-00001" not in site.terms
    out = capsys.readouterr().out
    assert "ADU: New Detached" in out and "New Water Meter" in out


def test_view_of_another_permit_stops(setup, monkeypatch):
    portal, site = setup
    site.views["2031-00001"] = view_page("2031-99999", "1 TEST WAY")
    with pytest.raises(SystemExit, match="not the permit searched"):
        gg.run("testville", 2023, 100, 100)


def test_inventory_only_and_other_platforms_refused(setup):
    portal, _ = setup
    (portal / "cities.json").write_text(json.dumps({"testville": {"name": "T", "platform": "ggcity",
                                                                  "inventory_only": True}}))
    with pytest.raises(SystemExit, match="inventory only"):
        gg.load_city("testville")


def test_plan_check_record_not_found_is_skipped_not_fatal(setup, capsys):
    """An Approved ADU listed under a plan-check number ('PC...') is not found by the permit search:
    skipped and counted, never opened again, and the run goes on."""
    portal, site = setup
    site.by_address["3 TEST WAY"] = results_page([("PC2031-001", "Approved", "ADU: New Detached")])
    gg.run("testville", 2023, 100, 100)
    assert "PC2031-001" in site.terms
    assert "1 wanted records with no permit to open" in capsys.readouterr().out
    site.terms.clear()
    (portal / "cache" / "testville" / "addresses_done.txt").unlink()
    gg.run("testville", 2023, 100, 100)
    assert "PC2031-001" not in site.terms


def test_project_record_with_no_permit_number_is_skipped(setup, capsys):
    portal, site = setup
    site.by_address["3 TEST WAY"] = results_page([("A-000777", "Denied", "ADU: New Attached")])
    site.views["A-000777"] = view_page("", "3 TEST WAY", status="Denied").replace("A-000001", "A-000777")
    gg.run("testville", 2023, 100, 100)
    assert "1 wanted records with no permit to open" in capsys.readouterr().out


def test_project_page_of_another_project_stops(setup):
    portal, site = setup
    site.by_address["3 TEST WAY"] = results_page([("A-000777", "Denied", "ADU: New Attached")])
    site.views["A-000777"] = view_page("", "3 TEST WAY")  # names project A-000001
    with pytest.raises(SystemExit, match="not the permit searched"):
        gg.run("testville", 2023, 100, 100)


def test_blank_sample_opens_only_blank_types_at_unmatched_addresses(setup, capsys):
    portal, site = setup
    gg.run("testville", 2023, 100, 100)   # 1 and 2 TEST WAY match; 3 TEST WAY does not
    site.by_address["3 TEST WAY"] = results_page([("2031-00020", "Finaled", ""),
                                                  ("2031-00021", "Finaled", "Revision")])
    site.views["2031-00020"] = view_page("2031-00020", "3 TEST WAY", typ="", issued="05/01/2031")
    site.terms.clear()
    gg.blank_sample("testville", 10, 2023)
    assert site.terms == ["3 TEST WAY", "2031-00020"]   # matched addresses and typed rows untouched
    text = (portal / "cache" / "testville" / "blank_sample.csv").read_text()
    rows = list(csv.DictReader(text.splitlines()))
    assert [(r["on_apr_date"], r["same_address"], r["view_type"]) for r in rows] == [("yes", "yes", "")]
    for secret in ("TEST WAY", "2031-000", "JANE", "ACME"):
        assert secret not in text
    assert "issued on an APR permit date for the address: 1" in capsys.readouterr().out


def test_untyped_pull_counts_only_permits_on_the_apr_date(setup, capsys):
    portal, site = setup
    gg.run("testville", 2023, 100, 100)   # 3 TEST WAY matches nothing
    site.by_address["3 TEST WAY"] = results_page([("2031-00020", "Finaled", ""), ("2031-00022", "Finaled", ""),
                                                  ("2031-00021", "Finaled", "Revision")])
    site.views["2031-00020"] = view_page("2031-00020", "3 TEST WAY", typ="", issued="05/01/2031")
    site.views["2031-00022"] = view_page("2031-00022", "3 TEST WAY", typ="", issued="06/01/2031")
    site.terms.clear()
    gg.untyped_pull("testville", 2023)
    assert site.terms == ["3 TEST WAY", "2031-00020", "2031-00022"]
    with open(portal / "testville_permits_untyped.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert [(r["case_type"], r["work_class"], r["issued"]) for r in rows] == [("Untyped", "ADU", "2031-05-01")]
    assert "Untyped" not in (portal / "testville_permits.csv").read_text()   # kept apart
    site.terms.clear()
    gg.untyped_pull("testville", 2023)    # a rerun sends nothing new
    assert site.terms == []
    on_disk = "".join(p.read_text() for p in (portal / "cache" / "testville").iterdir())
    for secret in ("TEST WAY", "2031-000", "JANE", "ACME"):
        assert secret not in on_disk
