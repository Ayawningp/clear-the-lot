"""Plan step 12: the parcel lookup in energov.py, with a fake portal. Made-up data. No network."""
import csv

import energov
from clean import norm_apn
from extract import _hash

A2 = ["YEAR", "APN", "BP_ISSUE_DT1"]


def write(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def test_apr_parcels_keeps_dashes_and_filters(tmp_path):
    src = tmp_path / "a2.csv"
    write(src, A2, [{"YEAR": "2019", "APN": "\xa0111-222-33", "BP_ISSUE_DT1": "2019-05-01"},
                    {"YEAR": "2019", "APN": "111-222-33", "BP_ISSUE_DT1": "2019-06-01"},  # same parcel
                    {"YEAR": "2017", "APN": "444-555-66", "BP_ISSUE_DT1": "2017-01-01"},  # too old
                    {"YEAR": "2020", "APN": "777-888-99", "BP_ISSUE_DT1": ""},            # no permit yet
                    {"YEAR": "2020", "APN": "000-000-00", "BP_ISSUE_DT1": "2020-01-01"}]) # no parcel
    got = energov.apr_parcels(src, 2018, all_rows=False)
    assert got == {_hash(norm_apn("111-222-33"), digits_only=True): "111-222-33"}
    assert len(energov.apr_parcels(src, 2018, all_rows=True)) == 2


class FakePortal:
    """Answers a parcel search with made-up records, 2 per page."""
    def __init__(self, records):
        self.records, self.requests, self.seen = records, 0, []

    def search(self, module, d_from, d_to, page, parcel=None):
        self.requests += 1
        self.seen.append((module, parcel, d_from))
        hits = [r for r in self.records if r["parcel"] == parcel and r["module"] == module]
        pages = (len(hits) + 1) // 2
        return {"TotalPages": pages, "EntityResults": [r["entity"] for r in hits[(page - 1) * 2:page * 2]]}


def entity(case_id, apn, applied):
    return {"CaseId": case_id, "CaseType": "New Home", "CaseWorkclass": "", "CaseStatus": "Issued",
            "ApplyDate": applied + "T00:00:00", "IssueDate": None, "FinalDate": None,
            "CompleteDate": None, "ExpireDate": None, "MainParcel": apn,
            "AddressDisplay": "1 MADE UP ST"}


def test_fetch_parcel_reads_every_page_without_a_date_filter():
    recs = [{"parcel": "111-222-33", "module": "permits", "entity": entity(f"C{i}", "111-222-33", f"201{i}-01-01")}
            for i in range(5)]
    fake = FakePortal(recs)
    rows = energov.fetch_parcel(fake, "permits", "111-222-33")
    assert len(rows) == 5 and fake.requests == 3                  # pages of 2: 2 + 2 + 1
    assert all(d is None for _, _, d in fake.seen)                 # no applied-date filter
    assert {r["apn_key"] for r in rows} == {_hash("11122233", digits_only=True)}
    assert "111-222-33" not in str(rows) and "C1" not in str(rows)  # only hashes are kept


def test_rebuild_merges_months_and_parcels_once(tmp_path, monkeypatch):
    monkeypatch.setattr(energov, "PORTAL", tmp_path)
    monkeypatch.setattr(energov, "ROOT", tmp_path)
    cache = tmp_path / "cache" / "testville"
    cache.mkdir(parents=True)
    a = energov.to_row(entity("A", "111-222-33", "2024-03-01"), "permits")
    b = energov.to_row(entity("B", "111-222-33", "2016-03-01"), "permits")
    energov.write_csv(cache / "permits_2024-03.csv", [a])
    energov.write_csv(cache / "permits_parcels.csv", [a, b])      # A found both ways
    energov.rebuild("testville", "permits")
    rows = energov.read_csv(tmp_path / "testville_permits.csv")
    assert [r["applied"] for r in rows] == ["2016-03-01", "2024-03-01"]


def test_every_oc_jurisdiction_is_in_the_inventory_and_inventory_entries_refuse_to_pull():
    """Plan step 11: one cities.json entry per APR jurisdiction; inventory-only entries stop the fetchers."""
    import json
    import pytest
    from energov import PORTAL, load_city
    data = json.loads((PORTAL / "cities.json").read_text(encoding="utf-8"))
    entries = {k: v for k, v in data.items() if not k.startswith("_")}
    assert len(entries) == 34
    for k, v in entries.items():
        assert v["platform"] in {"energov", "accela", "etrakit", "ggcity", "irvine", "citytech", "opengov", "other", "unknown"}
        if v.get("inventory_only"):
            with pytest.raises(SystemExit):
                load_city(k)
    assert load_city("laguna_beach")["platform"] == "energov"
