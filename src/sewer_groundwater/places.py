"""Turn a postcode, a place name or coordinates into a spot in England."""

from __future__ import annotations

import re
from functools import lru_cache

import numpy as np
import pandas as pd
from pyproj import Transformer

from .tables import folder

POSTCODE = re.compile(r"([A-Z]{1,2}\d[A-Z\d]?)\s*(\d[A-Z]{2})$")
PART = re.compile(r"[A-Z]{1,2}\d[A-Z\d]?(\s+\d)?$")  # a district (PE13) or, only with its space, a sector (PE1 3)


class NotFound(ValueError):
    """Nothing matches, or the place cannot be answered for."""


@lru_cache(maxsize=1)
def _postcodes():
    z = np.load(folder() / "postcodes.npz")
    start = np.r_[0, np.cumsum(z["count"].astype(int))]
    return {s: i for i, s in enumerate(z["sector"].tolist())}, start, z["ending"], np.cumsum(z["de"]) * 50, np.cumsum(z["dn"]) * 50


def postcode(text: str):
    """Easting and northing of a postcode in England to the nearest 50 m, or None."""
    m = POSTCODE.match(re.sub(r"\s+", "", text.upper()))
    if not m:
        return None
    pc = m[1] + m[2]
    sectors, start, ending, e, n = _postcodes()
    i = sectors.get(pc[:-2])
    if i is None:
        return None
    want = (ord(pc[-2]) - 65) * 26 + ord(pc[-1]) - 65
    hit = np.flatnonzero(ending[start[i] : start[i + 1]] == want)
    return (int(e[start[i] + hit[0]]), int(n[start[i] + hit[0]])) if len(hit) else None


def plain(name: str) -> str:
    """A name without capitals, apostrophes, hyphens and full stops, so that Kings Somborne finds King's Somborne."""
    return " ".join(re.sub(r"[-/]", " ", re.sub(r"['\u2019.]", "", str(name).lower())).split())


@lru_cache(maxsize=1)
def names() -> pd.DataFrame:
    d = pd.read_csv(folder() / "places.csv.gz", keep_default_na=False)
    return d.assign(key=d.name.map(plain))


@lru_cache(maxsize=1)
def _england():
    return np.load(folder() / "england.npz")["england"]


def in_england(e: float, n: float) -> bool:
    """To the nearest kilometre, with the kilometre next to it allowed at the coast and the border."""
    if not (np.isfinite(e) and np.isfinite(n)) or not (0 <= e < 700_000 and 0 <= n < 700_000):
        return False
    i, j = int(n // 1000), int(e // 1000)
    return bool(_england()[max(i - 1, 0) : i + 2, max(j - 1, 0) : j + 2].any())


def coordinates(text: str):
    """Easting and northing from ``lat, lon`` or ``easting, northing``, or None when the text is not two numbers."""
    m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)[\s,]+(-?\d+(?:\.\d+)?)\s*", text)
    if not m:
        return None
    x, y = float(m[1]), float(m[2])
    if 49 <= x <= 56.5 and -7 <= y <= 2.5:
        return Transformer.from_crs(4326, 27700, always_xy=True).transform(y, x)
    return x, y


def _full(r) -> str:
    return r["name"] if r.council == r["name"] else f"{r['name']}, {r.council}" + (f", {r.county}" if r.county and r.county != r.council else "")


def find(text: str) -> dict:
    """``{"name", "e", "n"}`` for a postcode, a place name (``Hambledon`` or ``Hambledon, Hampshire``) or two coordinates."""
    t = " ".join(str(text).replace("\u2019", "'").split())
    if len(t) < 2:
        raise NotFound("Give a postcode, a place, or two coordinates.")
    xy = coordinates(t)
    if xy is not None:
        if not in_england(*xy):
            raise NotFound(f"{t} is not in England, or is out at sea. The spill records here cover England only.")
        return {"name": t, "e": float(xy[0]), "n": float(xy[1])}
    if POSTCODE.match(re.sub(r"\s+", "", t.upper())):
        xy = postcode(t)
        if xy is None:
            raise NotFound(f"{t.upper()} is not a postcode in England that we know. Wales, Scotland and Northern Ireland are not covered.")
        return {"name": t.upper(), "e": float(xy[0]), "n": float(xy[1])}
    if PART.match(t.upper()):
        raise NotFound(f"{t.upper()} is only part of a postcode and can cover many villages. Give the full postcode, such as SO20 6BE, or a place name.")
    want, _, where = (p.strip() for p in t.partition(","))
    d = names()
    hit = d[d.key == plain(want)]
    where = where.lower()
    if where:
        hit = hit[(hit.council + " " + hit.county).str.lower().str.contains(where, regex=False)]
    if hit.empty:
        raise NotFound(f"no village, town or city in England is called {t}.")
    hit = hit.sort_values("size", kind="stable")
    if len(hit) > 1 and (hit.iloc[0]["size"] == hit.iloc[1]["size"] or hit.iloc[0]["size"] > 1):
        return {"name": t, "choose_one": [_full(r) for _, r in hit.head(12).iterrows()], "matches": len(hit)}
    r = hit.iloc[0]
    return {"name": _full(r), "e": float(r.e), "n": float(r.n)}
