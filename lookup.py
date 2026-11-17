"""Look up a city's permits in its public portal, whatever platform it runs (plan step 12).

Prototype. Read-only. It files nothing and contacts no one.

One interface for every city: a city key from data/portal/cities.json and its public APR
Table A2 rows in; the city's plans and permits out, in the same columns for every platform
(data/portal/<city>_plans.csv, _permits.csv). The fetcher is picked from the city's "platform":

  energov  energov.py  Tyler EnerGov Citizen Self Service
  accela   accela.py   Accela Citizen Access

Two jobs, because a parcel lookup can only find parcels we already know:
  * parcels (default): every record on the parcels the APR lists. Checks the APR's dates and
    reaches back as far as the APR does. Re-run after each APR release; parcels already looked
    up are skipped.
  * recent --start YYYY-MM --end YYYY-MM: records applied in those months, to find permits the
    APR has not reported yet. Only on platforms whose search filters by date (EnerGov does;
    Yorba Linda's Accela Building tab does not, see accela.py).

The APR rows come from data/raw/<city>_tablea2.csv (not committed: they hold real parcel
numbers). --download fetches them from data.ca.gov's documented API (a few requests).
Every fetcher waits `delay_seconds` between requests and stops on HTTP 403 or 429.

Run:
  python lookup.py --city laguna_beach --download --max-parcels 5
  python lookup.py --city laguna_beach
  python lookup.py --city laguna_beach --start 2026-09 --end 2026-10
  python lookup.py --list
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from energov import PORTAL, ROOT, load_city

RAW = ROOT / "data" / "raw"
PLATFORMS = ("energov", "accela")


def cities() -> dict:
    data = json.loads((PORTAL / "cities.json").read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("_")}


def parcels(city_key: str, min_year: int, max_parcels: int, all_rows: bool) -> None:
    city = load_city(city_key)
    source = RAW / f"{city_key}_tablea2.csv"
    if not source.exists():
        sys.exit(f"No APR rows for {city_key}. Run again with --download, or: "
                 f"python apr_compare.py --city {city_key} --download")
    if city["platform"] == "energov":
        import energov
        energov.run_parcels(city_key, source, min_year, max_parcels, all_rows)
    else:
        import accela
        accela.run_parcels(city_key, source, min_year, max_parcels, all_rows)


def recent(city_key: str, start: str, end: str) -> None:
    city = load_city(city_key)
    if city["platform"] == "energov":
        import energov
        energov.run(city_key, ["plans", "permits"], start, end, refresh=False)
    else:
        sys.exit(f"{city['name']} runs {city['platform']}: its permit search has no date filter we "
                 "can rely on, so new permits are found by the next APR release plus --parcels. "
                 "Unknown whether the city publishes another permit feed.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--city", help="a key in data/portal/cities.json")
    p.add_argument("--list", action="store_true", help="list the cities and their platforms")
    p.add_argument("--download", action="store_true", help="fetch the city's APR rows from data.ca.gov first")
    p.add_argument("--start", help="recent mode: first applied month, YYYY-MM")
    p.add_argument("--end", help="recent mode: last applied month, YYYY-MM")
    p.add_argument("--min-year", type=int, default=2018, help="parcels mode: earliest APR reporting year")
    p.add_argument("--max-parcels", type=int, default=100, help="parcels mode: most parcels in one run")
    p.add_argument("--all-rows", action="store_true", help="parcels mode: also parcels with no permit date yet")
    a = p.parse_args()
    if a.list or not a.city:
        for k, c in cities().items():
            print(f"  {k:20s} {c.get('platform', 'unknown'):8s} {c.get('name', '')}")
        sys.exit(0 if a.list else "Give --city (or --list).")
    if load_city(a.city).get("platform") not in PLATFORMS:
        sys.exit(f"{a.city}: platform {load_city(a.city).get('platform')!r} has no fetcher yet.")
    if a.download:
        from apr_compare import download
        download(a.city, load_city(a.city))
    if a.start and a.end:
        recent(a.city, a.start, a.end)
    else:
        parcels(a.city, a.min_year, a.max_parcels, a.all_rows)
    print(f"Done {dt.date.today().isoformat()}. Credit: {load_city(a.city).get('attribution', 'the city')}")
