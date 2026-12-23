"""Long spills, recent rain, and a switch that goes on at one level and off at a lower one.

A day counts as a spilling day when the overflow spilled for at least ``HOURS`` of its 24 hours. A long spill is a stretch of spilling days that
lasts ``LONG`` days or more, with breaks of up to ``BREAK`` days inside it.

The switch follows one number each day, the "push": the borehole level in metres plus recent rain turned into metres. It goes on when the push
reaches the start level and stays on until the push falls below the stop level. Between the two it stays as it was, which is what makes a spill
that began at one level last until the water has dropped to a lower one.
"""

from __future__ import annotations

from dataclasses import dataclass

import math

import numpy as np

HOURS = 12
LONG = 14
BREAK = 3


def tenth(v: float) -> str:
    """One decimal, halves up. The page does the same sum (search.js), so the two never print different figures."""
    return f"{math.floor(v * 10 + 0.5 + 1e-9) / 10:.1f}"


def spilling(hours) -> np.ndarray:
    return np.asarray(hours) >= HOURS


def spells(days, long: int = LONG, gap: int = BREAK) -> list[tuple[int, int]]:
    """First and last day of each long spill, as positions in ``days``."""
    d = np.flatnonzero(np.asarray(days, bool))
    if not len(d):
        return []
    cut = np.flatnonzero(np.diff(d) > gap + 1)
    first, last = d[np.r_[0, cut + 1]], d[np.r_[cut, len(d) - 1]]
    return [(int(a), int(b)) for a, b in zip(first, last) if b - a + 1 >= long]


def recent_rain(rain, memory: float) -> np.ndarray:
    """Rain that has not yet drained away, in mm: each day keeps a share ``exp(-1 / memory)`` of the day before and adds its own rain.

    ``rain`` is days by places. A missing day counts as dry.
    """
    r = np.nan_to_num(np.asarray(rain, float))
    keep, out = np.exp(-1 / memory), np.empty_like(r)
    left = np.zeros(r.shape[1:])
    for t in range(len(r)):
        left = left * keep + r[t]
        out[t] = left
    return out


def switch(push, on, off, state=False) -> np.ndarray:
    """Follow the switch day by day. ``push`` is (days,) or (days, n); ``on`` and ``off`` are numbers or arrays of n. A missing push keeps the state."""
    push, on, off = np.asarray(push, float), np.asarray(on, float), np.asarray(off, float)
    n = np.broadcast_shapes(push.shape[1:], on.shape, off.shape)
    s = np.broadcast_to(np.asarray(state, bool), n).copy()
    out = np.empty((len(push),) + n, bool)
    for t in range(len(push)):
        p = push[t]
        s = np.where(np.isnan(p), s, np.where(s, p >= off, p >= on))
        out[t] = s
    return out


@dataclass
class Switch:
    on: float
    off: float
    rain_metres_per_mm: float = 0.0
    memory: float = 1.0
    wrong: float = np.nan  # share of the days used in the fit that the switch gets wrong

    def push(self, level, rain):
        """``level`` in metres and ``rain`` as ``recent_rain`` with this memory. Use level 0 for a switch that follows rain alone."""
        return np.asarray(level, float) + self.rain_metres_per_mm * np.asarray(rain, float)

    def run(self, level, rain):
        return switch(self.push(level, rain), self.on, self.off)


def pairs(push, steps: int = 40, gap: float = np.inf):
    """Start and stop levels to try, from evenly spread values of the push. Stop is never above start, nor below it by more than ``gap`` times the
    usual spread (standard deviation) of the push."""
    v = push[np.isfinite(push)]
    if len(v) < 60 or np.ptp(v) == 0:
        return None
    q = np.unique(np.quantile(v, np.linspace(0.02, 0.995, steps)))
    i, j = np.triu_indices(len(q))
    k = q[j] - q[i] <= gap * np.std(v)
    return q[j[k]], q[i[k]]  # on, off


def fit_many(pushes, days, use, steps: int = 40, gap: float = np.inf):
    """For each column of ``pushes``: the start and stop levels that get the fewest of the days in ``use`` wrong, and the share wrong.

    Days without a push are not counted. Of equally good levels, the middle one. All columns run through one pass over the days, for speed.
    """
    pushes, y = np.asarray(pushes, float), np.asarray(days, bool)
    ok = np.asarray(use, bool)[:, None] & np.isfinite(pushes)
    tried = [pairs(pushes[ok[:, m], m], steps, gap) for m in range(pushes.shape[1])]
    out = [(np.nan, np.nan, np.inf)] * len(tried)
    if all(t is None for t in tried):
        return out
    owner = np.concatenate([np.full(len(t[0]), m) for m, t in enumerate(tried) if t is not None])
    on, off = (np.concatenate([t[k] for t in tried if t is not None]) for k in (0, 1))
    state, wrong = np.zeros(len(on), bool), np.zeros(len(on), int)
    for t in range(np.flatnonzero(use)[-1] + 1):
        p, counted = pushes[t], ok[t]
        if len(p) > 1:
            p, counted = p[owner], counted[owner]
        state = np.where(np.isnan(p), state, np.where(state, p >= off, p >= on))
        wrong += (state != y[t]) & counted
    for m in np.unique(owner):
        mine = np.flatnonzero(owner == m)
        w = wrong[mine]
        best = mine[np.flatnonzero(w == w.min())]
        k = best[len(best) // 2]
        out[m] = (float(on[k]), float(off[k]), float(wrong[k] / ok[:, m].sum()))
    return out


RAIN_SHARES = (0.0, 0.25, 0.5, 1.0, 2.0)


def fit_rain(rains: dict, days, use, gap: float = np.inf) -> Switch:
    """The best switch that follows rain alone. ``rains`` maps a memory in days to that running total of rain."""
    best = Switch(np.nan, np.nan, 1.0, wrong=np.inf)
    for memory, (on, off, wrong) in zip(rains, fit_many(np.column_stack(list(rains.values())), days, use, gap=gap)):
        if wrong < best.wrong:
            best = Switch(on, off, 1.0, memory, wrong)
    return best


def fit_level(levels, rains: dict, days, use, shares=RAIN_SHARES, gap: float = np.inf, keep: int = 4) -> tuple[Switch, int]:
    """The best switch over several boreholes, and which one. ``levels`` is days by boreholes, nearest first.

    The boreholes are first compared on their level alone. The best ``keep`` of them are then tried with rain added. A tie goes to the nearer one.
    """
    enough = (use[:, None] & np.isfinite(levels)).sum(axis=0) >= 0.8 * use.sum()
    alone = np.array([w if e else np.inf for (_, _, w), e in zip(fit_many(levels, days, use, 20, gap), enough)])
    trials = []  # borehole, memory, metres of level that a millimetre of rain is worth
    for j in sorted(np.argsort(alone, kind="stable")[:keep]):
        if not np.isfinite(alone[j]):
            continue
        ok = use & np.isfinite(levels[:, j])
        for memory, r in rains.items():
            for share in shares:
                if share > 0 or memory == next(iter(rains)):
                    trials.append((j, memory, share * np.nanstd(levels[ok, j]) / max(np.std(r[ok]), 1e-9)))
    best, which = Switch(np.nan, np.nan, wrong=np.inf), -1
    if trials:
        found = fit_many(np.column_stack([levels[:, j] + per_mm * rains[m] for j, m, per_mm in trials]), days, use, gap=gap)
        for (j, memory, per_mm), (on, off, wrong) in zip(trials, found):
            if wrong < best.wrong - 1e-9:
                best, which = Switch(on, off, float(per_mm), memory, wrong), int(j)
    return best, which


FEW = 10  # spill days in the record, or dry winter days: with fewer, nothing is said
GOES_ON, SOME = 0.5, 0.3
FOLLOWS = 0.5


HALF, MOST = 50, 80  # percent of the year a monitor must have worked, for "hardly spills" to mean anything, and to go without a warning


def no_record(worked_2024, worked_2025) -> bool:
    """True when the monitor worked under half of the time, or for an unknown time, in both annual returns."""
    return not worked_2024 >= HALF and not worked_2025 >= HALF  # an unknown time (NaN) is not at least a half


def behaviour(spill_days, long_spills, dry_winter_days, goes_on, follows) -> str:
    """The word for one overflow.

    ``goes_on``: hours of spill on a dry winter day as a share of hours on an average winter day (November to April). Rain gives about 0. A sewer that
    fills with groundwater goes on spilling for days after the rain, which gives 0.5 to 1.
    ``follows``: the share of its days with a spill of 12 hours that the best borehole level nearby accounts for, after taking off the days it gets
    wrong the other way. None when there is no borehole in reach or no long spill to fit.
    """
    if spill_days < FEW:
        return "hardly spills"
    if dry_winter_days < FEW:
        return "not clear"
    if goes_on < SOME:
        return "rain"
    if not long_spills or follows is None or np.isnan(follows) or follows < FOLLOWS:
        return "not clear"
    return "groundwater" if goes_on >= GOES_ON else "mixed"
