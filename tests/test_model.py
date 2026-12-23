"""Long spills, the running total of rain, the switch and the word for each overflow."""

import numpy as np
import pytest

from sewer_groundwater.model import behaviour, fit_level, no_record, recent_rain, spells, spilling, switch


def test_a_long_spill_may_have_short_breaks():
    d = np.zeros(60, bool)
    d[5:12] = d[15:22] = True  # three quiet days between
    assert spells(d) == [(5, 21)]
    d[15] = False  # four quiet days: two short spills, neither long enough
    assert spells(d) == []
    assert spells(np.zeros(9, bool)) == []


def test_twelve_hours_make_a_spilling_day():
    assert spilling([0, 11.9, 12, 24]).tolist() == [False, False, True, True]


def test_rain_fades():
    r = recent_rain(np.array([[10.0], [0], [np.nan], [0]]), 5)
    assert r[0, 0] == 10 and r[1, 0] == pytest.approx(10 * np.exp(-1 / 5)) and r[3, 0] < r[2, 0] < r[1, 0]


def test_the_switch_starts_high_and_stops_low():
    level = np.array([1, 3, 5, 4, 3, 2.9, 4, 5.0])
    assert switch(level, 5, 3).tolist() == [False, False, True, True, True, False, False, True]
    assert switch(np.array([5, np.nan, 2.0]), 5, 3).tolist() == [True, True, False]


def test_it_finds_the_borehole_and_the_levels():
    rng = np.random.default_rng(0)
    t = np.arange(900)
    right = 50 + 6 * np.sin(2 * np.pi * t / 365) + rng.normal(0, 0.05, 900)
    wrong = 20 + 3 * np.sin(2 * np.pi * t / 365 + 2)
    days = switch(right, 54, 53)
    s, which = fit_level(np.column_stack([wrong, right]), {5: rng.gamma(1, 3, 900)}, days, np.arange(900) < 600, shares=(0.0,))
    assert which == 1 and s.on == pytest.approx(54, abs=0.5) and s.off == pytest.approx(53, abs=0.5)
    assert (switch(right, s.on, s.off)[600:] != days[600:]).mean() < 0.05


@pytest.mark.parametrize("given,word", [
    ((3, 0, 60, 0.9, None), "hardly spills"), ((200, 4, 60, 0.02, 0.8), "rain"), ((200, 4, 60, 0.9, 0.8), "groundwater"), ((200, 4, 60, 0.4, 0.8), "mixed"),
    ((200, 4, 60, 0.9, 0.2), "not clear"), ((200, 4, 60, 0.9, None), "not clear"), ((200, 0, 60, 0.9, None), "not clear"), ((200, 4, 3, 0.9, 0.9), "not clear"),
])
def test_the_words(given, word):
    assert behaviour(*given) == word


@pytest.mark.parametrize("a,b,dead", [(0, 0, True), (49.9, 12, True), (np.nan, np.nan, True), (np.nan, 30, True), (50, 0, False), (np.nan, 99, False), (100, 100, False)])
def test_a_dead_monitor(a, b, dead):
    assert no_record(a, b) is dead
