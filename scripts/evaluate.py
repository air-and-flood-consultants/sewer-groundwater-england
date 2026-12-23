"""The test on the wet season of November 2025 to April 2026, which nothing was fitted to.

    python scripts/evaluate.py

Fits every method on January 2024 to October 2025, runs it through the test winter and counts the days it gets wrong. Overflows in the held-out
squares had no part in choosing a setting or a rule. Ranges come from drawing whole 25 km squares again and again, not days.
Writes results/metrics.json and results/by_overflow.csv.

``added_later`` in metrics.json came after a review had seen the first scores: four more rivals, and the score of the overflows whose borehole and
levels were steady before the test winter. The method that was tested did not change.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from study import HELD_SHARE, LONGER, RECENT, ROOT, SEED, SQUARE, TEST, TRAIN, Study, between, fit_level, score, settings, spells, summary, tables

BEFORE = ("2024-11-01", "2025-04-30")  # the same dates a year earlier
METHODS = ("level_and_rain", "level_alone", "nearest_level_alone", "recent_rain", "any_rain")
LAGS = (1, 7, 14, 28)
DRAWS = 2000
SEASON = 180  # one more memory, in days, for the regression on rain


def rounded(x, n=3):
    if isinstance(x, dict):
        return {k: rounded(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rounded(v, n) for v in x]
    return round(float(x), n) if isinstance(x, (float, np.floating)) else int(x) if isinstance(x, np.integer) else x


def ranges(scores: dict, square, pick, draws=DRAWS):
    """90% ranges of the days wrong per overflow, and of the difference from the method used, by drawing squares."""
    rng = np.random.default_rng(1)
    squares = np.unique(square[pick])
    member = [pick[square[pick] == s] for s in squares]
    n = np.array([len(m) for m in member])
    wrong = {k: np.array([v["wrong"][m].sum() for m in member]) for k, v in scores.items()}
    draw = rng.integers(0, len(squares), (draws, len(squares)))
    mean = {k: w[draw].sum(axis=1) / n[draw].sum(axis=1) for k, w in wrong.items()}
    pct = lambda x: [round(float(v), 1) for v in np.percentile(x, [5, 95])]  # noqa: E731
    return {k: {"days_wrong_90pct": pct(v), "more_than_ours_90pct": pct(v - mean["level_and_rain"])} for k, v in mean.items()}


def turning_points(truth, guess):
    """How far out the first start and the last stop of the season's long spills are, in days, where both have one."""
    out = {"had_long_spill": 0, "both": 0, "said_none": 0, "said_one_that_did_not_come": 0, "start": [], "stop": []}
    for t, g in zip(truth.T, guess.T):
        a, b = spells(t), spells(g)
        out["had_long_spill"] += bool(a)
        out["said_none"] += bool(a) and not b
        out["said_one_that_did_not_come"] += bool(b) and not a
        if a and b:
            out["both"] += 1
            out["start"].append(b[0][0] - a[0][0])
            out["stop"].append(b[-1][1] - a[-1][1])
    for k in ("start", "stop"):
        d = np.abs(np.array(out[k]))
        out[k] = {"middle_error_days": float(np.median(d)) if len(d) else None, "within_7_days": float((d <= 7).mean()) if len(d) else None,
                  "within_14_days": float((d <= 14).mean()) if len(d) else None, "middle_signed": float(np.median(np.array(out[k]))) if len(d) else None} if len(d) else None
    return out


def looking_ahead(study, i, s, j, test, lag):
    """What the switch says ``lag`` days ahead when it knows whether the overflow is spilling today and today's level and rain: a spill that is on
    stays on unless the push is under the stop level, one that is off starts only if the push is at the start level."""
    t = np.flatnonzero(test) - lag
    push = s.push(study.level[:, j], study.totals[s.memory][:, i])
    push = pd.Series(push).ffill().to_numpy()[t]
    return np.where(study.spill[t, i], push >= s.off, push >= s.on)


def regression(x, y, use, rounds=60):
    """Logistic regression with a mild pull towards zero (sum of squares, weight 1/2), fitted by Newton's method. Says yes from one half on."""
    a = np.column_stack([np.ones(len(x)), x])
    b, pull = np.zeros(a.shape[1]), np.r_[0.0, np.ones(x.shape[1])]
    for _ in range(rounds):
        p = 1 / (1 + np.exp(-np.clip(a[use] @ b, -30, 30)))
        step = np.linalg.solve((a[use] * (p * (1 - p))[:, None]).T @ a[use] + np.diag(pull + 1e-9), a[use].T @ (y[use] - p) - pull * b)
        b += step * min(1.0, 5 / max(np.abs(step).max(), 1e-12))
        if np.abs(step).max() < 1e-8:
            break
    return a @ b >= 0


def later_rivals(st, i, use, test):
    """Four rivals a reviewer asked for, for one overflow, on every day of the record."""
    y, x = st.spill[:, i], st.level[:, st.near[i]]
    rains = {m: st.totals[m][:, i] for m in st.memories}
    full = np.isfinite(x[use]).mean(axis=0) >= 0.8
    x, out = x[:, full], {}
    never = np.zeros(len(y), bool)
    with np.errstate(all="ignore"):
        z = (x - np.nanmean(x[use], axis=0)) / np.nanstd(x[use], axis=0)  # each borehole in its own usual spreads, so that all count the same
        average = np.where(np.isfinite(z).any(axis=1), np.nansum(z, axis=1) / np.maximum(np.isfinite(z).sum(axis=1), 1), np.nan)
    for name, level in (("average_level_and_rain", average), ("nearest_level_and_rain", x[:, 0] if x.shape[1] else None)):
        if not x.shape[1]:
            out[name] = never
            continue
        s, j = fit_level(level[:, None], rains, y, use, st.shares, st.gap)
        out[name] = s.run(level, rains[s.memory]) if j >= 0 else never
    f = np.column_stack([st.totals[m][:, i] for m in (*RECENT, *LONGER, SEASON)])
    f = (f - f[use].mean(axis=0)) / (f[use].std(axis=0) + 1e-9)
    out["regression_on_rain"] = regression(np.column_stack([f, np.sqrt(np.clip(f + 2, 0, None))]), y, use) if 0 < y[use].sum() < use.sum() else never
    day, same = st.days.strftime("%m-%d").to_numpy(), never.copy()
    for t in np.flatnonzero(test):
        same[t] = y[use & (day == day[t])].any()
    out["same_days_in_either_winter"] = same
    return out


def main(last=None, out_file="metrics.json"):
    chosen = settings()
    st = Study(**chosen, last=last, also=(SEASON,))
    train, test = between(st.days, TRAIN), between(st.days, TEST)
    before = between(st.days, BEFORE)
    u = st.usable(TRAIN)
    pick = np.flatnonzero(u["long_spill"] & u["borehole"] & u["monitor"] & u["place"])
    out = {
        "record": [str(st.days[0].date()), str(st.days[-1].date())], "fitted_on": TRAIN, "tested_on": TEST, "test_days": int(test.sum()),
        "held_out": {"square_km": SQUARE // 1000, "share": HELD_SHARE, "seed": SEED, "squares": int(len(np.unique(st.square[st.held]))), "drawn_from": st.squares},
        "settings": {k: None if v == np.inf else v for k, v in chosen.items()}, "overflows": {"in_england": len(tables.overflows()), "with_a_long_spill_in_the_record": len(st.o), "with_a_long_spill_before_the_test": int(u["long_spill"].sum()), "tested": len(pick), "tested_and_held_out": int(st.held[pick].sum())},
    }

    fits = {i: st.fit_one(i, train, METHODS) for i in pick}
    words = st.behaviours(train, fits).behaviour.to_numpy()[pick]
    truth = st.spill[test][:, pick]
    guess = {m: np.column_stack([st.run(i, *fits[i][m])[test] for i in pick]) for m in METHODS}
    guess["never"] = np.zeros_like(truth)
    guess["last_winter"] = st.spill[before][:, pick]
    scores = {k: score(truth, g) for k, g in guess.items()}
    held, square = st.held[pick], st.square[pick]
    groups = {f"{w}_{where}".replace(" ", "_"): (words == w) & q for w in ("groundwater", "mixed", "rain", "not clear") for where, q in (("held_out", held), ("other_squares", ~held))}
    given = np.isin(words, ("groundwater", "mixed"))  # the ones the tool gives a level for: the headline
    groups = {"given_a_level_held_out": given & held, "given_a_level_other_squares": given & ~held, **groups, "all_held_out": held, "all_other_squares": ~held}
    out["winter"] = {}
    for g, q in groups.items():
        k = np.flatnonzero(q)
        r = ranges(scores, square, k)
        out["winter"][g] = {"overflows": len(k), "squares": int(len(np.unique(square[k]))), "days_spilling": float(truth[:, k].sum(axis=0).mean()),
                            "methods": {m: {**summary(scores[m], k), **r[m]} for m in scores}}
        out["winter"][g]["dates"] = {m: turning_points(truth[:, k], guess[m][:, k]) for m in ("level_and_rain", "last_winter", "recent_rain")}

    k = np.flatnonzero(given & held)
    out["looking_ahead"] = {}
    for lag in LAGS:
        t = np.flatnonzero(test) - lag
        a = score(truth[:, k], st.spill[t][:, pick[k]])
        b = score(truth[:, k], np.column_stack([looking_ahead(st, i, *fits[i]["level_and_rain"], test, lag) for i in pick[k]]))
        r = ranges({"level_and_rain": b, "same_as_today": a}, square[k], np.arange(len(k)))
        out["looking_ahead"][str(lag)] = {"same_as_today": {**summary(a), **r["same_as_today"]}, "with_the_level": {**summary(b), **r["level_and_rain"]}}

    # added later, after a review: more rivals, and the overflows whose borehole and levels were steady before the winter
    k = np.flatnonzero(given)
    more = [later_rivals(st, i, train, test) for i in pick[k]]
    ours = {n: {q: v[k] for q, v in scores[n].items()} for n in ("level_and_rain", "recent_rain", "last_winter", "never")}
    rivals = {n: np.column_stack([g[n][test] for g in more]) for n in more[0]}
    extra = ours | {n: score(truth[:, k], g) for n, g in rivals.items()}
    checks = [st.steady(i, train, fits[i]["level_and_rain"]) for i in pick[k]]
    steady = np.array([c["steady"] for c in checks])
    out["added_later"] = {"rivals": {}, "steady_before_the_winter": {}}
    for where, q in (("held_out", held[k]), ("other_squares", ~held[k])):
        a = np.flatnonzero(q)
        r = ranges(extra, square[k], a)
        out["added_later"]["rivals"][where] = {"overflows": len(a), "methods": {n: {**summary(extra[n], a), **r[n]} for n in extra},
                                               "dates": {n: turning_points(truth[:, k][:, a], g[:, a]) for n, g in rivals.items()}}
    for where, q in (("held_out", held[k]), ("other_squares", ~held[k]), ("both", held[k] | ~held[k])):
        for name, p in (("steady", steady), ("not_steady", ~steady)):
            a = np.flatnonzero(q & p)
            if len(a):
                r = ranges(extra, square[k], a)
                t = truth[:, k][:, a]
                out["added_later"]["steady_before_the_winter"][f"{name}_{where}"] = {
                    "overflows": len(a), "squares": int(len(np.unique(square[k][a]))), "days_spilling": float(t.sum(axis=0).mean()),
                    "methods": {n: {**summary(extra[n], a), **r[n]} for n in extra}, "dates": turning_points(t, guess["level_and_rain"][:, k][:, a])}

    learned = {i: fits[i]["level_and_rain"] for i in pick}
    each = pd.DataFrame({"held_out": held, "behaviour_before": words, "days_spilling": truth.sum(axis=0), "days_wrong": scores["level_and_rain"]["wrong"],
                         "days_wrong_recent_rain": scores["recent_rain"]["wrong"], "days_wrong_last_winter": scores["last_winter"]["wrong"],
                         "long_spill": [bool(spells(t)) for t in truth.T], "borehole": [st.b.index[learned[i][1]] if learned[i][1] >= 0 else None for i in pick],
                         "start_level": [round(learned[i][0].on, 2) for i in pick], "steady_before": pd.Series(steady, index=k).reindex(range(len(pick))).to_numpy()}, index=st.o.index[pick])
    each.to_csv(ROOT / "results" / out_file.replace("metrics.json", "by_overflow.csv").replace(".json", ".csv"))
    out = rounded(out)
    (ROOT / "results" / out_file).write_text(json.dumps(out, indent=1))
    for g, v in out["winter"].items():
        print(g, v["overflows"], "overflows in", v["squares"], "squares; days spilling", v["days_spilling"])
        for m, x in v["methods"].items():
            print(f"   {m:20s}", x)
        print("   dates", v["dates"])
    print(json.dumps(out["looking_ahead"], indent=1))
    print(json.dumps(out["added_later"], indent=1))


if __name__ == "__main__":
    main()
