"""Load the published tables."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd


@lru_cache(maxsize=1)
def folder() -> Path:
    here = Path(__file__).resolve()
    for d in (here.parent / "data", here.parents[2] / "data"):
        if (d / "overflows.csv.gz").exists():
            return d
    raise FileNotFoundError("the data folder is missing; run scripts/build_data.py")


@lru_cache(maxsize=1)
def overflows() -> pd.DataFrame:
    return pd.read_csv(folder() / "overflows.csv.gz", index_col="id")


@lru_cache(maxsize=1)
def answers() -> pd.DataFrame:
    """What the whole record says about each overflow, from scripts/build_answers.py."""
    return pd.read_csv(folder() / "answers.csv.gz", index_col="id")


@lru_cache(maxsize=1)
def boreholes() -> pd.DataFrame:
    return pd.read_csv(folder() / "boreholes.csv", index_col="station")


@lru_cache(maxsize=1)
def series() -> dict:
    """Hours of spill, borehole levels in metres and rain in mm, day by day, all cut to the days of the spill record.

    ``rain`` starts ``rain_lead`` days before the first day of spills, so that a running total can be warmed up.
    """
    z = np.load(folder() / "series.npz")
    first, level_first, rain_first = (pd.Timestamp(str(d)) for d in z["first"])
    days = pd.date_range(first, periods=len(z["hours"]))
    level = z["level_cm"][(first - level_first).days :][: len(days)].astype(np.float32) / 100
    level[level < -1000] = np.nan
    rain = z["rain"].astype(np.float32) / 10
    rain[rain < 0] = np.nan
    return {
        "days": days, "overflows": z["overflows"], "hours": z["hours"].astype(np.float32) / 10, "boreholes": z["boreholes"], "level": level,
        "rain": rain, "dry": np.unpackbits(z["dry"], axis=0, count=len(days)).astype(bool), "rain_lead": (first - rain_first).days,
    }


@lru_cache(maxsize=1)
def metrics() -> dict:
    return json.loads((folder().parent / "results/metrics.json").read_text())
