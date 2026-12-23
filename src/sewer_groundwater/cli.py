"""Command line: sewer-groundwater near | overflow | council"""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .model import tenth
from .tool import NotFound, council, near, overflow


def _spill(h: dict) -> str:
    return ", ".join(f"{y}: {v:,}" for y, v in h.items())


def _level(b: dict) -> str:
    return f"{b['name']}, {b['km_away']} km away. {b['in_words']}"


def _bore(m: dict) -> str:
    """The borehole and its level when long spills began, or why there is none, for an overflow that goes with groundwater."""
    return f"{_level(m['borehole'])} {_now(m['borehole'].get('now'))}".rstrip() if "borehole" in m else m.get("no_borehole", "")


def _longest(m: dict) -> str:
    return f"longest spill {m['longest_days']} days" if m["longest_days"] else "no long spill"


def _now(n: dict | None) -> str:
    if not n:
        return ""
    if n["level"] is None:
        return n["means"]
    return f"On {n['date']} it stood at {tenth(n['level'])} m. {n['means']}"


def _one(r: dict) -> None:
    print(f"{r['overflow']} ({r['id']}), {r['company']}, {r['council']}")
    print(f"Behaves like: {r['behaviour'].upper()}. {r['why']}")
    print(f"Hours of spill: {_spill(r['hours_of_spill'])}.")
    if r.get("warning"):
        print("Warning: " + r["warning"])
    if "no_borehole" in r:
        print("Borehole: none. " + r["no_borehole"])
    if "borehole" in r:
        print("Borehole that its long spills follow: " + _level(r["borehole"]))
        if r["borehole"].get("now"):
            print("Now: " + _now(r["borehole"]["now"]))
        print(r["borehole"]["how_sure"])
    if r.get("long_spill_record"):
        named = "borehole" in r
        print(f"  {'Long spill started':<20}{'stopped':<14}{'days':>6}" + (f"{'level at start':>16}{'at stop':>10}" if named else ""))
        for s in r["long_spill_record"]:
            a, b = ("-" if v is None else f"{tenth(v)} m" for v in (s["level_at_start"], s["level_at_stop"]))
            print(f"  {s['started']:<20}{s['stopped'] or 'still on':<14}{s['days']:>6}" + (f"{a:>16}{b:>10}" if named else ""))
    if r.get("company_says"):
        print(f"Reason the company gives in its 2025 return: {r['company_says']}. {r.get('beside_the_company', '')}".rstrip())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sewer-groundwater", description="Is a sewer overflow in England filling with groundwater or with rain?")
    ap.add_argument("--version", action="version", version=__version__)
    ap.add_argument("--json", action="store_true", help="print the full answer as JSON")
    either = argparse.ArgumentParser(add_help=False)
    either.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    either.add_argument("--no-live", action="store_true", help="do not ask the live borehole service")
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("near", help="overflows near a postcode, a place or 'lat, lon'", parents=[either])
    n.add_argument("place")
    n.add_argument("--km", type=float, default=5.0)
    o = sub.add_parser("overflow", help="one overflow, by number or name", parents=[either])
    o.add_argument("query")
    c = sub.add_parser("council", help="the overflows in a county or unitary council whose long spills go with groundwater", parents=[either])
    c.add_argument("name")
    a = ap.parse_args(argv)
    try:
        look = not a.no_live
        r = near(a.place, a.km, look) if a.cmd == "near" else overflow(a.query, look) if a.cmd == "overflow" else council(a.name)
    except NotFound as e:
        print(str(e)[0].upper() + str(e)[1:], file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
        return 0
    if "choose_one" in r:
        print(f"{r['matches']} match. Say which:")
        for m in r["choose_one"]:
            print("  " + (m if isinstance(m, str) else f"{m['id']}  {m['overflow']}, {m['council']} ({m['behaviour']})"))
        return 0
    if a.cmd == "overflow":
        _one(r)
    elif a.cmd == "near":
        said = ", ".join(f"{v} {k}" for k, v in r["counts"].items() if v)
        print(f"{r['overflows']} overflow{'' if r['overflows'] == 1 else 's'} within {r['within_km']:g} km of {r['place']}" + (f": {said}." if said else "."))
        if "nearest" in r:
            print(f"The nearest is {r['nearest']['overflow']} ({r['nearest']['id']}), {r['nearest']['km_away']} km away.")
        for m in r["list"]:
            print(f"  {m['km_away']:>5} km  {m['id']:<10} {m['overflow'][:44]:<45} {m['behaviour']:<18} {_longest(m)}")
            if _bore(m):
                print(f"            {_bore(m)}")
            if m.get("warning"):
                print(f"            Warning: {m['warning']}")
        if len(r["list"]) < r["overflows"]:
            print(f"  The first {len(r['list'])} are shown. Use a smaller --km for the rest.")
    else:
        said = ", ".join(f"{v} {k}" for k, v in r["counts"].items() if v)
        print(f"{r['council']}: {r['overflows']} overflows: {said}.")
        for m in r["follow_groundwater"]:
            print(f"  {m['id']:<10} {m['overflow'][:44]:<45} {m['behaviour']:<12} {_longest(m)}. {_bore(m)}")
    if a.cmd != "overflow":
        for said in {m["borehole"]["how_sure"] for m in r.get("list", r.get("follow_groundwater", [])) if "borehole" in m}:  # the same words for all of them, so once
            print("About the named boreholes: " + said)
    print(r["note"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
