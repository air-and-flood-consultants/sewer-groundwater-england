"""Read the start and stop times and the annual returns of storm overflows into two compact working files.

    python scripts/build_spills.py --raw <folder>

Reads ``<folder>/spills/raw_spills`` and ``raw_returns`` (see fetch_spills.py). Writes ``<folder>/spills/events.npz`` (every spill, tidied),
``<folder>/spills/daily.npz`` (hours of spill on each day at each overflow) and ``<folder>/spills/returns.csv`` (what the companies say about
each overflow each year). None of these is published: build_data.py makes the small tables.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

import xlsx

FIRST = datetime(2024, 1, 1)
YEARS = (2024, 2025, 2026)
IDS = re.compile(r"[A-Z]{3}\d{5}$")
GRID = "ABCDEFGHJKLMNOPQRSTUVWXYZ"


def is_workbook(path: Path) -> bool:
    """One file is called .csv and is an Excel workbook, so look at the first bytes, not at the name."""
    with open(path, "rb") as f:
        return f.read(2) == b"PK"


def read(path: Path):
    if is_workbook(path):
        for _, r in xlsx.rows(path):
            yield r
        return
    for enc in ("utf-8-sig", "cp1252"):
        try:
            with open(path, encoding=enc, newline="") as f:
                f.read()
            break
        except UnicodeDecodeError:
            continue
    with open(path, encoding=enc, newline="") as f:
        yield from csv.reader(f)


def minutes(v) -> float:
    """A time as minutes after the start of 2024, or nan. The files hold Excel numbers and three ways to write a date."""
    if v is None or v == "":
        return np.nan
    if isinstance(v, float):
        t = xlsx.day(v)
    else:
        s = str(v).strip().replace("/", "-").replace("T", " ").rstrip("Z").split(".")[0]
        for form in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M", "%Y-%m-%d"):
            try:
                t = datetime.strptime(s, form)
                break
            except ValueError:
                continue
        else:
            return np.nan
    return (t - FIRST).total_seconds() / 60


def tidy(ids, a, b):
    """Sort, and join spills of one overflow that overlap or touch, so that no hour is counted twice."""
    order = np.lexsort((a, ids))
    ids, a, b = ids[order], a[order], b[order]
    keep_i, keep_a, keep_b = [], [], []
    for i, s, e in zip(ids.tolist(), a.tolist(), b.tolist()):
        if keep_i and keep_i[-1] == i and s <= keep_b[-1]:
            keep_b[-1] = max(keep_b[-1], e)
        else:
            keep_i.append(i), keep_a.append(s), keep_b.append(e)
    return np.array(keep_i, np.int32), np.array(keep_a), np.array(keep_b)


def hours_by_day(ids, a, b, n, days):
    """Hours of spill on each day. A spill that crosses midnight is shared between the days."""
    out = np.zeros((n, days), np.float32)
    first, last = np.floor(a / 1440).astype(int), np.floor((b - 1e-6) / 1440).astype(int)
    for i, s, e, d0, d1 in zip(ids.tolist(), a.tolist(), b.tolist(), first.tolist(), last.tolist()):
        for d in range(max(d0, 0), min(d1, days - 1) + 1):
            out[i, d] += (min(e, (d + 1) * 1440) - max(s, d * 1440)) / 60
    return np.minimum(out, 24)


def grid_reference(ref):
    """Easting and northing of the first Ordnance Survey grid reference in a text, or two nans. Some rows give two outlets."""
    m = re.search(r"([A-HJ-Z])([A-HJ-Z])\s*(\d{2,5})\s*(\d{2,5})(?!\d)", str(ref).upper())
    if not m:
        return np.nan, np.nan
    digits = m[3] + m[4]
    if len(digits) % 2 or len(digits) < 6:
        return np.nan, np.nan
    p, q = GRID.index(m[1]), GRID.index(m[2])
    e = ((p - 2) % 5) * 5 + q % 5
    n = (19 - (p // 5) * 5) - q // 5
    k = len(digits) // 2
    size = 10 ** (5 - k)
    return e * 100_000 + int(digits[:k]) * size + size / 2, n * 100_000 + int(digits[k:]) * size + size / 2


def returns(folder: Path) -> pd.DataFrame:
    want = {
        "id": "unique id", "company": "water company name", "name": "site name (ea", "operational_name": "site name (wasc", "kind": "storm discharge asset",
        "ngr": "outlet discharge ngr", "river": "receiving water", "hours": "total duration", "spills": "counted spills", "working": "edm operation - % of",
        "not_working_why": "edm operation - reporting", "reason_year": "high spill frequency - operational review - single",
        "reason_long": "high spill frequency - operational review - long", "old_id": "old format",
    }
    out = []
    for year in (2024, 2025):
        path = next(folder.glob(f"EDM_{year}*/*all water and sewerage companies.xlsx"))
        where = {}
        for sheet, r in xlsx.rows(path, only=lambda n: not n.startswith("All")):
            text = [re.sub(r"\s+", " ", str(c)).strip().lower() if c is not None else "" for c in r]
            if text and text[0] == "unique id":
                where = {k: next((i for i, h in enumerate(text) if h.startswith(w)), None) for k, w in want.items()}
                continue
            if not text or not IDS.match(str(r[0]).strip()):
                continue
            row = {k: (r[i] if i is not None and i < len(r) else None) for k, i in where.items()}
            row["hours"] = row["hours"] * 24 if isinstance(row["hours"], float) else np.nan
            out.append({"year": year, **{k: re.sub(r"\s+", " ", v).strip() if isinstance(v, str) else v for k, v in row.items()}})
    d = pd.DataFrame(out)
    d["e"], d["n"] = zip(*d.ngr.map(grid_reference))
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw / "spills"
    r = returns(raw / "raw_returns")
    r.to_csv(raw / "returns.csv", index=False)
    print(f"annual returns: {len(r):,} rows, {r.id.nunique():,} overflows, {int(r.e.isna().sum())} without a usable place", flush=True)

    number, names, ids, a, b, notes = {}, [], [], [], [], {}
    for year in YEARS:
        end = (datetime(year + 1, 1, 1) - FIRST).total_seconds() / 60
        for path in sorted((raw / "raw_spills" / str(year)).iterdir()):
            c = {"rows": 0, "no_id": 0, "no_time": 0, "stop_before_start": 0, "outside_year": 0}
            shift = 0
            for row in read(path):
                if not row or all(v in (None, "") for v in row):
                    continue
                head = [str(v).lower() for v in row[:5]]
                if any(h.startswith(("unique id", "new unq")) for h in head):
                    shift = next(i for i, h in enumerate(head) if h.startswith(("unique id", "new unq")))
                    continue
                c["rows"] += 1
                row = row[shift:] + [None] * 4
                i = str(row[0]).strip()
                if not IDS.match(i):
                    c["no_id"] += 1
                    continue
                s, e = minutes(row[2]), minutes(row[3])
                if not (np.isfinite(s) and np.isfinite(e)):
                    c["no_time"] += 1
                    continue
                if e < s:
                    c["stop_before_start"] += 1
                    continue
                if s < end - 366 * 1440 - 1 or s >= end:
                    c["outside_year"] += 1
                    continue
                if i not in number:
                    number[i] = len(names)
                    names.append(i)
                ids.append(number[i]), a.append(s), b.append(e)
            notes[f"{year} {path.name}"] = c
            print(year, path.name, c, flush=True)
    ids, a, b = np.array(ids, np.int32), np.array(a), np.array(b)
    before = len(ids)
    ids, a, b = tidy(ids, a, b)
    print(f"{before:,} spills, {len(ids):,} after joining those that overlap or touch, {len(names):,} overflows", flush=True)
    days = (datetime(2026, 11, 1) - FIRST).days
    np.savez_compressed(raw / "events.npz", names=np.array(names), id=ids, start=a, stop=b)
    np.savez_compressed(raw / "daily.npz", names=np.array(names), hours=hours_by_day(ids, a, b, len(names), days))
    (raw / "reading_notes.json").write_text(json.dumps({"files": notes, "spills_read": before, "spills_kept": len(ids)}, indent=1))


if __name__ == "__main__":
    main()
