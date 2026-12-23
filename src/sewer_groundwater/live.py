"""The latest reading of a borehole, from the Environment Agency's Hydrology service. Everything else works without it."""

from __future__ import annotations

import json
import math
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

URL = "https://environment.data.gov.uk/hydrology/id/measures/{}/readings.json?_view=min&latest"
OLD = 21  # days after which a reading no longer says where the water stands now; tool.compare warns from WARN on
WARN = 7


def latest(measure: str, wait: float = 8.0, today: datetime | None = None) -> dict:
    """``level`` in metres above Ordnance Datum, its ``date`` and how many ``days_old`` it is, or a plain reason why there is none."""
    try:
        with urllib.request.urlopen(urllib.request.Request(URL.format(measure), headers={"User-Agent": "sewer-groundwater-england"}), timeout=wait) as r:
            items = json.load(r).get("items") or []
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return {"level": None, "why": "the live service did not answer"}
    items = [i for i in items if i.get("value") is not None]
    if not items:
        return {"level": None, "why": "the live service has no reading for this borehole"}
    i = max(items, key=lambda v: v["dateTime"])
    when = datetime.fromisoformat(i["dateTime"]).replace(tzinfo=timezone.utc)
    age = (today or datetime.now(timezone.utc)) - when
    if age > timedelta(days=OLD):
        return {"level": None, "why": f"the last reading is from {when.day} {when:%B %Y}"}
    return {"level": math.floor(float(i["value"]) * 100 + 0.5) / 100, "date": str(when.date()), "days_old": max(0, age.days), "checked": i.get("quality") == "Good"}
