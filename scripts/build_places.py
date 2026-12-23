"""Make the tables that turn a postcode or a place name into a spot on the map.

    python scripts/build_places.py --raw <folder>

Reads ``os/codepo`` (Code-Point Open, unpacked), ``spills/opname.zip`` (OS Open Names) and ``spills/councils.geojson``. Writes data/postcodes.npz
(English postcodes, to the nearest 50 m), data/places.csv.gz (hamlets, villages, towns and cities in England) and data/england.npz (a 1 km mask).
"""

from __future__ import annotations

import argparse
import csv
import io
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

ROOT = Path(__file__).resolve().parents[1]
KINDS = {"City": 0, "Town": 1, "Village": 2, "Suburban Area": 3, "Hamlet": 4, "Other Settlement": 5}


def postcodes(folder: Path):
    d = pd.concat([pd.read_csv(p, header=None, usecols=[0, 1, 2, 3, 4], names=["pc", "q", "e", "n", "country"]) for p in sorted(folder.glob("??.csv")) + sorted(folder.glob("?.csv"))])
    d = d[(d.country == "E92000001") & (d.e > 0)]
    d["pc"] = d.pc.str.replace(" ", "")
    d = d.drop_duplicates("pc")
    d["sector"], d["ending"] = d.pc.str[:-2], d.pc.str[-2:]
    d = d.sort_values(["sector", "ending"])  # by sector first: PE1 3 and PE13 1 are far apart and their letters interleave
    sector, ending = d.sector, d.ending
    letters = ending.map(lambda s: (ord(s[0]) - 65) * 26 + ord(s[1]) - 65).to_numpy(np.int16)
    names, start, count = np.unique(sector.to_numpy(str), return_index=True, return_counts=True)
    e, n = (d.e / 50).round().to_numpy(np.int32), (d.n / 50).round().to_numpy(np.int32)
    step = lambda v: np.diff(v, prepend=0).astype(np.int32)  # noqa: E731  neighbours in the list are neighbours on the ground, so steps pack small
    np.savez_compressed(ROOT / "data/postcodes.npz", sector=names, count=count.astype(np.int16), ending=letters, de=step(e), dn=step(n))
    return len(d)


def places(path: Path):
    out = []
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.startswith("Data/") or not name.endswith(".csv"):
                continue
            for r in csv.reader(io.TextIOWrapper(z.open(name), encoding="utf-8-sig", newline="")):
                if r[6] == "populatedPlace" and r[29] == "England" and r[7] in KINDS:
                    out.append((r[2], KINDS[r[7]], int(float(r[8])), int(float(r[9])), r[21] or r[24], r[24] if r[21] else ""))
    d = pd.DataFrame(out, columns=["name", "size", "e", "n", "council", "county"]).drop_duplicates().sort_values(["name", "size", "council"])
    d.to_csv(ROOT / "data/places.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    return d["size"].value_counts().to_dict()


def england(path: Path):
    shape = gpd.read_file(path).union_all()  # the counties and unitary councils of England, already in National Grid
    shapely.prepare(shape)
    e, n = np.meshgrid(np.arange(500, 700_000, 1000), np.arange(500, 700_000, 1000))
    np.savez_compressed(ROOT / "data/england.npz", england=shapely.contains_xy(shape, e, n))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw
    (ROOT / "data").mkdir(exist_ok=True)
    print("postcodes", postcodes(raw / "os/codepo"), flush=True)
    england(raw / "spills/councils.geojson")
    print("places", places(raw / "spills/opname.zip"), flush=True)
    print({p.name: f"{p.stat().st_size / 1e6:.2f} MB" for p in (ROOT / "data").iterdir()}, flush=True)


if __name__ == "__main__":
    main()
