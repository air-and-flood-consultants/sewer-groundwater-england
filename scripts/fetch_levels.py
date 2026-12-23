"""Download daily groundwater levels and daily rain from the Environment Agency's Hydrology service, a month at a time.

    python scripts/fetch_levels.py --raw <folder>

Groundwater: the 9 am reading of each day at every logged borehole (the service has no daily mean for boreholes and suggests 9 am). Rain: the daily
total at every gauge, which runs from 9 am to 9 am and carries the date it starts on. One request at a time, with a pause, as the service asks.
Months that are there already are kept, so it can be stopped and started again.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import time
from pathlib import Path

import pandas as pd
import requests

API = "https://environment.data.gov.uk/hydrology"
KINDS = {
    "rain": ("rainfall", {"period": 86400}, "-rainfall-t-86400-mm-qualified", "2023-07-01"),
    "levels": ("groundwaterLevel", {"time": "09:00:00"}, "-gw-logged-i-subdaily-mAOD-qualified", "2023-10-01"),
}
END = "2026-12-01"


def get(session, url, **params):
    for wait in (10, 30, 90, 300, None):
        try:
            r = session.get(url, params=params, timeout=300)
            r.raise_for_status()
            return r.text
        except requests.RequestException as e:
            if wait is None:
                raise
            print(f"  {type(e).__name__}, trying again in {wait} s", flush=True)
            time.sleep(wait)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw / "spills"
    s = requests.Session()
    for kind, (what, extra, ending, since) in KINDS.items():
        (raw / kind).mkdir(exist_ok=True)
        path = raw / f"stations_{what}.json"
        if not path.exists():
            path.write_text(get(s, f"{API}/id/stations.json", observedProperty=what, _limit=8000))
        months = pd.date_range(since, END, freq="MS")
        for a, b in zip(months, months[1:]):
            out = raw / kind / f"{a:%Y-%m}.csv.gz"
            if out.exists():
                continue
            t = time.time()
            text = get(s, f"{API}/data/readings.csv", _view="min", observedProperty=what, _limit=500000, **extra, **{"mineq-date": a.date(), "max-date": b.date()})
            n = 0
            with gzip.open(str(out) + ".part", "wt", newline="") as f:
                w = csv.writer(f)
                w.writerow(["station", "date", "value", "quality"])
                for r in csv.DictReader(text.splitlines()):
                    m = r["measure"].rsplit("/", 1)[-1]
                    if m.endswith(ending) and r["value"]:
                        w.writerow([m[: -len(ending)], r["date"], r["value"], r["quality"]])
                        n += 1
            Path(str(out) + ".part").rename(out)
            print(f"{kind} {a:%Y-%m}: {n:,} readings in {time.time() - t:.0f} s", flush=True)
            time.sleep(2)
    print("done", flush=True)


if __name__ == "__main__":
    main()
