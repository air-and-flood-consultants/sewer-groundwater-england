"""The page gives the same answers as the tool, and the README and the method say what results/metrics.json says."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from sewer_groundwater import places, tables, tool
from sewer_groundwater.model import tenth

ROOT = Path(__file__).parents[1]
README, METHOD = ROOT / "README.md", ROOT / "docs/METHOD.md"
CLOSE = ("average_level_and_rain", "nearest_level_and_rain")  # the two rivals whose range takes in zero: given to one decimal, so that nobody reads "0 to 6"
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="needs Node to run the page's own code")

NODE = """
const fs=require('fs'),zlib=require('zlib'),[,,root,ask]=process.argv,S=require(root+'/scripts/search.js'),K=require(root+'/docs/lookup.js');
const D=JSON.parse(fs.readFileSync(root+'/docs/index.html','utf8').match(/const DATA=(.*);\\n/)[1]).o;
D.at=new Map(D.id.map((v,i)=>[v,i]));D.key=D.name.map(S.plain);
const look={postcode:S.postcodes(K.sectors,new Uint8Array(zlib.inflateSync(Buffer.from(K.postcodes,'base64')))),places:K.places},Q=JSON.parse(fs.readFileSync(ask,'utf8'));
const out={find:Q.find.map(t=>{const f=S.find(t,look,D);return f.place?{name:f.place.name,e:f.place.e,n:f.place.n}:f.overflow!==undefined?{overflow:D.id[f.overflow]}:f.no?{no:f.no}:{matches:f.matches,choose:f.choose.map(c=>c.text)}}),
near:Q.near.map(([e,n,km])=>S.near(D,{e,n},km).map(([i,d])=>[D.id[i],d])),compare:Q.compare.map(v=>S.compare(...v)),latlon:Q.near.map(([e,n])=>S.latlon(e,n)),tenth:Q.tenth.map(S.tenth)};
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def shown():
    return json.loads(re.search(r"const DATA=(.*);\n", (ROOT / "docs/index.html").read_text()).group(1))


def ask(tmp_path, **q):
    (tmp_path / "ask.json").write_text(json.dumps({"find": [], "near": [], "compare": [], "tenth": [], **q}))
    (tmp_path / "ask.js").write_text(NODE)
    r = subprocess.run(["node", tmp_path / "ask.js", ROOT, tmp_path / "ask.json"], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_the_page_holds_the_answers_of_the_tool_for_every_overflow(shown):
    o, d = tables.overflows().join(tables.answers()), shown["o"]
    assert d["id"] == o.index.tolist() and d["name"] == o["name"].tolist()
    assert [tool.ORDER[k] for k in d["behaviour"]] == o.behaviour.tolist() and d["why"] == o.why.tolist() and d["longest"] == o.longest_days.tolist()
    assert np.array_equal(d["e"], o.e.astype(int)) and np.array_equal(d["n"], o.n.astype(int))
    for here, there in (("record", "record"), ("sure", "how_sure"), ("beside", "beside_company"), ("none", "why_no_borehole"), ("warning", "warning")):
        assert d[here] == o[there].fillna("").tolist()
    for here, there in (("lowest", "began_lowest"), ("highest", "began_highest")):
        assert [None if v is None else v / 100 for v in d[here]] == [None if np.isnan(v) else round(v, 2) for v in o[there]]
    assert d["starts"] == o.began_known.fillna(0).astype(int).tolist()
    names, b = shown["b"]["name"], tables.boreholes()
    assert [names[i] if i >= 0 else None for i in d["shown"]] == [b["name"][k] if isinstance(k, str) else None for k in o.shown_borehole]
    assert all((s >= 0) == (n != "" or k >= 0) and (n == "" or k < 0) for s, n, k in zip(d["shown"], d["none"], d["bore"]))  # a chart is an illustration, or has a named borehole
    assert [names[i] if i >= 0 else None for i in d["bore"]] == [b["name"][k] if isinstance(k, str) else None for k in o.borehole]
    assert [None if i < 0 else shown["b"]["measure"][i] for i in d["bore"]] == [b.measure[k] if isinstance(k, str) else None for k in o.borehole]


def test_the_page_holds_the_long_spills_and_the_days_of_the_tool(shown):
    d, s = shown["o"], tables.series()
    at = {k: i for i, k in enumerate(s["overflows"])}
    for i, k in enumerate(d["id"]):
        if d["shown"][i] >= 0:
            days = np.zeros(len(s["days"]), bool)
            for a, n in d["runs"][i]:
                days[a:a + n] = True
            assert np.array_equal(days, s["hours"][:, at[k]] >= 12), k
            r = tool.overflow(k, look=False)
            began = [v[2] for v in d["long"][i] if v[2] is not None]
            assert (d["starts"][i], d["lowest"][i], d["highest"][i]) == ((len(began), min(began), max(began)) if began else (0, None, None))
            assert [v[1] for v in d["long"][i]] == [v["days"] for v in r["long_spill_record"]]
            assert [None if v[2] is None else v[2] / 100 for v in d["long"][i]] == [v["level_at_start"] for v in r["long_spill_record"]]


@needs_node
def test_the_search_finds_what_the_tool_finds(tmp_path):
    rng = np.random.default_rng(1)
    z = np.load(ROOT / "data/postcodes.npz")
    first = np.r_[0, np.cumsum(z["count"])]
    some = rng.choice(first[-1], 1500, replace=False)
    codes = [f"{z['sector'][np.searchsorted(first, i, 'right') - 1]}{chr(65 + z['ending'][i] // 26)}{chr(65 + z['ending'][i] % 26)}" for i in some]
    names = places.names()["name"].drop_duplicates().sample(1500, random_state=1).tolist()
    asked = [*codes, *[f"{c[:-3]} {c[-3:].lower()}" for c in codes[:200]], *names, *[n.upper() for n in names[:100]],
             "Hambledon, Hampshire", "Hambledon, Surrey", "Hambledon", "King's Somborne", "Kings Somborne", "St Albans", "Newport", "CF10 1EP", "EH1 1YZ", "ZZ1 1ZZ", "x", "Nowhere at all"]
    parts = ["PE13", "PE1 3", "PE1", "SO20", "so20 6", "W1A", "M1"]
    got = ask(tmp_path, find=asked + parts)["find"]
    wrong = []
    for t, g in zip(asked, got):
        try:
            p = places.find(t)
            ok = g == {"matches": p["matches"], "choose": p["choose_one"]} if "choose_one" in p else g == {"name": p["name"], "e": p["e"], "n": p["n"]}
        except places.NotFound:
            ok = "name" not in g  # the page then looks for an overflow of that name
        if not ok:
            wrong.append((t, g))
    assert not wrong, wrong[:5]
    for t, g in zip(["51.5,-0.1", "51.5 -0.1", "Lavant, Hampshire"], ask(tmp_path, find=["51.5,-0.1", "51.5 -0.1", "Lavant, Hampshire"])["find"]):
        assert "no" in g, t  # not an overflow with 515 in its name, and not Lavant in West Sussex
    for t, g in zip(parts, got[len(asked):]):  # never read as another place
        assert "only part of a postcode" in g["no"]
        with pytest.raises(places.NotFound, match="only part of a postcode"):
            places.find(t)


@needs_node
def test_the_page_lists_the_same_overflows_and_the_same_words(tmp_path):
    p = places.names().sample(150, random_state=2)
    spots = [[int(e), int(n), km] for e, n, km in zip(p.e, p.n, [3, 5, 10] * 50)]
    a = tables.answers().dropna(subset=["began_lowest"])
    levels = [(round(100 * v), round(100 * r.began_lowest), round(100 * r.began_highest), int(r.began_known))
              for r in a.itertuples() for v in (r.began_highest + 1.234, r.began_highest, r.began_highest + 0.05, r.began_highest + 0.04, r.began_lowest, r.began_lowest - 0.02, r.began_lowest - 0.05, r.began_lowest - 3.4)]
    figures = [v / 100 for v in range(-400, 12000, 5)] + np.random.default_rng(3).uniform(0, 30, 500).tolist()
    got = ask(tmp_path, near=spots, compare=levels, tenth=figures)
    assert got["tenth"] == [tenth(v) for v in figures]
    o = tables.overflows().join(tables.answers())
    order = {w: i for i, w in enumerate(tool.ORDER)}
    for (e, n, km), g in zip(spots, got["near"]):
        d = np.hypot(o.e - e, o.n - n) / 1000
        want = o.assign(d=d, r=o.behaviour.map(order))[d <= km].sort_values(["r", "d"], kind="stable")
        assert [k for k, _ in g] == want.index.tolist() and np.allclose([v for _, v in g], want.d)
    old = ask(tmp_path, compare=[[9000, 8700, 8900, n, d] for n in (4, 0) for d in (0, 1, 4, 7, 8, 19)])["compare"]
    assert old == [tool.compare({"level": 90.0, "days_old": d}, 87.0, 89.0, n)["means"] for n in (4, 0) for d in (0, 1, 4, 7, 8, 19)] and "19 days old, so" in old[5]
    assert ask(tmp_path, compare=[[9000, None, None, 0]])["compare"] == [tool.compare({"level": 90.0}, float("nan"), float("nan"), 0)["means"]]
    for (x, low, high, n), words in zip(levels, got["compare"]):
        assert tool.compare({"level": x / 100}, low / 100, high / 100, n)["means"] == words
    from pyproj import Transformer
    lon, lat = Transformer.from_crs(27700, 4326, always_xy=True).transform(p.e.to_numpy(float), p.n.to_numpy(float))
    assert np.allclose(np.array(got["latlon"]), np.column_stack([lat, lon]), atol=2e-4)


def tables_by_overflow():
    import pandas as pd

    return pd.read_csv(ROOT / "results/by_overflow.csv", index_col="id")


def text(p):
    return " ".join(p.read_text().split())


def test_the_readme_and_the_method_say_what_the_results_say():
    m, o = tables.metrics(), tables.overflows().join(tables.answers())
    w, n = m["winter"], o.behaviour.value_counts()
    here, there, mixed, far = w["given_a_level_held_out"], w["given_a_level_other_squares"], w["mixed_held_out"], m["looking_ahead"]
    x, y, d, c = here["methods"], there["methods"], here["dates"], m["company_view"]
    follow = o[o.behaviour.isin(["groundwater", "mixed"])]
    by = follow.council.value_counts()
    odd = o.long_spills[o.behaviour == "not clear"] > 0
    r0 = lambda v: f"{v:.0f}"  # noqa: E731
    span = lambda v, k=0: "{:.{k}f} to {:.{k}f}".format(*[q + 0.0 if round(q, k) else 0.0 for q in v["more_than_ours_90pct"]], k=k)  # noqa: E731
    g, why, added = m["borehole_given"], m["borehole_given"]["not_given_because"], m["added_later"]
    rival, there_rival = added["rivals"]["held_out"]["methods"], added["rivals"]["other_squares"]["methods"]
    steady, others = added["steady_before_the_winter"]["steady_both"], added["steady_before_the_winter"]["not_steady_both"]
    ours_at = lambda q: q["methods"]["level_and_rain"]["days_wrong"]  # noqa: E731
    late_names = {"average_level_and_rain": "Average of all boreholes within 20 km, and recent rain", "nearest_level_and_rain": "Nearest borehole, and recent rain",
                  "regression_on_rain": "Logistic regression on rain", "same_days_in_either_winter": "The same dates in either earlier winter"}
    names = {"level_and_rain": "Borehole level and recent rain", "level_alone": "Borehole level alone", "nearest_level_alone": "Nearest borehole alone", "any_rain": "Rain alone, over up to 90 days",
             "recent_rain": "Recent rain alone", "last_winter": "The same dates as last winter", "never": "Saying it never spills"}
    late = lambda q: f"{q['said_one_that_did_not_come']} of {here['overflows'] - q['had_long_spill']}"  # noqa: E731
    best, last = d["level_and_rain"], d["last_winter"]
    ours, all_ = c["rules"]["ours"], c["company_says_groundwater_among_all"]
    readme = [
        f"{len(o):,} storm overflows", f"**{len(follow)} overflows have long spills that go with groundwater.** {n['groundwater']} behave like a sewer full of groundwater and {n['mixed']} like a mix.",
        f"a spill of {follow.longest_days.median():.0f} days or more", f"Wiltshire has {by['Wiltshire']}, Dorset {by['Dorset']} and Oxfordshire {by['Oxfordshire']}",
        f"{(o.long_spills > 0).sum():,} overflows had a spill of 14 days or more", f"**{n['not clear']} overflows are not clear.**", f"But {odd.sum()} of them follow no open borehole, and {(~odd).sum()} had no long spill", f"{((o.long_spills > 0) & (o.behaviour == 'rain')).sum():,} of them spill mostly in wet weather",
        f"But {(o.longest_days[o.behaviour == 'rain'] >= 30).sum()} of those ran for 30 days or more", f"**{n['no working record']} quiet overflows have no working record.**",
        f"**For only {g['given']} of the {len(follow)} can we name one borehole.**", f"At {why['other borehole']} another borehole wins, at {why['level moves']} the level that fits the spills moves by more than half a metre, and {why['few spills'] + why['nothing left']} had too few long spills",
        f"For those {len(follow) - g['given']} the tool names no borehole",
        *[f"| {t} | {r0(rival[k]['days_wrong'])} | {span(rival[k], int(k in CLOSE))} |" for k, t in late_names.items()], f"**For the {g['given']} the tool shows a record, not a forecast.**",
        f"nearly as well: {r0(mixed['methods']['never']['days_wrong'])} days wrong against {r0(mixed['methods']['level_and_rain']['days_wrong'])}",
        f"Only {steady['overflows']} of the {steady['overflows'] + others['overflows']} in all of England would. Our method was wrong on {r0(ours_at(steady))} days at those {steady['overflows']} and on {r0(ours_at(others))} at the other {others['overflows']}",
        "What the test supports is our word, not a level for one overflow.",
        f"for {here['overflows']} overflows in parts", f"spilled on {here['days_spilling']:.0f} of the {m['test_days']} days", f"| **Our method: borehole level and recent rain** | **{r0(x['level_and_rain']['days_wrong'])}** | |",
        *[f"| {t} | {r0(x[k]['days_wrong'])} | {span(x[k])} |" for k, t in names.items() if k != "level_and_rain"],
        f"{best['had_long_spill']} of the {here['overflows']} had a long spill that winter. Our method saw {best['both']} of them.",
        f"start dates were within {r0(best['start']['middle_error_days'])} days and half of its stop dates within {r0(best['stop']['middle_error_days'])} days",
        f"dates were {r0(last['start']['middle_error_days'])} and {r0(last['stop']['middle_error_days'])} days out", f"a long spill at {late(best)}".replace(" of ", " of the "), f"recent rain alone did so at {d['recent_rain']['said_one_that_did_not_come']}",
        f"{r0(far['1']['same_as_today']['days_wrong'])} days wrong against {r0(far['1']['with_the_level']['days_wrong'])}", f"{r0(far['28']['same_as_today']['days_wrong'])} against {r0(far['28']['with_the_level']['days_wrong'])}",
        f"For the {mixed['overflows']} mixed overflows", f"not certain either: {r0(mixed['methods']['level_and_rain']['days_wrong'])} against {r0(mixed['methods']['recent_rain']['days_wrong'])}",
        "from {:.0f} days worse to {:.0f} days better".format(-mixed["methods"]["recent_rain"]["more_than_ours_90pct"][0], mixed["methods"]["recent_rain"]["more_than_ours_90pct"][1]),
        f"for {100 * ours['company_agrees']:.0f}%, against {100 * all_:.0f}% of all their overflows", f"only {100 * ours['of_the_company_s_found']:.0f}% of the overflows they put down to groundwater",
        f"{(follow.long_spills == 1).sum()} of the {len(follow)} rest on one long spill", f"Half of the {g['given']} are more than {follow.borehole_km.median():.0f} km",
    ]
    said = text(README)
    assert not [v for v in readme if v not in said]
    assert w["rain_held_out"]["methods"]["recent_rain"]["days_wrong"] <= w["rain_held_out"]["methods"]["level_and_rain"]["days_wrong"]

    got, more, less = c["company_says_groundwater"], c["company_says_another_reason"], c["plans"]
    pct = lambda v: f"{100 * v:.0f}%"  # noqa: E731
    settings = json.loads((ROOT / "results/settings.json").read_text())
    tried = {(t["method"], t.get("radius_km"), t["gap"]): t["overlap"] for t in settings["tried"]}
    method = [
        *[f"{x[k]['days_wrong']:.1f} | {span(x[k], 1)} | {y[k]['days_wrong']:.1f} | {span(y[k], 1)} |" for k in names if k != "level_and_rain"],
        f"**{x['level_and_rain']['days_wrong']:.1f}** | | **{y['level_and_rain']['days_wrong']:.1f}** | |", f"| {here['overflows']} groundwater or mixed, places kept out | Extra | {there['overflows']} groundwater or mixed, other places |",
        f"{m['overflows']['tested']} overflows with a long spill before the winter could be scored, {m['overflows']['tested_and_held_out']} of them",
        f"caught {pct(x['level_and_rain']['caught'])} of the spilling days in the places kept out, and {pct(x['level_and_rain']['right_when_said'])} of the days",
        *[f"| {t} | {w[k]['overflows']} | {w[k]['methods']['level_and_rain']['days_wrong']:.1f} | {w[k]['methods']['recent_rain']['days_wrong']:.1f} | {span(w[k]['methods']['recent_rain'], 1)} | {w[k]['methods']['last_winter']['days_wrong']:.1f} |"
          for t, k in (("groundwater", "groundwater_held_out"), ("mixed", "mixed_held_out"), ("not clear", "not_clear_held_out"), ("rain", "rain_held_out"), ("all with a long spill", "all_held_out"))],
        "({} overflows) recent rain alone did better for it, {:.1f} days wrong against {:.1f}".format(w["mixed_other_squares"]["overflows"], *[w["mixed_other_squares"]["methods"][k]["days_wrong"] for k in ("recent_rain", "level_and_rain")]),
        *["| {} | {} | {} | {} | {:.0f} days | {:.0f} days |".format(names[k], q["both"], q["said_none"], late(q), q["start"]["middle_error_days"], q["stop"]["middle_error_days"]) for k, q in d.items() if k != "level_and_rain"],
        "| **{}** | {} | {} | **{:.0f} days** | **{:.0f} days** |".format(best["both"], best["said_none"], late(best), best["start"]["middle_error_days"], best["stop"]["middle_error_days"]),
        "start was within 7 days for {} and within 14 days for {}. Its stop was within 7 days for {} and within 14 days for {}".format(*[pct(best[k][f"within_{q}_days"]) for k in ("start", "stop") for q in (7, 14)]),
        *[f"| {k} | {v['same_as_today']['days_wrong']:.1f} | {v['with_the_level']['days_wrong']:.1f} |" for k, v in far.items()],
        *[f"| {k} | {got[k]:,} | {more[k]:,} |" for k in (*tool.ORDER, "all")],
        f"Of the {len(follow)} groundwater or mixed overflows, {g['given']} pass.", f"| Why the other {len(follow) - g['given']} do not |", f"| another borehole wins when a winter is left out | {why['other borehole']} |",
        f"| only one long spill | {why['few spills']} |", f"| the start level moves by more than 0.5 m | {why['level moves']} |", f"| without one of the winters there is no long spill left | {why['nothing left']} |",
        "Without January to April 2024 the borehole changes at {} overflows, without the next winter at {} and without the last at {}".format(*g["another_borehole_without"].values()),
        "At {outside_the_recorded_range} of the {with_a_recorded_start} with a recorded start the fitted start level lay outside".format(**g["fitted_start_level"]), f"That is so for {o.warning.str.contains('worked only', na=False).sum():,} overflows", f"For {o.warning.str.contains('is not on record', na=False).sum()} overflows the share", f"At {g['loose_link']} of the {len(follow)} even the borehole",
        *[f"| {t} | {rival[k]['days_wrong']:.1f} | {span(rival[k], 1)} | {there_rival[k]['days_wrong']:.1f} | {span(there_rival[k], 1)} |" for k, t in late_names.items()],
        *["| {} | {} | {} |".format(t, added["steady_before_the_winter"][k]["overflows"], " | ".join(f"{added['steady_before_the_winter'][k]['methods'][q]['days_wrong']:.1f}" for q in ("level_and_rain", "average_level_and_rain", "recent_rain", "never")))
          for k, t in (("steady_held_out", "pass, places kept out"), ("not_steady_held_out", "do not pass, places kept out"), ("steady_both", "**pass, all places**"), ("not_steady_both", "**do not pass, all places**"))],
        f"gets {mixed['methods']['never']['days_wrong']:.1f} days wrong there, nearly as good as the {mixed['methods']['level_and_rain']['days_wrong']:.1f} of our method",
        f"and now {g['given']} do", f"also for {(o.longest_days[o.behaviour == 'rain'] >= 60).sum()} overflows with a spill of 60 days or more", f"{n['no working record']} overflows with a monitor that hardly worked",
        "two of them ({:.0f} and {:.0f} days wrong)".format(*sorted(tables_by_overflow().query("steady_before == True").days_wrong)[:-3:-1]),
        f"| **groundwater or mixed (this tool)** | {ours['called_groundwater']} | **{pct(ours['company_agrees'])}** | {pct(ours['of_the_company_s_found'])} |",
        *["| longest spill of {} days or more | {called_groundwater} | {} | {} |".format(k, pct(v["company_agrees"]), pct(v["of_the_company_s_found"]), **v) for k in (14, 30, 60) for v in [c["rules"][f"longest_spill_{k}_days"]]],
        "Of {all} Thames Water systems, {groundwater} are groundwater, {mixed} mixed, {not clear} not clear, {rain} rain and {hardly spills} hardly spills.".format(**less["Thames Water"]),
        "Of {all} Southern Water systems, {groundwater} is groundwater and {rain} are rain.".format(**less["Southern Water"]),
        f"the {len(follow)} overflows of the tool are not quite the {here['overflows'] + there['overflows']} of the test", f"with {settings['overflows']} overflows",
        f"| 20 km | up to 0.25 | {tried['level_and_rain', 20, 0.25]:.3f} |", f"| | up to 0.5 | {tried['recent_rain', None, 0.5]:.3f} |", f"| | up to 0.5 | {tried['any_rain', None, 0.5]:.3f} |",
        f"| 20 km | up to 0.25 | {tried['level_alone', 20, 0.25]:.3f} |", f"| nearest | up to 0.25 | {tried['nearest_level_alone', 20, 0.25]:.3f} |", f"Boreholes up to 30 km away gave {max(tried.values()):.3f}",
    ]
    said = text(METHOD)
    assert not [v for v in method if v not in said]


def test_the_page_says_what_the_results_say():
    m, page = tables.metrics(), (ROOT / "docs/index.html").read_text().replace("&#x27;", "'")
    page = re.sub(r"const DATA=.*", "", page)
    w, late, g = m["winter"], m["added_later"], m["borehole_given"]
    x, y, z = w["given_a_level_held_out"]["methods"], late["rivals"]["held_out"]["methods"], w["mixed_held_out"]["methods"]
    dates, steady = w["given_a_level_held_out"]["dates"], late["steady_before_the_winter"]
    r0 = lambda v: f"{v['days_wrong']:.0f}"  # noqa: E731
    for words in (
        f"{r0(x['level_and_rain'])} of {m['test_days']} days", f"Rain alone: {r0(x['recent_rain'])}. Last winter's dates: {r0(x['last_winter'])}", f"{g['given']} of {g['groundwater_or_mixed']}",
        f"a long spill at {dates['level_and_rain']['said_one_that_did_not_come']} of the 13 overflows that had none that winter. Recent rain alone did so at {dates['recent_rain']['said_one_that_did_not_come']}",
        f'{r0(z["level_and_rain"])} days wrong. Saying "it never spills" does nearly as well, with {r0(z["never"])}',
        f"Our method was wrong on {steady['steady_both']['methods']['level_and_rain']['days_wrong']:.0f} days at those {steady['steady_both']['overflows']}, and on {steady['not_steady_both']['methods']['level_and_rain']['days_wrong']:.0f} at the others",
        *[f"<span>{t}</span>" for t in ("Average of all boreholes within 20 km, and rain", "Nearest borehole, and rain", "Logistic regression on rain", "The same dates in either earlier winter")],
        *[f"<b>{r0(y[k])}</b>" for k in ("average_level_and_rain", "nearest_level_and_rain", "regression_on_rain", "same_days_in_either_winter")],
        "This test checks our word, not a level for one overflow.", *["{:.1f} to {:.1f} days".format(*y[k]["more_than_ours_90pct"]) for k in CLOSE],
    ):
        assert words in page, words
    assert "-0 to" not in page


def test_the_first_scores_did_not_move():
    x = tables.metrics()["winter"]["given_a_level_held_out"]["methods"]
    y = tables.metrics()["added_later"]["rivals"]["held_out"]["methods"]
    assert round(x["level_and_rain"]["days_wrong"], 1) == 29.5 and x["level_and_rain"]["days_wrong"] == y["level_and_rain"]["days_wrong"] and x["never"]["days_wrong"] == y["never"]["days_wrong"]


def test_the_examples_in_the_readme_are_what_the_tool_says():
    r, said = tool.overflow("WXW00478", look=False), text(README)
    assert r["why"].split(". ")[0] in said and f"{r['borehole']['name']}, {r['borehole']['km_away']} km away. {r['borehole']['in_words']}" in said and r["borehole"]["how_sure"].split("test: ")[0] in said
    now = re.search(r"it stood at ([\d.]+) m\. (That is .*?\))\.", said)
    b = r["borehole"]["long_spills_began_at"]
    assert now[2] in tool.compare({"level": float(now[1])}, b["lowest"], b["highest"], b["starts_on_record"])["means"]
    assert "Borehole: none. " + tool.overflow("TWL00292", look=False)["no_borehole"] in said


def test_no_page_or_readme_holds_a_fitted_level(shown):
    import pandas as pd

    fitted = pd.read_csv(ROOT / "results/fitted_levels.csv", index_col="id")
    at, d = {k: i for i, k in enumerate(shown["o"]["id"])}, shown["o"]
    assert not {"start", "stop", "after", "wet", "levels"} & set(d)
    page, readme = (ROOT / "docs/index.html").read_text(), text(README)
    for words in ("fitted", "start level", "stop level", "days were right"):
        assert words not in page.lower(), words
    assert "fitted" not in readme.lower()
    for i, f in fitted.iterrows():
        k = at[i]
        on_record = {v for s in d["long"][k] for v in s[2:4]}
        spoken = {tenth(v / 100) for v in on_record if v is not None}
        for level in (f.start_level, f.stop_level):
            assert round(100 * level) in on_record or round(100 * level) not in (d["lowest"][k], d["highest"][k])
            assert tenth(level) in spoken or not re.search(rf"(?<![\d.]){re.escape(tenth(level))} m\b", " ".join(d[c][k] for c in ("why", "record", "sure", "none", "warning", "beside")))
    r = fitted.loc["WXW00478"]
    assert f"{tenth(r.start_level)} m" not in readme and f"{tenth(r.stop_level)} m" not in readme


def test_no_text_promises_more_than_the_limits_allow():
    for p in [README, METHOD, ROOT / "docs/index.html", ROOT / "pyproject.toml", ROOT / "CITATION.cff", *(ROOT / "src").rglob("*.py"), *(ROOT / "scripts").glob("*.js"), ROOT / "scripts/build_answers.py", ROOT / "scripts/make_map.py"]:
        t = p.read_text().lower()
        for words in ("explains it best", "borehole to watch", "level to watch", "would be expected to", "stop soon after the rain does"):
            assert words not in t, (p.name, words)
        if p != METHOD:  # which says what was wrong with it
            assert "even heavy rain" not in t, p.name


def test_public_text_is_plain():
    files = [p for p in ROOT.rglob("*") if p.suffix in (".md", ".py", ".js", ".toml", ".cff", ".yml", ".json", ".html") and not {".pytest_cache", "__pycache__"} & set(p.parts) and p.name != "lookup.js"]
    for p in files:
        t = re.sub(r"const DATA=.*", "", p.read_text())  # the names of overflows are as published
        assert not re.search("[\u2013\u2014]", t), p
        assert "/Users" + "/" not in t, p
        assert not re.search(r"[\w.]+@[\w-]+\.(com|co\.uk|org|net)\b", t), p
    assert sum(p.stat().st_size for p in (ROOT / "data").iterdir()) < 15e6
