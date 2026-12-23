"""Fit the whole record and write what the tool says about each overflow.

    python scripts/build_answers.py

Run after build_data.py and evaluate.py. Same method and settings as the test, but on every day from January 2024 to October 2026. A borehole is
named only where it holds when any one winter is left out (Study.steady), and with it comes the record of past spills, not the levels fitted here: those
did not work as a forecast in the test. Writes data/answers.csv.gz, results/fitted_levels.csv (for checking only) and "borehole_given" in
results/metrics.json.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from study import FEW, ROOT, Study, behaviour, settings, spells, tables
from sewer_groundwater.model import BREAK, MOST, no_record, tenth

GIVEN = ("groundwater", "mixed")
LONG_AGO = 30  # days: a spill this long may have groundwater in it, whatever the word


def many(n, one, more=None):
    return f"{n:,} {one if n == 1 else more or one + 's'}"


def says_groundwater(r) -> bool:
    return isinstance(r.company_reason_2025, str) and "gw inundation" in r.company_reason_2025.lower()


def reason(r, loose=False) -> str:
    """What was measured. ``loose``: a borehole level with rain tells the spilling days hardly better than "never" does. Nothing here says when a spill stops, because the word does not rest on that."""
    dry = f"on dry winter days it spilled {100 * r.goes_on:.0f}% as long as on an average winter day"
    long = f"{many(r.long_spills, 'long spill')} (14 days or more, with breaks of up to {BREAK} days), the longest {r.longest_days} days" if r.long_spills else "no spill of 14 days or more"
    went = "it came" if r.long_spills == 1 else "they came"
    if r.behaviour == "no working record":
        return "Its monitor worked under half of the time, or for an unknown time, in both 2024 and 2025. So few recorded spills say nothing about how often it spills."
    if r.behaviour == "hardly spills":
        return f"It spilled on {many(r.spill_days, 'day')} from January 2024 to October 2026."
    if r.behaviour == "rain":
        maybe = "" if r.longest_days < LONG_AGO else " Groundwater may be part of a spill that long" + (", and the company gives groundwater as its reason." if says_groundwater(r) else ".")
        return f"It spills mostly in wet weather: {dry}. It had {long}.{maybe}"
    if r.behaviour in GIVEN:
        if loose:
            return f"It {'partly goes on' if r.behaviour == 'mixed' else 'goes on spilling'} in dry weather: {dry}. It had {long}. The link with groundwater is loose here: with the borehole that fits best, level and rain tell its spilling days hardly better than saying it never spills."
        return f"It {'partly goes on' if r.behaviour == 'mixed' else 'goes on spilling'} in dry weather: {dry}. It had {long}, and {went} when groundwater in the area was high."
    if r.dry_winter_days < FEW:
        return "There were too few dry winter days in its record to tell rain from groundwater."
    if not r.long_spills:
        return f"Some of its spilling is in dry weather: {dry}. But it had {long}, so there is nothing to compare with a borehole."
    start = f"It goes on spilling in dry weather: {dry}. It had {long}. "
    if np.isnan(r.follows):
        return start + "But no open borehole within 20 km has a full enough record to compare. It can be groundwater, a blockage, a pump that failed, or a monitor that stuck."
    return start + "But no open borehole within 20 km follows it. It can still be groundwater, or a blockage, a pump that failed, or a monitor that stuck."


def loose_link(c: dict) -> bool:
    """Level and rain together are right on fewer than 5 more days in 100 than saying it never spills, even with the borehole that fits best."""
    return not c["more_days_right"] >= 0.05


def no_borehole(why: str, c: dict) -> str:
    """Why no borehole is named for an overflow whose spills go with groundwater."""
    start = "No single borehole can be named, because " if loose_link(c) else "Its spills go with the groundwater level in the area, but no single borehole can be named, because "
    if why == "few spills":
        return start + "it had only one long spill."
    if why == "nothing left":
        return start + f"without {c['no_long_spill_without'][0]} there is no long spill left to check it on."
    if why == "other borehole":
        return start + "another one wins when a winter is left out."
    if why == "level moves":
        return start + "the level that fits its spills moves by more than half a metre when a winter is left out."
    return start + "its level tells the spilling days hardly better than saying it never spills."


def begun(r) -> list[int]:
    """The borehole's level, in cm, on the first day of each long spill whose start is on record."""
    return [p for _, _, p, _ in json.loads(r.long_spell_list) if p is not None]


def record(r) -> str:
    """The levels at which the recorded long spills really began."""
    at = begun(r)
    if not at:
        return "The level there at the start of its long spills is not on record."
    if len(at) == 1:
        return f"The one long spill whose start is on record began with the level there at {tenth(at[0] / 100)} m above sea level."
    low, high = tenth(min(at) / 100), tenth(max(at) / 100)
    return f"The {len(at)} long spills whose start is on record began with the level there at {low if low == high else f'{low} to {high}'} m above sea level."


def beside(r) -> str | None:
    """A line for when the company's reason and the record point different ways."""
    if not isinstance(r.company_reason_2025, str):
        return None
    if says_groundwater(r) and r.behaviour == "rain":
        return "That means groundwater. Both can be true: high groundwater leaves less room in the pipe, so rain makes it spill sooner."
    if "infiltration" in r.company_reason_2025.lower() and r.behaviour in GIVEN:
        return "By the Environment Agency's definition, that reason takes in groundwater as well as surface water."
    if not says_groundwater(r) and r.behaviour in GIVEN:
        return "The company gives another reason. Our word only says how the spills behave, not what the cause is."
    return None


def sureness(score, days) -> str:
    """What the named borehole and its record are worth, with the score of those that held up before the test winter."""
    passed, others = score["steady_both"], score["not_steady_both"]
    wrong = lambda q: f"{q['methods']['level_and_rain']['days_wrong']:.0f}"  # noqa: E731
    return (
        "The same borehole is found when any one winter is left out. The levels are a record of past spills. They did not work as a forecast in our test: "
        f"{passed['overflows']} overflows had a borehole that held up like this before the test winter, and our method was wrong on {wrong(passed)} of its {days} days there, against {wrong(others)} at the other {others['overflows']}."
    )


def warning(r) -> str | None:
    """Doubts about the monitor or the place, for every word."""
    out, years = [], {2024: r.monitor_working_2024, 2025: r.monitor_working_2025}
    if r.behaviour != "no working record":
        low = [f"{v:.0f}% of the time in {y}" for y, v in years.items() if v < MOST]
        if low:
            out.append(f"Its monitor worked only {' and '.join(low)}, so spills may be missing.")
        unknown = [str(y) for y, v in years.items() if not v >= 0]
        if unknown:
            out.append(f"How much of the time its monitor worked in {' and '.join(unknown)} is not on record.")
    if r.longest_days > 365:
        out.append("One spill lasted more than a year, which can also be a monitor that stuck.")
    if r.moved_m > 1000:
        out.append("The company gave places more than 1 km apart for it in 2024 and 2025.")
    return " ".join(out) or None


def main():
    st = Study(**settings())
    every = np.ones(len(st.days), bool)
    fits = {i: st.fit_one(i, every, ("level_and_rain", "level_alone")) for i in range(len(st.o)) if len(st.near[i])}
    words = st.behaviours(every, fits)
    o = tables.overflows()
    a = pd.DataFrame(index=o.index)
    a["behaviour"] = [behaviour(r.spill_days, r.long_spills, r.dry_winter_days, r.goes_on, None) for r in o.itertuples()]
    a.loc[words.index, "behaviour"] = words.behaviour
    dead = np.array([no_record(r.monitor_working_2024, r.monitor_working_2025) for r in o.itertuples()])
    a.loc[(a.behaviour == "hardly spills") & dead, "behaviour"] = "no working record"
    a["follows"] = words.follows.astype(float).replace(-np.inf, np.nan).round(2).reindex(o.index)
    rows, checks, fitted = {}, {}, {}
    for i, k in enumerate(st.o.index):
        spill, days = st.spill[:, i], st.days
        given, keeps = words.behaviour.iloc[i] in GIVEN, False
        if given:
            s, j = fits[i]["level_and_rain"]
            checks[k] = c = st.steady(i, every, (s, j))
            keeps = c["steady"]
        z = st.level[:, j] if keeps else np.full(len(days), np.nan)
        at = lambda t: None if np.isnan(z[t]) else int(round(100 * float(z[t])))  # noqa: E731, B023
        rows[k] = {"long_spell_list": json.dumps([[p, q - p + 1, at(p) if p else None, at(q) if q < len(days) - 1 else None] for p, q in spells(spill)], separators=(",", ":"))}
        if given:
            far = round(float(np.hypot(st.o.e.iloc[i] - st.b.e.iloc[j], st.o.n.iloc[i] - st.b.n.iloc[j])) / 1000, 1)
            rows[k] |= {"shown_borehole": st.b.index[j], "shown_km": far, "why_no_borehole": None if keeps else no_borehole(c["why_not"], c), "no_borehole_code": c["why_not"] or None}
        if keeps:
            wrong = (st.run(i, s, j) != spill).mean()
            rows[k] |= {"borehole": st.b.index[j], "borehole_km": far}
            fitted[k] = {"start_level": round(s.on, 2), "stop_level": round(s.off, 2), "days_right": round(1 - wrong, 3), "days_right_never": round(1 - spill.mean(), 3)}
    a = a.join(pd.DataFrame.from_dict(rows, orient="index"))
    m = json.loads((ROOT / "results/metrics.json").read_text())
    full = o.join(a)
    kept = [isinstance(r.borehole, str) for r in full.itertuples()]
    a["began_lowest"] = [min(begun(r)) / 100 if k and begun(r) else np.nan for r, k in zip(full.itertuples(), kept)]
    a["began_highest"] = [max(begun(r)) / 100 if k and begun(r) else np.nan for r, k in zip(full.itertuples(), kept)]
    a["began_known"] = pd.array([len(begun(r)) if k else pd.NA for r, k in zip(full.itertuples(), kept)], dtype="Int64")
    loose = {k for k, c in checks.items() if loose_link(c)}
    a["why"] = [reason(r, r.Index in loose) for r in full.itertuples()]
    a["record"] = [record(r) if k else None for r, k in zip(full.itertuples(), kept)]
    a["how_sure"] = [sureness(m["added_later"]["steady_before_the_winter"], m["test_days"]) if k else None for k in kept]
    a["beside_company"] = [beside(r) for r in full.itertuples()]
    a["warning"] = [warning(r) for r in full.itertuples()]
    a.to_csv(ROOT / "data/answers.csv.gz", compression={"method": "gzip", "mtime": 0})

    f = pd.DataFrame.from_dict(fitted, orient="index").join(a[["began_lowest", "began_highest", "began_known"]])
    f.rename_axis("id").to_csv(ROOT / "results/fitted_levels.csv")
    c = pd.DataFrame(checks.values(), index=checks.keys())
    same = c.other_borehole_without.map(len) == 0
    m["borehole_given"] = {
        "groundwater_or_mixed": len(c), "given": int(c.steady.sum()), "loose_link": len(loose), "given_groundwater": int((a.behaviour[c.index][c.steady] == "groundwater").sum()),
        "fitted_start_level": {"with_a_recorded_start": int((f.began_known > 0).sum()), "outside_the_recorded_range": int(((f.start_level < f.began_lowest) | (f.start_level > f.began_highest)).sum())},
        "not_given_because": {k: int(v) for k, v in c.why_not[~c.steady].value_counts().items()},
        "each_limit_alone": {"same_borehole_in_all_fits": int((same & (c.no_long_spill_without.map(len) == 0)).sum()),
                             "same_borehole_and_start_within_half_a_metre": int((same & (c.no_long_spill_without.map(len) == 0) & (c.start_moves_m <= 0.5)).sum()),
                             "five_more_days_in_a_hundred_right_than_never": int((c.more_days_right >= 0.05).sum()), "two_long_spills": int((c.long_spills >= 2).sum())},
        "another_borehole_without": {w: int(c.other_borehole_without.map(lambda v: w in v).sum()) for w in ("January to April 2024", "winter 2024 to 2025", "winter 2025 to 2026")},
        "no_long_spill_without": {w: int(c.no_long_spill_without.map(lambda v: w in v).sum()) for w in ("January to April 2024", "winter 2024 to 2025", "winter 2025 to 2026")},
    }
    (ROOT / "results/metrics.json").write_text(json.dumps(m, indent=1))
    print(a.behaviour.value_counts().to_dict(), json.dumps(m["borehole_given"], indent=1))


if __name__ == "__main__":
    main()
