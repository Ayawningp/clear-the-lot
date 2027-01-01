"""The public download carries only allow-listed columns, and permit rows only for cleared cities."""
import json
import re

import pandas as pd
import pytest

pytest.importorskip("eda_outliers", reason="eda_outliers.py is not on this branch yet")
import public_download as pdl  # noqa: E402

HASH = re.compile(r"\b(?:H[0-9A-F]{16}|[0-9a-f]{16}|\d{15,19})\b")
BANNED = ("apn", "addr", "site_key", "record_key", "permit_key", "parcel", "tracking", "permit_number",
          "name", "contact", "phone", "email", "description", "notes", "owner", "contractor")
LB = {"site_key": "s1", "addr_key": "H0123456789ABCDEF", "apn_key": "123456789012345678",
      "record_key": "0123456789abcdef", "module": "permits", "case_type": "Residential - ADU Detached",
      "work_class": "ADU - Detached", "status": "Issued", "applied": "2024-01-01", "completed": "",
      "issued": "2024-03-01", "finaled": "1901-01-01", "is_entitlement": "", "is_housing_permit": "yes",
      "owner_name": "MADE UP PERSON"}


def write(tmp_path, monkeypatch, rows, publish=True):
    pd.DataFrame(rows).to_csv(tmp_path / "testville_master.csv", index=False)
    (tmp_path / "cities.json").write_text(json.dumps({"_readme": "x", "testville": {
        "name": "Testville", "publish_rows": publish, "attribution": "Source: made up."}}), encoding="utf-8")
    monkeypatch.setattr(pdl, "PORTAL", tmp_path)


def test_rows_refused_when_the_city_is_not_cleared(tmp_path, monkeypatch):
    write(tmp_path, monkeypatch, [LB], publish=False)
    with pytest.raises(PermissionError):
        pdl.portal_records("testville")


def test_rows_refused_unless_the_flag_is_exactly_true(tmp_path, monkeypatch):
    write(tmp_path, monkeypatch, [LB], publish="ask the city")
    with pytest.raises(PermissionError):
        pdl.portal_records("testville")


def test_only_allow_listed_columns_survive(tmp_path, monkeypatch):
    write(tmp_path, monkeypatch, [LB])
    r = pdl.portal_records("testville")
    assert list(r.columns) == pdl.PORTAL_RECORD_COLUMNS
    assert not HASH.search(r.to_csv(index=False))
    assert "MADE UP PERSON" not in r.to_csv(index=False)


def test_impossible_dates_are_blank_and_waits_are_calculated(tmp_path, monkeypatch):
    write(tmp_path, monkeypatch, [LB])
    r = pdl.portal_records("testville").iloc[0]
    assert r["final_date"] == "" and r["days_permit_to_final"] == ""
    assert r["days_application_to_permit"] == 60


def test_records_that_are_neither_housing_permit_nor_approval_are_left_out(tmp_path, monkeypatch):
    write(tmp_path, monkeypatch, [LB, {**LB, "is_housing_permit": "no"}])
    assert len(pdl.portal_records("testville")) == 1


@pytest.mark.parametrize("bad", ["call 714-555-0100", "a@example.com", "123 Made Up Street"])
def test_personal_looking_text_stops_the_build(bad):
    with pytest.raises(ValueError):
        pdl.check_clean(pd.DataFrame({"permit_type": [bad]}), "x")


def test_a_hash_stops_the_build():
    with pytest.raises(ValueError):
        pdl.check_clean(pd.DataFrame({"permit_type": ["H0123456789ABCDEF"]}), "x")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    if not (pdl.PORTAL / "irvine_master.csv").exists():
        pytest.skip("needs the city files that stay on the owner's machine")
    out = tmp_path_factory.mktemp("dl")
    pdl.build(out)
    return out


def test_every_city_has_a_file_and_all_share_columns(built):
    whole = pd.read_csv(built / "waits_all_cities.csv")
    files = list((built / "waits_by_city").glob("*.csv"))
    assert len(files) == whole["city"].nunique() == 34
    assert all(list(pd.read_csv(f).columns) == list(whole.columns) for f in files)
    assert sum(len(pd.read_csv(f)) for f in files) == len(whole)


def test_only_cleared_cities_have_portal_rows(built):
    cities = json.loads((pdl.PORTAL / "cities.json").read_text(encoding="utf-8"))
    cleared = {k for k, c in cities.items() if isinstance(c, dict) and c.get("publish_rows") is True}
    got = {f.stem for f in (built / "permit_records_city_portals").glob("*.csv")}
    assert got == {k.replace("_", "-") for k in cleared}


def test_no_identifier_in_any_file(built):
    for f in built.rglob("*.csv"):
        text = f.read_text(encoding="utf-8")
        assert not HASH.search(text), f.name
        head = text.split("\n", 1)[0].lower()
        assert not any(b in head for b in BANNED), (f.name, head)


def test_small_groups_have_no_median(built):
    w = pd.read_csv(built / "waits_all_cities.csv")
    assert w.loc[w["records"] < 10, ["median_months", "middle_half_from", "middle_half_to"]].isna().all().all()


def test_sources_are_never_blended(built):
    w = pd.read_csv(built / "waits_all_cities.csv")
    assert set(w["source"]) == {"City portal", "State report"}
    assert not w.duplicated(["city", "source", "wait", "housing_type"]).any()


def test_state_records_keep_every_row(built):
    n = len(pd.read_csv(pdl.ROOT / "data/sample/oc_tablea2.csv", dtype=str))
    assert len(pd.read_csv(built / "state_permit_records_all_cities.csv", dtype=str)) == n
