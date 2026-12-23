# sewer-groundwater-england

**Is this sewer overflow filling with groundwater or with rain?**

In chalk and gravel country, groundwater leaks into village sewers in wet winters. They can stay full for weeks. Sewage then spills into
streams, or has to be taken away by tanker, long after the rain has stopped. At Markyate on the River Ver, a
[news report of January 2025](https://www.yahoo.com/news/thames-water-pumps-sewage-chalk-120000633.html) counted more than 1,000 hours of
spill in about six weeks. In Hampshire, tankers used to be needed near Andover when the pumping stations could not take
["the combined volume of sewage and groundwater"](https://www.amporthantsparishcouncil.gov.uk/shared/attachments.asp?f=2a0f2d32-ab84-4b5e-8f50-b1ac3a2b4d33.pdf&o=Summary-of-SW%3APPPF-Quarterly-Meeting-January-2025.pdf).
That was before the sewers there were relined.

The spill records and the borehole records are both public. This tool puts them side by side, for 14,354 storm overflows in England from
January 2024 to October 2026.

- A **parish flood lead** asks why the overflow is still running two weeks after the rain.
- A **council drainage officer** asks which overflows in the county behave like groundwater, before asking the water company what it plans for them.
- A **river group** asks whether a long spill is about rain, groundwater, or something the record cannot explain.

[Open the demo map](https://air-and-flood-consultants.github.io/sewer-groundwater-england/) · [Method](docs/METHOD.md) ·
[Data and licences](DATA-LICENCES.md)

## What we found

- **115 overflows have long spills that go with groundwater.** 68 behave like a sewer full of groundwater and 47 like a mix. Half of them had a
  spill of 69 days or more. Wiltshire has 15, Dorset 14 and Oxfordshire 10. A long spill here is 14 days or more from the first day to the last, and can have breaks of up to 3 days.
- **For only 15 of the 115 can we name one borehole.** We leave out each winter in turn and look again. At 72 another borehole wins, at 10 the level that fits the spills
  moves by more than half a metre, and 18 had too few long spills to check. For those 100 the tool names no borehole and gives no level.
- **For the 15 the tool shows a record, not a forecast.** It gives the borehole and its lowest and highest level when a long spill really began. (One of them has
  no such level on record.) In our test
  the level did not work as a forecast for single overflows, so the tool does not say at what level a spill will start or stop.
- **Most long spills go with the rain.** 1,870 overflows had a spill of 14 days or more. 1,499 of them spill mostly in wet weather. But 629 of those ran for 30 days or
  more, and groundwater may be part of a spill that long.
- **479 overflows are not clear.** They go on in dry weather. But 256 of them follow no open borehole, and 223 had no long spill to compare with one.
- **62 quiet overflows have no working record.** They hardly spill on paper, but their monitors worked under half of the time, or for an unknown time, in both years.

**The test.** We learned the levels from January 2024 to October 2025. Then we asked each method, for each day from November 2025 to April
2026, whether the overflow was spilling for 12 hours or more. The table is for 59 overflows in parts of England that were kept out of every
choice we made. On average each spilled on 50 of the 181 days.

**What the test supports is our word, not a level for one overflow.** At the overflows we call groundwater or mixed, taken together, the groundwater level with rain tells the
spilling days better than rain alone does.

**The gain comes from using the groundwater level together with rain. Choosing one borehole does not clearly beat the average of all of them.**

| Method | Days wrong, of 181 | Extra days wrong, 90% range |
|---|---|---|
| **Our method: borehole level and recent rain** | **29** | |
| Borehole level alone | 36 | 3 to 12 |
| Nearest borehole alone | 38 | 3 to 12 |
| Rain alone, over up to 90 days | 40 | 5 to 16 |
| Recent rain alone | 41 | 4 to 18 |
| The same dates as last winter | 43 | 4 to 21 |
| Saying it never spills | 50 | 7 to 32 |
| *Added later, after a review:* | | |
| Average of all boreholes within 20 km, and recent rain | 31 | -1.3 to 4.6 |
| Nearest borehole, and recent rain | 32 | -0.1 to 5.8 |
| Logistic regression on rain | 36 | 2 to 12 |
| The same dates in either earlier winter | 66 | 30 to 43 |

- **Start and stop.** 46 of the 59 had a long spill that winter. Our method saw 41 of them. Half of its start dates were within 9 days and half of its
  stop dates within 6 days. Last winter's dates were 28 and 22 days out. It also called a long spill
  at 7 of the 13 that had none, where recent rain alone did so at 1.
- **It is not a forecast.** The test gave each method the level and the rain of the day itself. To guess tomorrow, "the same as today" is
  far better: 8 days wrong against 27. It is still better four weeks ahead, 50 against 58.
- **The mixed group is weak.** For the 18 mixed overflows in the test, saying "it never spills" does nearly as well: 31 days wrong against 29. The gain over recent rain
  is not certain either: 29 against 34, and the range runs from 2 days worse to 12 days better.
- **For the overflows we call rain, the borehole does not help.** Recent rain alone does as well or better there.
- **A named borehole is no better as a forecast.** We asked which overflows would have passed our check for naming a borehole before the test winter. Only 9 of the 129 in all of
  England would. Our method was wrong on 61 days at those 9 and on 27 at the other 120. Nine are few, but this gives no reason to use a borehole level as a
  forecast. This score was added later.

**Our word is strict.** Southern, Thames and Wessex Water give a reason for the spills in their yearly returns. Where we say groundwater or
mixed, they give groundwater as the reason for 79%, against 24% of all their overflows. But we find only 13% of the overflows they put down to groundwater. Most
of the others spill with the rain in our record. Both can be true: high groundwater leaves less room in the pipe, so rain makes it spill sooner.
**So "rain" does not mean "no groundwater".**

## Use it

Not a programmer? The [demo map](https://air-and-flood-consultants.github.io/sewer-groundwater-england/) needs nothing installed. Type a postcode, a
village or the name of an overflow. The rest is for whoever looks after your data. You need [Python](https://www.python.org/downloads/) 3.10 or
later and [Git](https://git-scm.com/downloads). Type the commands into a terminal (Terminal on a Mac, PowerShell on Windows).

```bash
pip install git+https://github.com/air-and-flood-consultants/sewer-groundwater-england
```

**What is near me?** Give a full postcode, a village, or latitude and longitude:

```bash
sewer-groundwater near "King's Somborne" --km 5
```

**One overflow**, by its official number or its name:

```bash
sewer-groundwater overflow WXW00478
```

```
GREAT BADMINTON WWTW (WXW00478), Wessex Water, South Gloucestershire
Behaves like: GROUNDWATER. It goes on spilling in dry weather: on dry winter days it spilled 55% as long as on an average winter day. ...
Borehole that its long spills follow: DIDMARTON 2, 4.5 km away.
The 6 long spills whose start is on record began with the level there at 105.8 to 111.8 m above sea level.
Now: On 2026-12-19 it stood at 111.2 m. That is within the levels at which long spills began in this record (6 starts since January 2024).
The reading is 4 days old.
The same borehole is found when any one winter is left out. The levels are a record of past spills. They did not work as a forecast in our test: ...
```

Most overflows get no borehole. For Markyate (TWL00292) the same command says:

```
Borehole: none. Its spills go with the groundwater level in the area, but no single borehole can be named, because another one wins when a winter is left out.
```

**Which overflows in this county go with groundwater?**

```bash
sewer-groundwater council Wiltshire
```

Put `--json` before the command to get every number. "Now" comes from the Environment Agency's live service. If it does not answer, the tool says so and
the rest still works. `--no-live` skips it.

### With an AI assistant

The same three questions are available to Claude, ChatGPT and other assistants that can use tools through the Model Context Protocol (MCP), the
common way to plug a program into an assistant:

```bash
pip install "sewer-groundwater-england[mcp] @ git+https://github.com/air-and-flood-consultants/sewer-groundwater-england"
```

Then add a local server that runs the command `sewer-groundwater-mcp`.

## What is new here

Records of spills are public, and water companies write plans with trigger levels for single villages. The Environment Agency has looked at
[spills on dry days](https://environmentagency.blog.gov.uk/2024/08/28/what-are-dry-day-spills), and
[researchers](https://www.nature.com/articles/s41545-021-00108-3) have used machine learning on the flow at two works to find spills nobody
reported. We did not find an open tool for England that:

1. sets each storm overflow beside the boreholes around it and says whether it behaves like groundwater or rain;
2. names a borehole only where the same one is found when any one winter is left out, and shows its level when each long spill began;
3. publishes its test on a winter and places it had not seen, beside rain alone, last winter's dates and the average of all boreholes.

If you know of one, please open an issue and we will link to it.

## Limits

- **It is not a finding about a company or a village.** It says how the record behaves and how sure that is. It does not replace a drainage survey.
- **A spill to a river is not sewage in homes.** The record holds spills to rivers, streams, the sea or the ground, and nothing about flooding indoors.
- **Only storm overflows with a monitor are in it.** Emergency pumping into a stream and tankers are not, so a village can have groundwater trouble that does
  not show here.
- **The words shown are not exactly the tested ones.** They are learned from the whole record, to October 2026. For the test they were learned from the record before that winter.
- **Two or three winters are few.** 14 of the 115 rest on one long spill.
- **For 19 of the 115 the link with groundwater is loose.** Even with the borehole that fits best, level and rain tell their spilling days hardly better than saying they never spill. The tool says so.
- **The levels are a record of past spills.** They are the lowest and highest level at which a long spill began. At some overflows these are several metres apart. "Now" only sets the latest
  reading, with its age, beside that record. It does not say that a spill is near.
- **The borehole is often far away.** Half of the 15 are more than 14 km from the overflow. It is the one that moves with the spills, not proof of a link underground.
- **Mending a sewer changes the groundwater level at which it spills.** The record cannot see relining or new pumps.
- **Monitors stick and fail.** A spill of many weeks can be a broken sensor. The tool warns when a spill lasted more than a year, and when the
  monitor worked under 80% of the time in a year.
- **Some things were added after we had seen the first scores,** most of them after a review: the check that a borehole must pass before we name it, the decision to show no start or stop level, four more rivals, the words "no
  working record", the warnings and the wording for "rain". The [method](docs/METHOD.md) lists each one and why. The tested method, the words groundwater and mixed, and the first scores did
  not change.
- **It does not cover Wales, Scotland or Northern Ireland.**

## Rebuild it

`data/` holds the small tables the tool needs. To rebuild them, download the one file named at the end of [DATA-LICENCES.md](DATA-LICENCES.md), then run these in
order. The scripts fetch about 0.5 GB, one request at a time. The borehole and rain step takes about an hour.

```bash
pip install -e ".[build,mcp,test]"
```
```bash
python scripts/fetch_spills.py --raw <folder>
```
```bash
python scripts/build_spills.py --raw <folder>
```
```bash
python scripts/fetch_levels.py --raw <folder>
```
```bash
python scripts/build_places.py --raw <folder>
```
```bash
python scripts/build_data.py --raw <folder>
```
```bash
python scripts/choose_settings.py
```
```bash
python scripts/evaluate.py
```
```bash
python scripts/build_answers.py
```
```bash
python scripts/check_labels.py
```
```bash
python scripts/make_map.py
```
```bash
pytest
```

Give `<folder>` as a full path, outside the repo.

## Licence

Code: Apache 2.0. Data: Open Government Licence v3.0, see [DATA-LICENCES.md](DATA-LICENCES.md). Made by
[Air & Flood Consultants](https://www.airandfloodconsultants.co.uk).
