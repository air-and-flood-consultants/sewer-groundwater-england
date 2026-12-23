"""Make the small tables in data/ from the working files.

    python scripts/build_data.py --raw <folder>

Run build_spills.py and fetch_levels.py first. Writes

    data/overflows.csv.gz   every overflow in England with a place: hours of spill by year, long spills, whether it goes on in dry weather, what the company says
    data/boreholes.csv      the boreholes used, with their place
    data/series.npz         day by day: hours of spill at each overflow with a long spill, borehole levels in cm, rain in tenths of a mm, dry days
"""

from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from study import ROOT, goes_on, spells, spilling

FIRST, LAST = pd.Timestamp("2024-01-01"), pd.Timestamp("2026-10-31")
RAIN_FIRST, LEVEL_FIRST = pd.Timestamp("2023-07-01"), pd.Timestamp("2023-10-01")
DAYS = pd.date_range(FIRST, LAST)
NEAR = 30_000  # metres to a borehole
DRY = 0.25  # mm, the Environment Agency's own line for a dry day


def matrix(folder: Path, first, stations) -> pd.DataFrame:
    """Days by stations. Readings marked suspect are dropped."""
    days, out = pd.date_range(first, LAST), {}
    col = {s: i for i, s in enumerate(stations)}
    m = np.full((len(days), len(stations)), np.nan, np.float32)
    for path in sorted(folder.glob("*.csv.gz")):
        d = pd.read_csv(path, dtype={"quality": "category"}, parse_dates=["date"])
        d = d[(d.quality != "Suspect") & d.station.isin(col)]
        t = (d.date - first).dt.days.to_numpy()
        ok = (t >= 0) & (t < len(days))
        m[t[ok], d.station.map(col).to_numpy()[ok].astype(int)] = d.value.to_numpy(float)[ok]
    return pd.DataFrame(m, index=days, columns=stations)


def stations(raw: Path, what: str) -> pd.DataFrame:
    s = json.loads((raw / f"stations_{what}.json").read_text())["items"]
    d = pd.DataFrame([{"station": x["notation"], "name": x.get("label"), "e": x.get("easting"), "n": x.get("northing"), "aquifer": x.get("aquifer"),
                       "measure": next((m["@id"].rsplit("/", 1)[-1] for m in x["measures"] if "-gw-logged-" in m["@id"]), None)} for x in s])
    return d.dropna(subset=["e", "n"]).drop_duplicates("station").set_index("station")


def tidy_levels(m: pd.DataFrame) -> pd.DataFrame:
    """Take out single-day jumps, and fill gaps of up to two weeks with a straight line."""
    middle = m.rolling(7, center=True, min_periods=3).median()
    m = m.where((m - middle).abs() <= 3)
    gap = m.isna()
    filled = m.interpolate(limit_area="inside")
    long = gap & (gap.apply(lambda c: c.groupby((~c).cumsum()).transform("sum")) > 14)
    return filled.where(~long)


def rain_at(points, gauges: pd.DataFrame, rain: pd.DataFrame, k: int = 8, use: int = 3):
    """Daily rain at each point: the middle and the highest of the ``use`` nearest gauges that have a value that day, among the nearest ``k``.

    The middle of three is not fooled by one gauge that is stuck at nothing. Also returns how far the nearest gauge is.
    """
    far, near = cKDTree(gauges[["e", "n"]].to_numpy(float)).query(points, k=k)
    r = rain.to_numpy(np.float32)
    middle, most = (np.full((len(r), len(points)), np.nan, np.float32) for _ in range(2))
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")  # a day without any reading stays empty
        for a in range(0, len(points), 1000):
            x = r[:, near[a : a + 1000]]
            x = np.where(np.cumsum(~np.isnan(x), axis=2) <= use, x, np.nan)
            middle[:, a : a + 1000], most[:, a : a + 1000] = np.nanmedian(x, axis=2), np.nanmax(x, axis=2)
    return middle, most, far[:, 0]


def councils(o: pd.DataFrame, path: Path) -> pd.Series:
    """The county or unitary council of each overflow. An outfall in the water belongs to the nearest one within 3 km; further out or over the border, none."""
    p = gpd.GeoDataFrame({"id": o.index}, geometry=gpd.points_from_xy(o.e, o.n), crs=27700)
    c = gpd.read_file(path).set_crs(27700, allow_override=True)
    j = gpd.sjoin_nearest(p, c[["CTYUA24NM", "geometry"]], how="left", max_distance=3000).drop_duplicates("id")
    return j.set_index("id").CTYUA24NM.reindex(o.index)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw / "spills"

    r = pd.read_csv(raw / "returns.csv").sort_values(["id", "year"])
    last = r.groupby("id").last()
    first = r.groupby("id").first()
    o = last[["company", "name", "operational_name", "kind", "river", "e", "n"]].copy()
    o["name"] = o.name.fillna(o.operational_name)
    o["moved_m"] = np.hypot(first.e - last.e, first.n - last.n).round().fillna(0).astype(int)
    for year in (2024, 2025):
        y = r[r.year == year].set_index("id")
        o[f"monitor_working_{year}"] = pd.to_numeric(y.working, errors="coerce").reindex(o.index).round(1)
        o[f"company_reason_{year}"] = y.reason_long.reindex(o.index)
        o[f"company_reason_{year}_that_year"] = y.reason_year.reindex(o.index)
    o = o.dropna(subset=["e"]).drop(columns="operational_name")

    o.insert(4, "council", councils(o, raw / "councils.geojson"))
    print(f"{int(o.council.isna().sum())} overflows are outside England and left out", flush=True)
    o = o.dropna(subset=["council"])

    z = np.load(raw / "daily.npz")
    at = {n: i for i, n in enumerate(z["names"])}
    hours = np.zeros((len(DAYS), len(o)), np.float32)
    has = np.array([i in at for i in o.index])
    hours[:, has] = z["hours"][[at[i] for i in o.index[has]]].T[: len(DAYS)]
    for year in (2024, 2025, 2026):
        o[f"hours_{year}"] = hours[DAYS.year == year].sum(axis=0).round(1)
    o["spill_days"] = (hours > 0).sum(axis=0)
    found = [spells(d) for d in spilling(hours).T]
    o["long_spills"] = [len(s) for s in found]
    o["longest_days"] = [max((b - a + 1 for a, b in s), default=0) for s in found]

    gauges = stations(raw, "rainfall")
    rain = matrix(raw / "rain", RAIN_FIRST, gauges.index)
    good = rain.notna().mean() > 0.8
    gauges, rain = gauges[good], rain.loc[:, good[good].index]
    rain = rain.where(rain < 250)
    here, most, far = rain_at(o[["e", "n"]].to_numpy(float), gauges, rain)
    o["rain_gauge_km"] = (far / 1000).round(1)
    # The rain day runs from 9 am to 9 am, so the day itself and the two before it cover the day and the 24 hours before it
    offset = (FIRST - RAIN_FIRST).days
    highest = np.maximum(np.maximum(most[offset:], most[offset - 1 : -1]), most[offset - 2 : -2])
    dry = highest <= DRY  # a missing day is not called dry
    ratio, n = goes_on(hours, dry, DAYS)
    o["goes_on"], o["dry_winter_days"] = np.round(np.nan_to_num(ratio), 3), n
    print(f"{len(o):,} overflows; {int((o.long_spills > 0).sum()):,} with a long spill; rain gauges {len(gauges)}, {np.median(far) / 1000:.1f} km away in the middle", flush=True)

    b = stations(raw, "groundwaterLevel").dropna(subset=["measure"])
    level = tidy_levels(matrix(raw / "levels", LEVEL_FIRST, b.index))
    enough = (level.notna().mean() > 0.6) & (level.std() > 0.05)
    keep = (o.long_spills > 0).to_numpy()
    # count again on the hours as they are published, to a tenth, so that the counts and the list of spills are the same
    found = [spells(d) for d in spilling(np.round(hours[:, keep] * 10) / 10).T]
    o.loc[keep, "long_spills"] = [len(s) for s in found]
    o.loc[keep, "longest_days"] = [max((b - a + 1 for a, b in s), default=0) for s in found]
    long = o[keep]
    near = cKDTree(long[["e", "n"]].to_numpy(float)).query(b[["e", "n"]].to_numpy(float))[0] <= NEAR
    use = enough.to_numpy() & near
    b, level = b[use], level.loc[:, use]
    print(f"{len(b)} boreholes with enough readings within {NEAR // 1000} km of one", flush=True)

    (ROOT / "data").mkdir(exist_ok=True)
    o.round({"e": 0, "n": 0}).to_csv(ROOT / "data/overflows.csv.gz", compression={"method": "gzip", "mtime": 0})
    b.to_csv(ROOT / "data/boreholes.csv")
    np.savez_compressed(
        ROOT / "data/series.npz",
        overflows=long.index.to_numpy(str), hours=np.round(hours[:, keep] * 10).astype(np.uint8),
        boreholes=b.index.to_numpy(str), level_cm=np.where(level.isna(), -32768 * 4, (level * 100).round()).astype(np.int32),
        rain=np.where(np.isnan(here[:, keep]), -1, np.round(here[:, keep] * 10)).astype(np.int16),
        dry=np.packbits(dry[:, keep], axis=0),
        first=np.array([str(FIRST.date()), str(LEVEL_FIRST.date()), str(RAIN_FIRST.date())]),
    )
    print({p.name: f"{p.stat().st_size / 1e6:.2f} MB" for p in (ROOT / "data").iterdir()}, flush=True)


if __name__ == "__main__":
    main()
