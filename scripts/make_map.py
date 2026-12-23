"""Write the demo page: docs/index.html and docs/lookup.js.

    python scripts/make_map.py

The page holds the same tables as the tool. Postcodes and place names are in lookup.js, which the page loads only when somebody searches.
"""

from __future__ import annotations

import base64
import html
import json
import zlib

import numpy as np
import pandas as pd
from pyproj import Transformer

import page
from study import ROOT, spilling, tables  # first: it puts src on the path
from sewer_groundwater.tool import NOTE, ORDER

SHORT = {"groundwater": "Behaves like groundwater", "mixed": "Mixed", "not clear": "Not clear", "rain": "Behaves like rain", "hardly spills": "Hardly spills", "no working record": "No working record"}
COLOURS = {"groundwater": "#257de0", "mixed": "#00b894", "not clear": "#8d949c", "rain": "#f47230", "hardly spills": "#c3c8cd", "no working record": "#4a4f55"}

CONTROLS = """<div class="ask"><label for="find">Postcode, village or overflow</label><input id="find" type="search" placeholder="SO20 6BE, or Hambledon, Hampshire" autocomplete="off">
<label for="km">within</label><select id="km"><option value="3">3 km</option><option value="5" selected>5 km</option><option value="10">10 km</option></select><button id="go">Look</button>
<label for="show">Show</label><select id="show"><option value="all">all overflows</option><option value="0 1">groundwater and mixed</option><option value="0">groundwater</option><option value="1">mixed</option><option value="2">not clear</option><option value="3">rain</option><option value="5">no working record</option><option value="named">with a named borehole</option></select></div>
<p id="said" role="status"></p>"""
CSS = """<style>.ask{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 6px;font-size:15px}.ask label{color:var(--ink2)}.ask input{flex:1 1 230px;min-width:0}
.ask input,.ask select,.ask button{font:inherit;padding:7px 10px;border:1px solid #b9bfc6;border-radius:6px;background:#fff;color:var(--ink)}.ask button{background:#1757ac;border-color:#1757ac;color:#fff}
#said{min-height:1.5em;margin:0 0 6px;font-size:14px;color:var(--ink2)}.link{border:0;background:none;color:#1757ac;font:inherit;padding:2px 4px;text-decoration:underline;cursor:pointer;text-align:left}
.panels{display:flex;flex-wrap:wrap;gap:14px;margin-top:14px;align-items:flex-start}.panel{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:14px 16px;min-width:0}
#near{flex:1 1 270px;max-height:640px;overflow:auto}#one{flex:3 1 480px}.panel h3{font-size:17px;margin:0 0 4px}.panel p{margin:6px 0}.panel h3 i,.row i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:8px;flex:none}
.sub{color:var(--ink2);font-size:14px}.row{display:flex;align-items:baseline;width:100%;border:0;border-top:1px solid var(--line);background:none;font:inherit;font-size:14px;padding:7px 2px;text-align:left;cursor:pointer;color:var(--ink)}.row:hover{background:#f1f5fa}.row small{display:block;color:var(--ink2);font-size:13px}
.chart svg{width:100%;height:auto;font-size:12px;fill:#5c5c5c;touch-action:pan-y}.chart .lab{fill:#191919;paint-order:stroke;stroke:#fff;stroke-width:3px}.warn{border-left:4px solid #f47230;padding-left:10px}.read{font-size:14px;color:var(--ink2);min-height:1.5em}.long{margin:0}th{white-space:normal}.long th{cursor:default}
.bore i{display:block;width:14px;height:14px;background:#257de0;border:2px solid #191919;transform:rotate(45deg)}.words dt{font-weight:600;margin-top:8px}.words dd{margin:0;color:var(--ink2)}
.bars+p,.panels+p{font-size:14px;color:var(--ink2)}.txt{max-width:75ch}@media(max-width:600px){#near{max-height:320px}.chart svg{font-size:19px}.chart .lab{font-size:17px}.bar{grid-template-columns:1fr 40px;gap:4px 10px}.bar span{grid-column:1/-1}th,td{white-space:normal;padding:7px 6px}.long th,.long td{padding:7px 4px;font-size:13px}}</style>"""


def lookup():
    z = np.load(ROOT / "data/postcodes.npz")
    raw = b"".join((z["de"].astype("<i4").tobytes(), z["dn"].astype("<i4").tobytes(), z["count"].astype("<i4").tobytes(), z["ending"].astype("<i2").tobytes()))
    p = pd.read_csv(ROOT / "data/places.csv.gz", keep_default_na=False)
    areas = sorted(set(p.council) | set(p.county))
    at = {a: i for i, a in enumerate(areas)}
    d = {"sectors": z["sector"].tolist(), "postcodes": base64.b64encode(zlib.compress(raw, 9)).decode(), "areas": areas,
         "places": {"name": p.name.tolist(), "size": p["size"].tolist(), "e": p.e.astype(int).tolist(), "n": p.n.astype(int).tolist(), "council": [at[c] for c in p.council], "county": [at[c] for c in p.county]}}
    (ROOT / "docs/lookup.js").write_text(
        "const LOOKUP=" + json.dumps(d, separators=(",", ":"), ensure_ascii=False) + ";\nfor(const k of ['council','county'])LOOKUP.places[k]=LOOKUP.places[k].map(i=>LOOKUP.areas[i]);\n"
        "if(typeof module!=='undefined')module.exports=LOOKUP;\n")


def runs(days):
    d = np.flatnonzero(np.diff(np.r_[0, days.astype(int), 0]))
    return [[int(a), int(b - a)] for a, b in zip(d[::2], d[1::2])]


def data():
    s = tables.series()
    o = tables.overflows().join(tables.answers())
    o["rank"] = o.behaviour.map({w: i for i, w in enumerate(ORDER)})
    lon, lat = Transformer.from_crs(27700, 4326, always_xy=True).transform(o.e.to_numpy(float), o.n.to_numpy(float))
    companies, councils = sorted(o.company.unique()), sorted(o.council.unique())
    reasons = sorted(o.company_reason_2025.dropna().unique())
    b = tables.boreholes().loc[sorted(o.shown_borehole.dropna().unique())]
    blon, blat = Transformer.from_crs(27700, 4326, always_xy=True).transform(b.e.to_numpy(float), b.n.to_numpy(float))
    bore, col = {k: i for i, k in enumerate(b.index)}, {k: i for i, k in enumerate(s["overflows"])}
    cm = lambda v: None if pd.isna(v) else int(round(v * 100))  # noqa: E731
    text = lambda c: [v if isinstance(v, str) else "" for v in c]  # noqa: E731
    last = len(s["days"]) - 1
    level = {k: i for i, k in enumerate(s["boreholes"])}
    given = o.shown_borehole.notna()
    ticks = [[int((d - s["days"][0]).days), t] for d, t in ((pd.Timestamp(f"{y}-{m:02d}-01"), str(y) if m == 1 else "July") for y in (2024, 2025, 2026) for m in (1, 7))]
    return {
        "o": {
            "id": o.index.tolist(), "name": o["name"].tolist(), "company": [companies.index(c) for c in o.company], "council": [councils.index(c) for c in o.council],
            "river": text(o.river), "lat": np.round(lat, 5).tolist(), "lon": np.round(lon, 5).tolist(), "e": o.e.astype(int).tolist(), "n": o.n.astype(int).tolist(),
            "behaviour": o["rank"].tolist(), "why": o.why.tolist(), "hours": [[round(v) for v in h] for h in o[["hours_2024", "hours_2025", "hours_2026"]].to_numpy(float).tolist()],
            "longest": o.longest_days.tolist(), "long": [[[*x, int(x[0] + x[1] - 1 >= last)] for x in json.loads(v)] if isinstance(v, str) else [] for v in o.long_spell_list],
            "bore": [bore[k] if isinstance(k, str) else -1 for k in o.borehole], "km": [None if pd.isna(v) else v for v in o.borehole_km],             "lowest": [cm(v) for v in o.began_lowest], "highest": [cm(v) for v in o.began_highest], "starts": [0 if pd.isna(v) else int(v) for v in o.began_known],
            "shown": [bore[k] if isinstance(k, str) else -1 for k in o.shown_borehole], "shownkm": [None if pd.isna(v) else v for v in o.shown_km], "none": text(o.why_no_borehole), "warning": text(o.warning),
            "record": text(o.record), "beside": text(o.beside_company), "sure": text(o.how_sure),
            "says": [reasons.index(v) if isinstance(v, str) else -1 for v in o.company_reason_2025], "runs": [runs(spilling(s["hours"][:, col[k]])) if g else [] for k, g in given.items()],
        },
        "b": {"name": b["name"].tolist(), "measure": b.measure.tolist(), "lat": np.round(blat, 5).tolist(), "lon": np.round(blon, 5).tolist()},
        "level": [[None if np.isnan(v) else int(round(float(v) * 100)) for v in s["level"][:, level[k]]] for k in b.index],
        "companies": companies, "councils": councils, "reasons": reasons, "words": [[w] for w in ("Behaves like groundwater.", "Behaves like a mix of groundwater and rain.", "Not clear.", "Behaves like rain.", "Hardly spills.", "No working record.")], "note": NOTE, "first": [2024, 0, 1], "ticks": ticks,
    }, o


def words(o):
    """What each word means, with its colour."""
    said = {
        "groundwater": "It goes on spilling in dry weather, and its long spills come when groundwater in the area is high. We name a borehole only where the same one is found when any one winter is left out.",
        "mixed": "It partly goes on in dry weather, and its long spills come when groundwater in the area is high. This is the weak group in our test.",
        "not clear": "It goes on in dry weather, but no open borehole follows it, or it had no long spill to compare with one. It can still be groundwater, or a blockage, a failed pump or a monitor that stuck.",
        "rain": "It spills mostly in wet weather. Groundwater may still take up room in the pipes, or be part of a long spill.",
        "hardly spills": "Fewer than 10 days with a spill since January 2024.",
        "no working record": "Hardly any spills on record, but the monitor worked under half of the time, or for an unknown time, in both 2024 and 2025. It may have spilled unseen.",
    }
    n = o.behaviour.value_counts()
    return '<p>A spilling day has 12 hours of spill or more. A long spill is 14 days or more from the first such day to the last, and can have breaks of up to 3 days.</p><dl class="words">' + "".join(f'<dt><i style="display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:8px;background:{COLOURS[w]}"></i>{SHORT[w]}: {n[w]:,}</dt><dd>{html.escape(said[w])}</dd>' for w in ORDER) + "</dl>"


def by_council(o):
    c = o.groupby("council").behaviour.value_counts().unstack(fill_value=0).reindex(columns=ORDER, fill_value=0)
    c["all"] = c.sum(axis=1)
    c["named"] = o.groupby("council").borehole.count()
    c["long"] = o[o.behaviour.isin(["groundwater", "mixed"])].groupby("council").longest_days.max()
    c = c[c.groundwater + c.mixed > 0].sort_values(["groundwater", "mixed"], ascending=False)
    return page.table(["Council", "Behave like groundwater", "Mixed", "Not clear", "With a named borehole", "All overflows", "Longest spill of the first two, days"], [[k, *(int(r[v]) for v in ["groundwater", "mixed", "not clear", "named", "all", "long"])] for k, r in c.iterrows()])


def main():
    (ROOT / "docs").mkdir(exist_ok=True)
    lookup()
    d, o = data()
    m = tables.metrics()
    w = m["winter"]["given_a_level_held_out"]
    x = w["methods"]
    n = o.behaviour.value_counts()
    long, named, given = o[o.long_spills > 0], int(o.borehole.notna().sum()), int(n["groundwater"] + n["mixed"])
    tiles = [
        (f"{given:,}", f"overflows whose long spills go with groundwater, of {len(long):,} that had a spill of 14 days or more"),
        (f"{named} of {given}", "where the same borehole is found when any one winter is left out. For the others none can be named"),
        (f"{x['level_and_rain']['days_wrong']:.0f} of {m['test_days']} days", f"wrong in a winter and places it had not seen. Rain alone: {x['recent_rain']['days_wrong']:.0f}. Last winter's dates: {x['last_winter']['days_wrong']:.0f}"),
        (f"{n['not clear']:,}", "not clear: they go on in dry weather, but follow no open borehole or had no long spill to compare"),
    ]
    names = [("level_and_rain", "Borehole level and rain (our method)", False), ("recent_rain", "Recent rain alone", True), ("any_rain", "Rain alone, over up to 90 days", True), ("level_alone", "Borehole level alone", True), ("nearest_level_alone", "Nearest borehole alone", True),
             ("never", "Saying it never spills", True), ("last_winter", "The same dates as last winter", True)]
    y = m["added_later"]["rivals"]["held_out"]["methods"]
    later = [("average_level_and_rain", "Average of all boreholes within 20 km, and rain"), ("nearest_level_and_rain", "Nearest borehole, and rain"), ("regression_on_rain", "Logistic regression on rain"), ("same_days_in_either_winter", "The same dates in either earlier winter")]
    top = max([x[k]["days_wrong"] for k, _, _ in names] + [y[k]["days_wrong"] for k, _ in later])
    mixed, dates = m["winter"]["mixed_held_out"]["methods"], w["dates"]
    none = w["overflows"] - dates["level_and_rain"]["had_long_spill"]
    steady, others = (m["added_later"]["steady_before_the_winter"][k] for k in ("steady_both", "not_steady_both"))
    wrong = lambda q, k: f"{q[k]['days_wrong']:.0f}"  # noqa: E731
    body = f"""<div class="panels"><div class="panel" id="near" hidden></div><div class="panel" id="one" hidden></div></div>
<h2>What the words mean</h2><div class="panel">{words(o)}</div>
<h2>The test: a winter and places it had not seen</h2>
<p class="txt"><b>This test checks our word, not a level for one overflow.</b> At the overflows we call groundwater or mixed, taken together, the groundwater level with rain tells the spilling days better than rain alone does.</p>
<p class="txt">Each method learned from January 2024 to October 2025. Then it said, day by day, whether the overflow would be spilling for 12 hours or more from November 2025 to April 2026, given the borehole level and the rain of that day. These are the {w['overflows']} overflows in held-out squares that the record before the winter had already marked as groundwater or mixed. On average each spilled on {w['days_spilling']:.0f} of the {m['test_days']} days. The bars show days wrong, so shorter is better.</p>
{page.bars([(t, x[k]['days_wrong'], b) for k, t, b in names], top=top, fmt='{:.0f}')}
<p>90% range of the gap to rain alone: {gap(x['recent_rain'])}. To last winter's dates: {gap(x['last_winter'])}. The ranges come from drawing whole 25 km squares.</p>
<p class="txt"><b>Four more rivals, added later after a review.</b> The same overflows and days.</p>
{page.bars([(t, y[k]['days_wrong'], True) for k, t in later], top=top, fmt='{:.0f}')}
<div class="txt"><p><b>So the gain comes from using the groundwater level together with rain.</b> Choosing one borehole does not clearly beat the average of all of them or the nearest one with rain: the 90% ranges of the gap, {gap(y['average_level_and_rain'], 1)} and {gap(y['nearest_level_and_rain'], 1)}, both take in zero.</p></div>
<h3>Where the test was weak</h3><ul class="txt">
<li>Our method called a long spill at {dates['level_and_rain']['said_one_that_did_not_come']} of the {none} overflows that had none that winter. Recent rain alone did so at {dates['recent_rain']['said_one_that_did_not_come']}.</li>
<li>The mixed group ({m['winter']['mixed_held_out']['overflows']} overflows): {wrong(mixed, 'level_and_rain')} days wrong. Saying "it never spills" does nearly as well, with {wrong(mixed, 'never')}.</li>
<li>It is no forecast for one overflow, not even where a borehole holds up. Before the test winter, {steady['overflows']} of {steady['overflows'] + others['overflows']} overflows would have passed the check we now ask for before we name a borehole. Our method was wrong on {wrong(steady['methods'], 'level_and_rain')} days at those {steady['overflows']}, and on {wrong(others['methods'], 'level_and_rain')} at the others. They are few, but this gives no reason to use a borehole level as a forecast. So we show only a record: the levels at which long spills really began. This was also added later.</li></ul>
<h2>Where overflows go with groundwater, by council</h2>{by_council(o)}
<h2>What this does not tell you</h2><ul class="txt">{''.join(f'<li>{t}</li>' for t in LIMITS)}</ul>"""
    text = page.render(
        title="Is this sewer overflow filling with groundwater or with rain?",
        lede="In chalk and gravel country, groundwater leaks into village sewers in wet winters. They can spill for weeks after the rain has stopped. "
        f"This map sorts {len(o):,} storm overflows in England by how they behaved from January 2024 to October 2026. "
        f"For {named} of the {given} that go with groundwater it also names a borehole, with its level when long spills began.",
        tiles=tiles, data=d, map_js=(ROOT / "scripts/search.js").read_text() + (ROOT / "scripts/map.js").read_text(),
        legend_html=page.legend([(COLOURS[w], SHORT[w]) for w in ORDER]), body=body,
        footer="Contains Environment Agency information © Environment Agency and/or database right 2026. Contains OS data © Crown copyright and database right 2026. Contains Royal Mail data © Royal Mail copyright and database right 2026. "
        "Source: Office for National Statistics. All licensed under the Open Government Licence v3.0. "
        '<a href="https://github.com/air-and-flood-consultants/sewer-groundwater-england">Code, method and limits</a>. Made by <a href="https://www.airandfloodconsultants.co.uk">Air &amp; Flood Consultants</a>.',
        centre=(52.9, -1.6), zoom=6)
    text = text.replace('<div id="map"', CONTROLS + '<div id="map"', 1).replace("</head>", CSS + "</head>", 1).replace("Map. The table below holds the same results.", "Map of storm overflows in England. The search above and the table below hold the same results.")
    (ROOT / "docs/index.html").write_text(text)
    print({p.name: f"{p.stat().st_size / 1e6:.2f} MB" for p in (ROOT / "docs").iterdir()})


def gap(r, k=0):
    lo, hi = (v if round(v, k) else 0.0 for v in r["more_than_ours_90pct"])  # no "-0"
    return f"{lo:.{k}f} to {hi:.{k}f} days"


LIMITS = [
    "It is not a finding about a company or a village, and it does not replace a drainage survey.",
    "The record is of spills to a river, a stream, the sea or the ground. It is not a record of sewage in homes.",
    "It covers storm overflows with a monitor. Emergency pumping into streams and tankers are not in it, so a village can have groundwater trouble that does not show here.",
    "Rain is the word for an overflow that spills mostly in wet weather. The companies put many of those down to groundwater too, because high groundwater leaves less room in the pipe.",
    "Sealing or enlarging a sewer changes the groundwater level at which it spills. The record cannot see such work.",
    "A monitor can stick or fail. A spill of many weeks may be a broken sensor, and a quiet overflow may have a dead one. The page warns where a monitor worked under 80% of a year.",
    "Two or three winters are few. That is why most overflows get no borehole: another one wins when a winter is left out. The levels we show are a record of past spills, not a forecast.",
    "Only boreholes with an open daily record are used. Many villages have none close by.",
    "It does not forecast a spill. At some overflows long spills have begun at levels several metres apart.",
]

if __name__ == "__main__":
    main()
