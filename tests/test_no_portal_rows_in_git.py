"""City portal records stay on the machine that pulled them. Only city-level files are tracked."""
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CITY_LEVEL = {"data/portal/cities.json", "data/portal/pending_check.csv", "data/portal/same_day_check.csv",
              "data/portal/verification.csv"}


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


def test_only_city_level_files_are_tracked():
    assert set(git("ls-files", "data/portal").stdout.split()) <= CITY_LEVEL


def test_every_city_is_ignored_by_git():
    cities = json.loads((ROOT / "data/portal/cities.json").read_text(encoding="utf-8"))
    for key in [k for k in cities if not k.startswith("_")] + ["a_city_added_later"]:
        for kind in ("permits", "plans", "master", "ent_to_permit", "steps"):
            path = f"data/portal/{key}_{kind}.csv"
            assert git("check-ignore", "--no-index", path).stdout.strip() == path


@pytest.mark.parametrize("path", sorted(CITY_LEVEL))
def test_city_level_files_are_not_ignored(path):
    assert git("check-ignore", "--no-index", path).returncode == 1


def test_no_city_is_marked_to_publish_rows():
    cities = json.loads((ROOT / "data/portal/cities.json").read_text(encoding="utf-8"))
    assert [k for k, c in cities.items() if isinstance(c, dict) and c.get("publish_rows") is True] == []
