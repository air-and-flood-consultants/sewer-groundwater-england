"""Ordinary questions, awkward ones, and what the tool says when the live service is silent. No test uses the network."""

import json
import re
from datetime import datetime, timezone

import pandas as pd
import pytest

from sewer_groundwater import cli, live, tables, tool
from sewer_groundwater.model import tenth
from sewer_groundwater.places import find, in_england

GIVEN = tables.answers().dropna(subset=["borehole"])
RESULTS = tables.folder().parent / "results"


@pytest.fixture(autouse=True)
def quiet(monkeypatch):
    def no(*a, **k):
        raise OSError("no network in tests")
    monkeypatch.setattr(live.urllib.request, "urlopen", no)


def test_places():
    assert find("so20 6be") == {"name": "SO20 6BE", "e": 439300.0, "n": 140050.0}
    assert find("Kings Somborne")["name"].startswith("King's Somborne")
    assert find("Hambledon")["matches"] == 2 and find("Hambledon, Hampshire")["name"] == "Hambledon, Winchester, Hampshire"
    assert find("51.15836, -1.43941")["e"] == pytest.approx(439300, abs=3)
    assert find("PE1 3AA")["e"] == 519100 and find("E1 6AN")["e"] == 533400  # sectors whose letters run into each other


@pytest.mark.parametrize("text,why", [
    ("CF10 1EP", "not a postcode in England"), ("PO7 9ZZ", "not a postcode in England"), ("51.48, -3.18", "not in England"), ("50.0, -1.0", "not in England"), ("51.05, -4.6", "not in England"), ("0, 0", "not in England"),
    ("PE13", "only part of a postcode"), ("PE1 3", "only part of a postcode"), ("Nowhere-on-Sea", "no village"), ("", "Give a postcode"),
])
def test_places_it_must_refuse(text, why):
    with pytest.raises(tool.NotFound, match=why):
        tool.near(text, look=False)


def test_in_england():
    assert in_england(530000, 180000) and not in_england(318000, 176000) and not in_england(float("nan"), 0)


def test_one_overflow_in_full():
    i = GIVEN.index[0]
    r = tool.overflow(i.lower())
    assert r["id"] == i and r["behaviour"] in ("groundwater", "mixed")
    b = r["borehole"]
    assert b["km_away"] <= 20 and "began with the level there" in b["in_words"] and "did not work as a forecast in our test" in b["how_sure"]
    assert b["now"]["level"] is None and "did not answer" in b["now"]["means"]  # it still works without the live service
    assert len(r["long_spill_record"]) == r["long_spills"] and max(s["days"] for s in r["long_spill_record"]) == r["longest_days"]
    assert "not of sewage in homes" in r["note"] and "drainage survey" in r["note"]


def test_a_borehole_only_for_overflows_that_pass_the_limits():
    a, g = tables.answers(), tables.metrics()["borehole_given"]
    goes = a[a.behaviour.isin(["groundwater", "mixed"])]
    named = a[a.borehole.notna()]
    assert len(goes) == g["groundwater_or_mixed"] and len(named) == g["given"] and set(named.behaviour) <= {"groundwater", "mixed"}
    assert goes.borehole.notna().eq(goes.why_no_borehole.isna()).all() and goes.no_borehole_code.value_counts().to_dict() == g["not_given_because"]
    fitted = pd.read_csv(RESULTS / "fitted_levels.csv", index_col="id")
    assert set(fitted.index) == set(named.index)
    assert ((fitted.days_right - fitted.days_right_never) >= 0.0495).all() and (tables.overflows().long_spills[named.index] >= 2).all()  # the shares are kept to 3 decimals
    rest = a[a.borehole.isna()]
    assert rest[["borehole_km", "began_lowest", "began_highest", "record", "how_sure"]].isna().all().all()
    assert not any(v is not None for t in rest.long_spell_list.dropna() for r in json.loads(t) for v in r[2:])  # no level in its table of spills either


def test_an_overflow_that_fails_gets_no_level_anywhere(capsys):
    a = tables.answers()
    for i in a.index[a.why_no_borehole.notna()]:
        r = tool.overflow(i)  # with the live reading asked for
        assert "borehole" not in r and "no single borehole can be named, because" in r["no_borehole"].lower()
        assert all(v["level_at_start"] is None and v["level_at_stop"] is None for v in r["long_spill_record"])
        assert cli.main(["overflow", i]) == 0
        said = capsys.readouterr().out
        assert "Borehole: none." in said and not re.search(r"Now:|level at start|above sea level", said)
    assert "borehole" not in tool.overflow(a.index[a.behaviour == "rain"][0]) and "no_borehole" not in tool.overflow(a.index[a.behaviour == "rain"][0])


def test_now_never_contradicts_the_table_of_spills():
    """For every overflow with levels: a level at which a long spill began is never called too low or too high, whatever the reading."""
    seen = 0
    for i in GIVEN.index:
        r = tool.overflow(i, look=False)
        b, began = r["borehole"]["long_spills_began_at"], [v["level_at_start"] for v in r["long_spill_record"] if v["level_at_start"] is not None]
        if not began:
            assert b is None and "not on record" in r["borehole"]["in_words"] and r["long_spills"] > 0
            assert "nothing to compare" in tool.compare({"level": 3.0}, float("nan"), float("nan"), 0)["means"]
            continue
        assert (b["lowest"], b["highest"], b["starts_on_record"]) == (min(began), max(began), len(began))
        low, high = tenth(min(began)), tenth(max(began))
        words = f"The {len(began)} long spills whose start" if len(began) > 1 else "The one long spill whose start"
        assert r["borehole"]["in_words"] == f"{words} is on record began with the level there at {low if low == high else f'{low} to {high}'} m above sea level."
        for x in [*began, min(began) - 0.01, min(began) - 3.2, max(began) + 0.01, max(began) + 5]:
            m = tool.compare({"level": x}, b["lowest"], b["highest"], b["starts_on_record"])["means"]
            under, over = sum(x < v for v in began), sum(x > v for v in began)
            assert ("below the lowest level" in m) == (under == len(began)) and ("above the highest level" in m) == (over == len(began))
            assert f"({len(began)} start" in m and " 0.0 m" not in m and "heavy rain" not in m and "expected" not in m
            seen += 1
    assert seen > 60


def keys_and_words(v):
    if isinstance(v, dict):
        for k, w in v.items():
            yield k
            yield from keys_and_words(w)
    elif isinstance(v, list):
        for w in v:
            yield from keys_and_words(w)
    else:
        yield v


def test_no_answer_holds_a_fitted_level(capsys):
    """Not in the table, not under any key, not in the words, and no number that is not in the record of spills."""
    fitted = pd.read_csv(RESULTS / "fitted_levels.csv", index_col="id")
    assert not [c for c in tables.answers() if re.search("start_level|stop_level|fitted|days_right|rain_counts", c)]
    for i, f in fitted.iterrows():
        r = tool.overflow(i, look=False)
        on_record = {v for s in r["long_spill_record"] for v in (s["level_at_start"], s["level_at_stop"])}
        for level in {f.start_level, f.stop_level} - on_record:
            assert level not in [v for v in keys_and_words(r["borehole"]) if isinstance(v, float)], i
        spoken = {tenth(v) for v in on_record if v is not None}
        assert cli.main(["overflow", i, "--no-live"]) == 0
        said = capsys.readouterr().out
        for level in {tenth(f.start_level), tenth(f.stop_level)} - spoken:
            assert not re.search(rf"(?<![\d.]){re.escape(level)} m", said), (i, level)
        assert not re.search(r"(?i)fitted|start level|stop level|days were right|right answer|trigger|watch", said + " ".join(str(v) for v in keys_and_words(r))), i
        assert "record of past spills" in said and "did not work as a forecast in our test" in said


def test_a_list_with_a_named_borehole_carries_the_caution(capsys):
    i = GIVEN.index[0]
    place = tables.overflows().loc[i]
    assert cli.main(["council", place.council]) == 0 and capsys.readouterr().out.count("did not work as a forecast in our test") == 1
    assert all("did not work as a forecast" in m["borehole"]["how_sure"] for m in tool.council(place.council)["follow_groundwater"] if "borehole" in m)


def test_the_caution_says_what_the_results_say():
    s = tables.metrics()["added_later"]["steady_before_the_winter"]
    a, b = s["steady_both"], s["not_steady_both"]
    words = "{} overflows had a borehole that held up like this before the test winter, and our method was wrong on {:.0f} of its {} days there, against {:.0f} at the other {}.".format(
        a["overflows"], a["methods"]["level_and_rain"]["days_wrong"], tables.metrics()["test_days"], b["methods"]["level_and_rain"]["days_wrong"], b["overflows"])
    assert GIVEN.how_sure.str.endswith(words).all() and GIVEN.how_sure.nunique() == 1


def test_no_quiet_word_for_a_dead_monitor():
    o = tables.overflows().join(tables.answers())
    a, b = o.monitor_working_2024, o.monitor_working_2025
    dead = ~(a >= 50) & ~(b >= 50)
    assert not (dead & (o.behaviour == "hardly spills")).any() and (dead | (o.behaviour != "no working record")).all() and o.behaviour["AWS00634"] == "no working record"
    low = ((a < 80) | (b < 80)) & (o.behaviour != "no working record")
    assert o.warning.fillna("").str.contains("monitor worked only").eq(low).all() and low.sum() > 1000
    assert "worked only" in tool.overflow(o.index[low][0], look=False)["warning"]
    unknown = (a.isna() | b.isna()) & (o.behaviour != "no working record")
    assert o.warning.fillna("").str.contains("is not on record").eq(unknown).all() and unknown.any()


def test_a_long_spill_is_explained_and_a_loose_link_is_called_loose():
    o = tables.overflows().join(tables.answers())
    long = (o.long_spills > 0) & (o.behaviour != "no working record") & (o.behaviour != "hardly spills") & (o.dry_winter_days >= 20)
    assert o.why[long].str.contains("with breaks of up to 3 days").all()
    loose, given = o.why.str.contains("is loose here"), o.behaviour.isin(["groundwater", "mixed"])
    assert loose.sum() == tables.metrics()["borehole_given"]["loose_link"] and not (loose & ~given).any() and not (loose & o.borehole.notna()).any()
    assert not o.why[loose].str.contains("groundwater in the area was high").any() and not o.why_no_borehole[loose].str.contains("go with the groundwater").any()


def test_the_rain_answer_says_what_was_measured():
    o = tables.overflows().join(tables.answers())
    r = o[o.behaviour == "rain"]
    long, theirs = r.longest_days >= 30, r.company_reason_2025.fillna("").str.contains("GW inundation", case=False)
    assert r.why.str.contains("on dry winter days it spilled").all() and not o.why.str.contains("stop soon|sign of groundwater").any()
    assert r.why.str.contains("Groundwater may be part of a spill that long").eq(long).all() and r.why.str.contains("the company gives groundwater").eq(long & theirs).all()
    assert "109 days" in r.why["TWL00089"] and "the company gives groundwater" in r.why["TWL00089"]


def test_the_counts_are_those_of_the_list_of_spills():
    o = tables.overflows().join(tables.answers())
    lists = o.long_spell_list.dropna().map(json.loads)
    assert (lists.map(len) == o.long_spills[lists.index]).all() and (lists.map(lambda v: max(s[1] for s in v)) == o.longest_days[lists.index]).all()
    assert (o.long_spills[o.long_spell_list.isna()] == 0).all()


def test_names():
    assert tool.overflow("kings somborne wwtw")["matches"] == 2
    with pytest.raises(tool.NotFound, match="no overflow"):
        tool.overflow("zzzz")
    with pytest.raises(tool.NotFound):
        tool.overflow("a")


def test_near():
    r = tool.near("SO20 6BE", 5, look=False)
    assert r["overflows"] == len(r["list"]) == sum(r["counts"].values()) and all(m["km_away"] <= 5 for m in r["list"])
    ranks = [tool.ORDER.index(m["behaviour"]) for m in r["list"]]
    assert ranks == sorted(ranks)
    empty = tool.near("51.20, -2.02", 0.5, look=False)  # Salisbury Plain
    assert empty["overflows"] == 0 and empty["nearest"]["km_away"] > 0.5
    for km in (0, -1, 31, float("nan")):
        with pytest.raises(ValueError):
            tool.near("SO20 6BE", km, look=False)


def test_council():
    r = tool.council("Hampshire")
    assert r["overflows"] == sum(r["counts"].values()) and len(r["follow_groundwater"]) == r["counts"]["groundwater"] + r["counts"]["mixed"]
    with pytest.raises(tool.NotFound, match="give the county"):
        tool.council("Test Valley")
    with pytest.raises(tool.NotFound):
        tool.council("Cardiff")


@pytest.mark.parametrize("level,words", [
    (90.0, "1.0 m above the highest level"), (89.0, "within the levels"), (88.5, "within the levels"), (87.0, "within the levels"), (86.98, "less than 0.1 m below the lowest"), (86.1, "0.9 m below the lowest level at which a long spill began in this record (4 starts since"),
])
def test_the_level_now(level, words):
    assert words in tool.compare({"level": level}, 87.0, 89.0, 4)["means"] and "(1 start since" in tool.compare({"level": level}, 87.0, 87.0, 1)["means"]


@pytest.mark.parametrize("days,words", [(0, "less than a day old."), (1, "is 1 day old."), (4, "is 4 days old."), (7, "is 7 days old."), (8, "8 days old, so the level can have moved since.")])
def test_the_age_of_the_reading_is_always_given(days, words):
    for n in (4, 0):
        assert tool.compare({"level": 88.0, "days_old": days}, 87.0, 89.0, n)["means"].endswith(words)


def test_live_readings(monkeypatch):
    class Answer:
        def __init__(self, items):
            self.items = items

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, *a):
            return json.dumps({"items": self.items}).encode()

    today = datetime(2026, 12, 23, tzinfo=timezone.utc)
    say = lambda items: monkeypatch.setattr(live.urllib.request, "urlopen", lambda *a, **k: Answer(items))  # noqa: E731
    say([{"dateTime": "2026-12-22T09:00:00", "value": 82.834, "quality": "Good"}])
    assert live.latest("m", today=today) == {"level": 82.83, "date": "2026-12-22", "days_old": 0, "checked": True}
    say([{"dateTime": "2026-10-01T09:00:00", "value": 82.8}])
    assert live.latest("m", today=today)["why"] == "the last reading is from 1 October 2026"
    say([])
    assert "no reading" in live.latest("m", today=today)["why"]


def test_command_line(capsys):
    i = GIVEN.index[0]
    assert cli.main(["overflow", i, "--no-live"]) == 0 and "began with the level there" in capsys.readouterr().out
    assert cli.main(["near", "SO20 6BE", "--no-live", "--json"]) == 0 and json.loads(capsys.readouterr().out)["within_km"] == 5
    assert cli.main(["near", "PE13"]) == 2 and "part of a postcode" in capsys.readouterr().err
    assert cli.main(["near", "Hambledon", "--no-live"]) == 0 and "Say which" in capsys.readouterr().out


def test_mcp_passes_the_reason_on():
    pytest.importorskip("mcp")
    from mcp.server.mcpserver.exceptions import ToolError

    from sewer_groundwater import mcp_server

    with pytest.raises(ToolError, match="only part of a postcode"):
        mcp_server.overflows_near("PE13")
    assert mcp_server.council_overflows("Hampshire")["council"] == "Hampshire"
    for t in (mcp_server.overflows_near, mcp_server.one_overflow, mcp_server.council_overflows):
        assert "best" not in t.__doc__
