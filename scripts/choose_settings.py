"""Choose the settings, without the winter and the places kept for the test.

    python scripts/choose_settings.py

Overflows in squares that are not held out, fitted on January to October 2024, compared on November 2024 to April 2025. The measure is overlap: of
all days when it spilled or the method said so, the share when both were true. Of the settings within 0.01 of the best, the shortest reach to a
borehole wins, then the largest overlap. Writes results/settings.json.
"""

from __future__ import annotations

import json

import numpy as np

from study import INNER_TEST, INNER_TRAIN, ROOT, TRAIN, Study, between, score, summary

GAPS = (0.0, 0.25, 0.5, np.inf)


def trial(study, pick, method):
    use, test = between(study.days, INNER_TRAIN), between(study.days, INNER_TEST)
    guess = np.column_stack([study.run(i, *study.fit_one(i, use, (method,))[method])[test] for i in pick])
    return {k: round(v, 3) for k, v in summary(score(study.spill[test][:, pick], guess)).items()}


def main():
    base = Study(radius=20_000, last=TRAIN[1])
    u = base.usable(INNER_TRAIN)
    pick = np.flatnonzero(u["long_spill"] & u["borehole"] & u["monitor"] & u["place"] & ~base.held)
    print(f"{len(pick)} overflows", flush=True)
    rows = []

    def add(method, study, **setting):
        r = {"method": method, **setting, **trial(study, pick, method)}
        rows.append(r)
        print(r, flush=True)

    show = lambda g: None if np.isinf(g) else g  # noqa: E731
    for gap in GAPS:
        base.rain_gap = gap
        for method in ("recent_rain", "any_rain"):
            add(method, base, gap=show(gap))
    for radius, most in ((10_000, 25), (20_000, 25), (30_000, 25)):
        s = Study(radius=radius, most=most, last=TRAIN[1])
        for gap in GAPS:
            s.gap = gap
            add("level_and_rain", s, radius_km=radius // 1000, gap=show(gap))
        s.gap = 0.25
        add("level_alone", s, radius_km=radius // 1000, gap=0.25)
        add("nearest_level_alone", s, radius_km=radius // 1000, gap=0.25)
    best = {}
    for m in dict.fromkeys(r["method"] for r in rows):
        mine = [r for r in rows if r["method"] == m]
        top = max(r["overlap"] for r in mine)
        best[m] = min((r for r in mine if r["overlap"] >= top - 0.01), key=lambda r: (r.get("radius_km", 0), -r["overlap"]))
    out = {"fitted_on": INNER_TRAIN, "compared_on": INNER_TEST, "overflows": len(pick), "tried": rows, "best": best}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/settings.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(best, indent=1))


if __name__ == "__main__":
    main()
