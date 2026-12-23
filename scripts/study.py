"""What the test and the answers share: which overflows, which places are held out, and how each method is fitted and scored."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sewer_groundwater import tables  # noqa: E402
from sewer_groundwater.model import FEW, Switch, behaviour, fit_level, fit_rain, recent_rain, spells, spilling, switch  # noqa: E402, F401

SQUARE = 25_000  # metres; places are held out by whole squares
HELD_SHARE, SEED = 0.3, 20261223
TRAIN = ("2024-01-01", "2025-10-31")
TEST = ("2025-11-01", "2026-04-30")  # the wet season that nothing was fitted to
INNER_TRAIN = ("2024-01-01", "2024-10-31")
INNER_TEST = ("2024-11-01", "2025-04-30")
RECENT = (2, 5, 10)  # days of memory for "recent rain"
LONGER = (20, 40, 90)  # and for a rain total that remembers a season
# When a borehole and its levels may be given. Fixed after a review and before anyone had counted who passes; see "Added later" in docs/METHOD.md.
WINTERS = {"January to April 2024": ("2024-01-01", "2024-04-30"), "winter 2024 to 2025": ("2024-11-01", "2025-04-30"), "winter 2025 to 2026": ("2025-11-01", "2026-04-30")}
MOVE = 0.5  # metres the fitted start level may move when a winter is left out
BETTER = 0.05  # how many more days in a hundred the levels must get right than "never"
SPILLS = 2  # long spills there must be


def between(days, span):
    return np.asarray((days >= span[0]) & (days <= span[1]))


def winter(days):
    return np.asarray(days.month.isin([11, 12, 1, 2, 3, 4]))


def goes_on(hours, dry, days):
    """Hours of spill on dry winter days as a share of hours on all winter days, and how many dry winter days there were, for each overflow."""
    w = winter(days)
    h, d = hours[w], dry[w]
    n = d.sum(axis=0)
    with np.errstate(all="ignore"):
        return (h * d).sum(axis=0) / np.maximum(n, 1) / h.mean(axis=0), n


def settings() -> dict:
    """What scripts/choose_settings.py found best."""
    best = json.loads((ROOT / "results/settings.json").read_text())["best"]
    gap = lambda m: np.inf if best[m]["gap"] is None else best[m]["gap"]  # noqa: E731
    return {"radius": best["level_and_rain"]["radius_km"] * 1000, "most": 25, "gap": gap("level_and_rain"), "rain_gap": gap("recent_rain")}


class Study:
    def __init__(self, radius: float = 20_000, most: int = 15, memories=(5, 10), shares=(0.0, 0.25, 0.5, 1.0, 2.0), gap=np.inf, rain_gap=np.inf, last=None, also=()):
        s = tables.series()
        self.days = s["days"]
        cut = len(self.days) if last is None else int(between(self.days, ("2000-01-01", last)).sum())
        self.days, self.hours = self.days[:cut], s["hours"][:cut]
        self.level, self.dry = s["level"][:cut], s["dry"][:cut]
        lead = s["rain_lead"]
        rain = s["rain"][: lead + cut]
        self.rain = rain[lead:]
        self.totals = {m: recent_rain(rain, m)[lead:].astype(np.float32) for m in sorted(set(RECENT + LONGER + tuple(memories) + tuple(also)))}
        self.spill = spilling(self.hours)
        self.o = tables.overflows().loc[s["overflows"]]
        self.b = tables.boreholes().loc[s["boreholes"]]
        self.radius, self.most, self.memories, self.shares, self.gap, self.rain_gap = radius, most, memories, shares, gap, rain_gap
        square = (self.o.e // SQUARE).astype(int) * 1000 + (self.o.n // SQUARE).astype(int)
        self.square = square.to_numpy()
        # drawn from the squares with a long spill before the test, so that data added later cannot change the draw
        before = between(self.days, TRAIN)
        u = np.unique(self.square[[len(spells(self.spill[before, i])) > 0 for i in range(len(self.o))]])
        self.squares = len(u)
        held = np.random.default_rng(SEED).choice(u, int(round(HELD_SHARE * len(u))), replace=False)
        self.held = np.isin(self.square, held)
        tree = cKDTree(self.b[["e", "n"]].to_numpy(float))
        far, near = tree.query(self.o[["e", "n"]].to_numpy(float), k=min(60, len(self.b)))
        self.near = [n[f <= radius][:most] for f, n in zip(far, near)]

    def usable(self, span):
        """Overflows with a long spill in the span, a borehole in reach, a monitor that worked and one agreed place."""
        t = between(self.days, span)
        long = np.array([len(spells(self.spill[t, i])) > 0 for i in range(len(self.o))])
        reach = np.array([len(n) > 0 for n in self.near])
        working = (self.o[["monitor_working_2024", "monitor_working_2025"]].min(axis=1) >= 90).to_numpy()
        return {"long_spill": long, "borehole": reach, "monitor": working, "place": (self.o.moved_m <= 1000).to_numpy()}

    def fit_one(self, i, use, methods=("recent_rain", "any_rain", "level_and_rain", "level_alone", "nearest_level_alone")):
        """Each method for one overflow, fitted on the days in ``use``: the switch, and the borehole it follows (None for rain)."""
        y, cand, out = self.spill[:, i], self.near[i], {}
        x = self.level[:, cand]
        rains = {m: self.totals[m][:, i] for m in self.memories}
        for name in methods:
            if name == "recent_rain":
                out[name] = (fit_rain({m: self.totals[m][:, i] for m in RECENT}, y, use, self.rain_gap), None)
            elif name == "any_rain":
                out[name] = (fit_rain({m: self.totals[m][:, i] for m in RECENT + LONGER}, y, use, self.rain_gap), None)
            else:
                shares = self.shares if name == "level_and_rain" else (0.0,)
                s, j = fit_level(x[:, :1] if name == "nearest_level_alone" else x, rains, y, use, shares, self.gap)
                out[name] = (s, int(cand[j]) if j >= 0 else -1)
        return out

    def behaviours(self, use, fits: dict) -> pd.DataFrame:
        """The word for each overflow from the days in ``use`` alone. ``fits`` maps its position to the result of ``fit_one``, if it has one."""
        ratio, dry_days = goes_on(self.hours[use], self.dry[use], self.days[use])
        out = []
        for i in range(len(self.o)):
            y = self.spill[use, i]
            follows = 1 - fits[i]["level_alone"][0].wrong / y.mean() if i in fits and y.any() else None
            word = behaviour((self.hours[use, i] > 0).sum(), len(spells(y)), dry_days[i], ratio[i], follows)
            out.append({"behaviour": word, "goes_on": ratio[i], "dry_winter_days": int(dry_days[i]), "follows": follows})
        return pd.DataFrame(out, index=self.o.index)

    def steady(self, i, use, fit) -> dict:
        """May the borehole and the levels of ``fit`` be given? ``fit`` is the level_and_rain result for the days in ``use``.

        Three things must hold: each winter left out in turn gives the same borehole and nearly the same start level, the levels are right on more days
        than "never", and there are two long spills or more. If the days that are left hold no long spill, there is nothing to fit, and it does not hold.
        """
        s, j = fit
        y, move, other, empty = self.spill[:, i], 0.0, [], []
        for name, span in WINTERS.items():
            rest = use & ~between(self.days, span)
            if rest.sum() == use.sum():
                continue
            if not spells(y & rest):
                empty.append(name)
                continue
            t, k = self.fit_one(i, rest, ("level_and_rain",))["level_and_rain"]
            if k != j:
                other.append(name)
            else:
                move = max(move, abs(t.on - s.on))
        more = float((y[use].mean() - (self.run(i, s, j) != y)[use].mean()))
        n = len(spells(y & use))
        why = "few spills" if n < SPILLS else "nothing left" if empty else "other borehole" if other else "level moves" if move > MOVE else "no better" if more < BETTER else ""
        return {"steady": not why, "why_not": why, "long_spills": n, "other_borehole_without": other, "no_long_spill_without": empty, "start_moves_m": move, "more_days_right": more}

    def run(self, i, s: Switch, j):
        r = self.totals[s.memory][:, i] if s.memory in self.totals else 0
        if not np.isfinite(s.on):
            return np.zeros(len(self.days), bool)
        return s.run(0 if j is None else self.level[:, j], r)


def dates(days, span):
    """First day and last day of the long spills in a season. None when there is none."""
    t = np.flatnonzero(span)
    s = spells(days[t[0] :][: len(t)])
    return (s[0][0], s[-1][1], sum(b - a + 1 for a, b in s)) if s else None


def score(truth, guess) -> dict:
    """``truth`` and ``guess`` are days by overflows."""
    hit, miss, false = (truth & guess).sum(axis=0), (truth & ~guess).sum(axis=0), (~truth & guess).sum(axis=0)
    return {"hit": hit, "miss": miss, "false": false, "wrong": miss + false}


def summary(s: dict, pick=None) -> dict:
    s = s if pick is None else {k: v[pick] for k, v in s.items()}
    h, m, f = (s[k].sum() for k in ("hit", "miss", "false"))
    return {"days_wrong": float(s["wrong"].mean()), "caught": float(h / max(h + m, 1)), "right_when_said": float(h / max(h + f, 1)), "overlap": float(h / max(h + m + f, 1))}
