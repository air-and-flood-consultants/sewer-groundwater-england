"""The questions this tool answers, as plain functions that return plain dictionaries.

``near``      which overflows are near this postcode or place, and does each follow groundwater or rain?
``overflow``  one overflow in full: the evidence, each long spill on record and, where one borehole holds up, that borehole and its level when they began
``council``   the overflows in a council's area that follow groundwater, for a lead local flood authority

A borehole is named only where it stays the same when any one winter is left out (see docs/METHOD.md). For those overflows ``near`` and ``overflow`` also
say how today's reading compares with the levels at which long spills really began, if the live service answers.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from functools import lru_cache

import numpy as np

from . import live, tables
from .model import tenth
from .places import NotFound, find, plain

MEANING = {
    "groundwater": "It behaves like a sewer that fills with groundwater: it goes on spilling in dry weather, and its long spills come when groundwater in the area is high.",
    "mixed": "It behaves like a mix: it partly goes on in dry weather, and its long spills come when groundwater in the area is high.",
    "rain": "It spills mostly in wet weather. Groundwater may still take up room in the pipes, or be part of a long spill.",
    "not clear": "The record does not settle it.",
    "hardly spills": "Too few spills in the record to say anything.",
    "no working record": "Its monitor worked under half of the time, or for an unknown time, in both years. The record cannot say how often it spills.",
}
ORDER = ("groundwater", "mixed", "not clear", "rain", "hardly spills", "no working record")  # the order of a list of overflows
NOTE = (
    "This is what the monitors and boreholes show, not a finding about any company or village. It does not replace a drainage survey. The record is of "
    "spills to a river, stream, the sea or the ground, not of sewage in homes. Monitors can stick or fail. If the sewer has been sealed or enlarged since, the record "
    "may no longer describe it."
)


FIRST, DAYS = date(2024, 1, 1), 1035  # the record of spills: 1 January 2024 to 31 October 2026


@lru_cache(maxsize=1)
def _all():
    o = tables.overflows().join(tables.answers())
    return o.assign(key=o["name"].map(plain))


def _borehole(r) -> dict:
    b = tables.boreholes().loc[r.borehole]
    return {
        "name": b["name"], "km_away": float(r.borehole_km), "in_words": r.record,
        "long_spills_began_at": {"lowest": float(r.began_lowest), "highest": float(r.began_highest), "starts_on_record": int(r.began_known)} if r.began_known else None,
        "unit": "metres above Ordnance Datum (sea level)", "measure": b.measure, "how_sure": r.how_sure,
    }


def compare(got: dict, lowest: float, highest: float, starts: int) -> dict:
    """The latest reading (from ``live.latest``) against the levels at which the recorded long spills of one overflow began."""
    x = got["level"]
    if x is None:
        return {**got, "means": f"Not known today: {got['why']}. The record of past spills does not change."}
    old = got.get("days_old")
    age = "" if old is None else f" The reading is {'less than a day' if old < 1 else '1 day' if old == 1 else f'{old} days'} old{', so the level can have moved since' if old > live.WARN else ''}."
    if not starts:
        return {**got, "means": f"The level at the start of its long spills is not on record, so there is nothing to compare this with.{age}"}
    cm = lambda v: round(100 * v)  # noqa: E731
    x, lowest, highest = cm(x), cm(lowest), cm(highest)
    began = f"in this record ({starts} {'start' if starts == 1 else 'starts'} since January 2024)."
    metres = lambda v: f"{tenth(v / 100)} m" if v >= 5 else "less than 0.1 m"  # noqa: E731
    if x < lowest:
        m = f"That is {metres(lowest - x)} below the lowest level at which a long spill began {began}"
    elif x > highest:
        m = f"That is {metres(x - highest)} above the highest level at which a long spill began {began}"
    else:
        m = f"That is within the levels at which long spills began {began}"
    return {**got, "means": m + age}


def _record(r) -> list[dict]:
    """Each long spill: its first and last day and the level that day. The record starts on 1 January 2024 and ends on 31 October 2026."""
    first, last = FIRST, DAYS - 1
    metres = lambda v: None if v is None else round(v / 100, 2)  # noqa: E731
    return [
        {"started": str(first + timedelta(a)), "stopped": None if a + n - 1 >= last else str(first + timedelta(a + n - 1)), "days": n, "level_at_start": metres(p), "level_at_stop": metres(q)}
        | ({"note": "already running when the record starts"} if a == 0 else {"note": "still running when the record ends"} if a + n - 1 >= last else {})
        for a, n, p, q in (json.loads(r.long_spell_list) if isinstance(r.long_spell_list, str) else [])
    ]


def _row(i, r) -> dict:
    return {
        "id": i, "overflow": r["name"], "company": r.company, "council": r.council, "spills_to": r.river if isinstance(r.river, str) else None, "kind": r.kind,
        "easting": int(r.e), "northing": int(r.n),
        "behaviour": r.behaviour, "why": r.why,
        "hours_of_spill": {str(y): round(float(r[f"hours_{y}"])) for y in (2024, 2025)} | {"2026 to October": round(float(r.hours_2026))},
        "long_spills": int(r.long_spills), "longest_days": int(r.longest_days),
        "spill_on_dry_winter_days_against_average": float(r.goes_on),
    } | ({"warning": r.warning} if isinstance(r.warning, str) else {}) | ({"no_borehole": r.why_no_borehole} if isinstance(r.why_no_borehole, str) else {})


def overflow(query: str, look: bool = True) -> dict:
    """One overflow by its number (``SWS00478``) or name. Several matches come back as a list to choose from."""
    o = _all()
    q = " ".join(str(query).split())
    if len(q) < 3:
        raise NotFound("Give an overflow's number, such as SWS00478, or its name.")
    if q.upper() in o.index:
        hit = o.loc[[q.upper()]]
    else:
        k = plain(q)
        hit = o[o.key == k]
        if hit.empty:
            hit = o[o.key.map(lambda n: all(w in n for w in k.split()))]
    if hit.empty:
        raise NotFound(f"no overflow in England's 2024 and 2025 returns matches {q}.")
    if len(hit) > 1:
        rows = [{"id": i, "overflow": r["name"], "council": r.council, "behaviour": r.behaviour} for i, r in hit.head(25).iterrows()]
        return {"matches": len(hit), "choose_one": rows}
    i, r = hit.index[0], hit.iloc[0]
    out = {**_row(i, r), "means": MEANING[r.behaviour]}
    if isinstance(r.borehole, str):
        out["borehole"] = _borehole(r)
        if look:
            out["borehole"]["now"] = compare(live.latest(out["borehole"]["measure"]), r.began_lowest, r.began_highest, int(r.began_known))
    if r.long_spills:
        out["long_spill_record"] = _record(r)
    out["company_says"] = r.company_reason_2025 if isinstance(r.company_reason_2025, str) else None
    if isinstance(r.beside_company, str):
        out["beside_the_company"] = r.beside_company
    out["note"] = NOTE
    return out


def near(place: str, km: float = 5.0, look: bool = True) -> dict:
    """Overflows within ``km`` of a postcode, a place or two coordinates, those that follow groundwater first."""
    if not 0 < float(km) <= 30:
        raise NotFound("km must be more than 0 and at most 30.")
    p = find(place)
    if "choose_one" in p:
        return p
    o = _all()
    d = np.hypot(o.e - p["e"], o.n - p["n"]) / 1000
    hit = o[d <= km].assign(km=d[d <= km])
    hit = hit.assign(rank=hit.behaviour.map(ORDER.index)).sort_values(["rank", "km"])
    out = {"place": p["name"], "within_km": km, "overflows": len(hit), "counts": {k: int((hit.behaviour == k).sum()) for k in ORDER}, "list": []}
    asked = {}
    for i, r in hit.head(40).iterrows():
        row = {**_row(i, r), "km_away": float(tenth(r.km))}
        if isinstance(r.borehole, str):
            row["borehole"] = _borehole(r)
            if look and r.borehole not in asked and len(asked) < 3:
                asked[r.borehole] = live.latest(row["borehole"]["measure"])
            if r.borehole in asked:
                row["borehole"]["now"] = compare(asked[r.borehole], r.began_lowest, r.began_highest, int(r.began_known))
        out["list"].append(row)
    if not len(hit):
        nearest = o.assign(km=d).sort_values("km").iloc[0]
        out["nearest"] = {"id": nearest.name, "overflow": nearest["name"], "km_away": float(tenth(nearest.km))}
    out["note"] = NOTE
    return out


def council(name: str) -> dict:
    """A county or unitary council's overflows that follow groundwater or are mixed, longest spills first."""
    o = _all()
    names = sorted(o.council.unique())
    want = name.strip().lower()
    hit = [c for c in names if c.lower() == want] or [c for c in names if want and want in c.lower()]
    if len(hit) != 1:
        raise NotFound(f"{name} is not a county or unitary council in England." + (f" Did you mean {', '.join(hit[:6])}?" if hit else " District councils are not lead local flood authorities: give the county."))
    d = o[o.council == hit[0]]
    g = d[d.behaviour.isin(["groundwater", "mixed"])].sort_values(["behaviour", "longest_days"], ascending=[True, False])
    return {
        "council": hit[0], "overflows": len(d), "counts": {k: int((d.behaviour == k).sum()) for k in ORDER},
        "follow_groundwater": [_row(i, r) | ({"borehole": _borehole(r)} if isinstance(r.borehole, str) else {}) for i, r in g.iterrows()], "note": NOTE,
    }


__all__ = ["near", "overflow", "council", "compare", "NotFound", "MEANING", "NOTE", "ORDER"]
