"""Download the spill records, the companies' annual returns, council boundaries and place names.

    python scripts/fetch_spills.py --raw <folder>

About 250 MB. Files that are there already are kept.
"""

from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

import requests

EA = "https://environment.data.gov.uk/api/file/download"
TIMES = "c95ecc47-fa70-4a24-b8cc-098232987526"
RETURNS = "c55e170e-3c75-49a5-8026-a961ff94c8e0"
FILES = {
    "2024": (TIMES, "2024 Detailed EDM Start-Stop Data.zip"),
    "2025": (TIMES, "2025 Detailed EDM Start-Stop Data.zip"),
    "2026": (TIMES, "2026 year to October.zip"),
    "return 2024": (RETURNS, "EDM_2024_Storm_Overflow_Annual_Return.zip"),
    "return 2025": (RETURNS, "EDM_2025_Storm_Overflow_Annual_Return.zip"),
}
COUNCILS = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Counties_and_Unitary_Authorities_December_2024_Boundaries_UK_BGC/FeatureServer/0/query"
NAMES = "https://api.os.uk/downloads/v1/products/OpenNames/downloads?area=GB&format=CSV&redirect"


def save(path: Path, url: str, **params):
    if path.exists():
        return
    part = path.with_suffix(path.suffix + ".part")
    with requests.get(url, params=params or None, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(part, "wb") as f:
            for block in r.iter_content(1 << 20):
                f.write(block)
    part.rename(path)
    print(f"{path.name}: {path.stat().st_size / 1e6:.1f} MB", flush=True)


def unpack(path: Path, to: Path):
    """Only plain files, and only into the folder meant for them."""
    to.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path) as z:
        for m in z.infolist():
            if not m.is_dir() and (to / m.filename).resolve().is_relative_to(to.resolve()) and not (to / m.filename).exists():
                z.extract(m, to)


def councils(path: Path):
    """County and unitary councils in England: these are the lead local flood authorities."""
    if path.exists():
        return
    got = []
    while True:
        r = requests.get(COUNCILS, params={"where": "CTYUA24CD LIKE 'E%'", "outFields": "CTYUA24CD,CTYUA24NM", "outSR": 27700, "f": "geojson", "resultOffset": len(got), "resultRecordCount": 50}, timeout=300)
        r.raise_for_status()
        part = r.json()["features"]
        got += part
        if len(part) < 50:
            break
    path.write_text(json.dumps({"type": "FeatureCollection", "crs": {"type": "name", "properties": {"name": "EPSG:27700"}}, "features": got}))
    print(f"{len(got)} councils", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw / "spills"
    raw.mkdir(parents=True, exist_ok=True)
    for name, (data, file) in FILES.items():
        path = raw / file.replace(" ", "_")
        save(path, EA, fileDataSetId=data, fileName=file)
        unpack(path, raw / "raw_returns" if name.startswith("return") else raw / "raw_spills" / name)
    councils(raw / "councils.geojson")
    save(raw / "opname.zip", NAMES)


if __name__ == "__main__":
    main()
