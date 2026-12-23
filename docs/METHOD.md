# Method

## The record of spills

The water companies time every spill at every storm overflow and the Environment Agency publishes the start and stop times. We read all of
2024, all of 2025 and January to October 2026. Starts and stops that overlap or touch are joined, and the hours are shared out over the days.
Our yearly hours match the companies' own annual returns.

- **A spilling day** is a day with 12 hours of spill or more.
- **A long spill** is a stretch of 14 days or more from the first spilling day to the last, with breaks of up to 3 days inside it.

Overflows are matched by their official number. Place, name and river come from the latest annual return. For about 110 overflows the 2024 and
2025 returns give places more than 1 km apart. They are left out of the test, and the tool says so when you ask about one. Welsh places are left
out.

## Boreholes and rain

Borehole levels are the 9 am reading of each day at the Environment Agency's logged boreholes. The service has no daily average for boreholes and
suggests 9 am. Readings marked suspect are dropped, single-day jumps of more than 3 metres are taken out, and gaps of up to two weeks are filled
with a straight line. A borehole needs readings on more than 60% of days.

Rain is the daily total at the Environment Agency's gauges, from 9 am to 9 am. At each overflow we take the middle one of the three nearest gauges,
so that one gauge stuck at zero does no harm. A **dry day** has no rain above 0.25 mm on that day or the two days before, at any of the three
gauges. The Environment Agency [uses the same amount](https://environmentagency.blog.gov.uk/2024/08/28/what-are-dry-day-spills) for its dry day
spills, over the day itself and the 24 hours before it. Our rain day starts at 9 am, so we need the third day to cover that.

## The words

Two numbers decide the word for an overflow.

1. **Does it go on in dry weather?** Hours of spill on dry days from November to April, as a share of hours on an average day of the same months.
   Rain gives about 0. A sewer that has filled with groundwater goes on spilling for days after the rain, which gives 0.5 to 1.
2. **Does it follow a borehole?** The spilling days that the best borehole level within 20 km accounts for, after taking off the days it gets wrong
   the other way, as a share of all its spilling days.

| Word | Goes on in dry weather | Follows a borehole |
|---|---|---|
| groundwater | 0.5 or more | half or more |
| mixed | 0.3 to 0.5 | half or more |
| not clear | 0.3 or more | less than half, or no borehole, or no long spill to compare |
| rain | under 0.3 | not asked |
| hardly spills | fewer than 10 days with a spill | not asked |
| no working record | fewer than 10 days with a spill, and a monitor that worked under half of the time, or for an unknown time, in both 2024 and 2025 | not asked |

For every other word the tool warns when the monitor worked under 80% of the time in 2024 or in 2025. That is so for 1,112 overflows. For 127 overflows the share is not on record for at least one of the two years, and the tool says that too. The share comes from the companies' annual returns.

## The method in the test: a level at which it starts and stops

For each overflow the method is a switch. It follows one number: the borehole level plus recent rain turned into metres. The switch goes on when
that number reaches the **start level**. It stays on until the number falls below a lower **stop level**. Recent rain is a running total that fades
over 5 or 10 days.

The start level, the stop level, the borehole and the weight of the rain are the ones that get the fewest days wrong. We try up to 25 boreholes
within 20 km.

### When the tool names a borehole

The best borehole is often best by a hair. So the tool names one only where all of these hold on the whole record, January 2024 to October 2026:

1. leaving out each winter in turn (January to April 2024, November 2024 to April 2025, November 2025 to April 2026) gives the same borehole, and a start level within 0.5 m;
2. the levels are right on at least 5 more days in 100 than saying it never spills;
3. there are at least two long spills.

If the days that are left hold no long spill, there is nothing to fit, so the overflow does not pass. Of the 115 groundwater or mixed overflows, 15 pass.

| Why the other 100 do not | Overflows |
|---|---|
| another borehole wins when a winter is left out | 72 |
| only one long spill | 14 |
| the start level moves by more than 0.5 m | 10 |
| without one of the winters there is no long spill left | 4 |

An overflow is counted once, at the first reason that holds, in this order: one long spill, none left, another borehole, start level. Without January to April 2024 the borehole changes at 46 overflows, without
the next winter at 48 and without the last at 49. For the 100 the tool says that no single borehole can be named, and why. At 19 of the 115 even the borehole that fits best, with rain, is right on fewer than 5 more days in 100 than saying it never spills. They keep
their word, but the tool calls the link with groundwater loose there. The chart on the page
then shows the closest match as an illustration, without levels, and says so.

For the 15 the tool shows the lowest and highest level at which a long spill **really began**, and the level at the start and end of each one. That is a record of past spills. A spill already running on 1 January 2024, or
one that began on a day with no reading, has no start level. "Now" sets the latest reading, with its age, beside that record.

**The tool does not show the start and stop level fitted here**, because they did not work as a forecast for single overflows (see "Is a named borehole a better forecast?" below). They are used in the test and in
the limits above. For checking, the 15 pairs from the whole record are in `results/fitted_levels.csv`.

The words are learned from the whole record. For the test they were learned from the record before the winter. So the 115 overflows of the tool are not quite the 129 of the test.

## What was fixed before the test

We fixed these before looking at the test winter, on 23 December 2026.

- **The test winter:** 1 November 2025 to 30 April 2026, 181 days. The levels are learned from 1 January 2024 to 31 October 2025.
- **The places kept out:** 30% of the 25 km squares of the National Grid that had a long spill before the test, drawn at random. They took no part in any choice.
- **The settings.** We chose them on the other squares, with 526 overflows. We learned on January to October 2024 and compared on November 2024 to April 2025.
  The measure was the overlap: days both spilling and called, over days that were either. Of the settings within 0.01 of the best we took the shortest reach.
- **The words** and their limits in the table above.
- **The headline:** days wrong out of 181, for the overflows the record before the winter calls groundwater or mixed, in the places kept out. The method had to beat
  recent rain alone and last winter's dates, with a 90% range clear of zero. If it had not, we would have stopped.
- **The ranges** come from drawing whole squares again and again, 2,000 times, not days. Overflows in one square share their rain and their boreholes.

What we had seen before that: the number of long spills in each month to October 2026, to be sure the last winter had some, and the monthly hours of the overflows that companies
put down to groundwater. We had looked at no borehole level and no rain after October 2025.

| Method | Borehole within | Stop level below start | Overlap in the settings winter |
|---|---|---|---|
| Borehole level and recent rain | 20 km | up to 0.25 | 0.404 |
| Recent rain alone | | up to 0.5 | 0.388 |
| Borehole level alone | 20 km | up to 0.25 | 0.296 |
| Rain alone, over up to 90 days | | up to 0.5 | 0.319 |
| Nearest borehole alone | nearest | up to 0.25 | 0.194 |

The third column is in standard deviations of the level or of the rain total. Boreholes up to 30 km away gave 0.409, too little to justify the distance. In that
winter the gain over recent rain was not clear: about 25 days wrong against 29 for the groundwater and mixed overflows, with a range that took in zero.

One thing was corrected before the test was opened. The first draw of squares used all squares in the file, so it moved when the 2026 data came in. It now uses only squares with a long spill
before the test. Every overflow used for the settings stayed on its side.

## The test

The test was opened once. 860 overflows with a long spill before the winter could be scored, 304 of them in the places kept out. "Extra" is how many more days the
method gets wrong than ours, as a 90% range.

| Method | 59 groundwater or mixed, places kept out | Extra | 70 groundwater or mixed, other places | Extra |
|---|---|---|---|---|
| **Borehole level and recent rain** | **29.5** | | **30.1** | |
| Borehole level alone | 36.2 | 2.6 to 11.6 | 38.5 | 4.8 to 12.2 |
| Nearest borehole alone | 37.9 | 3.0 to 12.4 | 37.6 | -0.8 to 15.2 |
| Rain alone, over up to 90 days | 40.0 | 5.1 to 16.0 | 39.2 | 3.0 to 15.5 |
| Recent rain alone | 41.1 | 3.6 to 18.4 | 40.1 | 2.4 to 17.8 |
| The same dates as last winter | 42.8 | 4.3 to 21.0 | 49.6 | 12.1 to 26.9 |
| Saying it never spills | 49.5 | 6.9 to 32.2 | 56.8 | 16.4 to 36.1 |

Our method caught 75% of the spilling days in the places kept out, and 68% of the days it called were spilling days.

By word, in the places kept out:

| Word before the winter | Overflows | Our method | Recent rain alone | Extra | Last winter's dates |
|---|---|---|---|---|---|
| groundwater | 41 | 29.8 | 44.4 | 3.8 to 22.7 | 44.6 |
| mixed | 18 | 28.7 | 33.5 | -1.7 to 11.7 | 38.7 |
| not clear | 33 | 27.9 | 27.4 | -9.0 to 7.3 | 38.1 |
| rain | 212 | 27.1 | 25.3 | -4.1 to 0.0 | 36.4 |
| all with a long spill | 304 | 27.7 | 28.6 | -1.9 to 3.4 | 37.8 |

So the borehole level helps where the record already looks like groundwater, and nowhere else. That is why the tool looks for a borehole at those overflows only. The mixed group is the weak part:
saying "it never spills" gets 30.8 days wrong there, nearly as good as the 28.7 of our method.
In the other places (27 overflows) recent rain alone did better for it, 29.0 days wrong against 35.6.

### Fairer rivals (added later)

A review asked for four more rivals. They were scored on the same overflows and days after the first scores were known. Nothing in the tested method was changed.

- **Average level and rain.** Each borehole within 20 km is put in its own usual spreads, from the days before the winter, and they are averaged. Then the same switch as the tool, with rain.
- **Nearest borehole and rain.** The same switch as the tool, with the nearest borehole only.
- **Logistic regression on rain.** Rain totals that fade over 2 to 180 days, and their square roots. No borehole.
- **The same dates in either earlier winter.** Spilling is called if it spilled on that date in any earlier year of the record.

| Rival | 59 groundwater or mixed, places kept out | Extra | 70 groundwater or mixed, other places | Extra |
|---|---|---|---|---|
| Average of all boreholes within 20 km, and recent rain | 31.2 | -1.3 to 4.6 | 31.0 | -3.3 to 5.2 |
| Nearest borehole, and recent rain | 32.2 | -0.1 to 5.8 | 29.9 | -6.7 to 5.7 |
| Logistic regression on rain | 36.4 | 2.1 to 11.9 | 32.6 | -2.1 to 7.2 |
| The same dates in either earlier winter | 66.3 | 30.3 to 43.2 | 75.7 | 39.8 to 51.7 |

So the gain comes from using the groundwater level together with rain. Choosing one borehole does not clearly beat the average of all of them, or the nearest one with rain: both ranges take in zero.

### Is a named borehole a better forecast? (added later)

We applied the three limits above to the record before the test winter only, so with two winters to leave out, and looked at the days wrong in the test winter.

| Before the winter | Overflows | Our method | Average level and rain | Recent rain alone | Never |
|---|---|---|---|---|---|
| pass, places kept out | 7 | 53.3 | 58.6 | 63.0 | 81.6 |
| do not pass, places kept out | 52 | 26.2 | 27.5 | 38.1 | 45.2 |
| **pass, all places** | 9 | 61.0 | 54.7 | 55.7 | 67.6 |
| **do not pass, all places** | 120 | 27.5 | 29.3 | 39.4 | 52.4 |

They do not. In all places together, our method did worse at the overflows that passed than at the others, and worse than recent rain alone. They spilled on more days, but that does not explain it: it did little
better than "never" there. Nine are too few to say more, and two of them (140 and 135 days wrong) make up half of it. But there is no sign that the limits pick levels that forecast better. They only keep us from naming a borehole that would change with one more winter.

### When long spills start and stop

Of the 59, 46 had a long spill in the test winter.

| Method | Saw it | Missed it | Called one that did not come | First start, middle error | Last stop, middle error |
|---|---|---|---|---|---|
| **Borehole level and recent rain** | **41** | 5 | 7 of 13 | **9 days** | **6 days** |
| Recent rain alone | 35 | 11 | 1 of 13 | 17 days | 13 days |
| The same dates as last winter | 25 | 21 | 1 of 13 | 28 days | 22 days |

The errors are for the long spills each method saw. Our method's start was within 7 days for 46% and within 14 days for 61%. Its stop was within 7 days for 51% and within 14 days for 76%.

### Looking ahead

The test above knows the level and the rain of the day itself. We also asked what today says about a later day.

| Days ahead | Same as today, days wrong | Borehole level, days wrong |
|---|---|---|
| 1 | 7.9 | 27.0 |
| 7 | 22.2 | 34.1 |
| 14 | 32.9 | 42.4 |
| 28 | 50.4 | 58.0 |

If you know whether the overflow is spilling now, that beats the level, even four weeks ahead. The level is for understanding a spill, and for judging how near a dry overflow is to a long one.
It is not a forecast.

## Does the word agree with the companies?

There is no perfect truth for "groundwater or rain". Water companies give a long-term reason for the spills of each overflow in their 2025 return. We compare for Southern, Thames and Wessex Water, which
use the groundwater reason ("GW inundation") often. "SW Infiltration" is left out, because the
Environment Agency's guide lets it mean groundwater or surface water.

| Our word | Company says groundwater | Company gives another reason |
|---|---|---|
| groundwater | 36 | 9 |
| mixed | 17 | 5 |
| not clear | 30 | 42 |
| rain | 320 | 1,218 |
| hardly spills | 1 | 783 |
| no working record | 0 | 12 |
| all | 404 | 2,069 |

| Rule | Called groundwater | Company agrees | Of the company's 404, found |
|---|---|---|---|
| **groundwater or mixed (this tool)** | 67 | **79%** | 13% |
| longest spill of 14 days or more | 513 | 58% | 74% |
| longest spill of 30 days or more | 285 | 65% | 46% |
| longest spill of 60 days or more | 68 | 76% | 13% |

Our word is right more often, but it is about as strict as asking for a spill of 60 days. What it adds over that rule is a test of whether the spills move with the groundwater level.

We also matched the published groundwater plans to overflows by name. Of 54 Thames Water systems, 11 are groundwater, 4 mixed, 8 not clear, 30 rain and 1 hardly spills. Of 6 Southern Water systems, 1 is
groundwater and 5 are rain. So many places with a known groundwater problem spill with the rain in our record. High groundwater takes up room in the pipe, and rain then makes it spill sooner. "Rain" must not be read as "no groundwater".

### Published levels

Southern Water's plan for the Pillhill parishes near Andover gives trigger levels at the Clanville Gate borehole: tankers used to start at 86 metres, and are expected at 88 since the sewers were sealed. No overflow
with a monitor there follows that borehole in our record, so we could not check our levels against it. It does show that mending the sewers moves the level.

## Faults in the data

- About 110 overflows moved more than 1 km between two returns. They are left out of the test.
- Wessex Water's times for 2025 and 2026 look like clock time and not Greenwich time. That is one hour, which does not matter for whole days.
- "Thames 2024" is an Excel workbook with the ending of a text file.
- A spill of many weeks can be a monitor that stuck. We do not take such spills out. The word asks that long spills follow a borehole, and the tool warns about any spill of more than a year.

## Added later

These came after the first scores were seen, on 23 December 2026. The tested method, the words groundwater, mixed, not clear and rain, and the first scores did not change.

After our own check of the results:

- A warning on a spill of more than a year. A second warning, on levels that did badly in the test winter, went again with the fitted levels (see below).
- The wording of the rain answer. It first said there was no sign of groundwater. The comparison with the companies showed that this was too strong.
- The table of rules based on the longest spill.
- `evaluate.py` was run a second time, because one label in its output was renamed, and a third time for the additions below. The first scores were the same to the last digit each time.

After a separate review, which found faults in what we said about single overflows:

- **The limits for naming a borehole.** All 115 overflows had a named borehole before, and now 15 do. The review showed that leaving out one winter changed the borehole at 46 to 49 of them. The limits were fixed before
  anyone had counted who passes, and were not changed afterwards.
- **The levels at which spills really began.** The tool used to say how far today's level is from "the level at which even heavy rain has started a long spill". That was false: 121 of 339
  long spills had begun below it, at 68 overflows. It is gone, and so are the sentences on whether a spill that is running would go on or stop.
- **No fitted start or stop level in any answer.** After the review they were first kept for the 15, beside the recorded levels. Then we dropped them, for two reasons. At 9 of the 14 with a recorded start the fitted start level lay outside the range
  in which long spills had really begun (at Great Badminton 113.4 m, against 105.8 to 111.8 m), in part because rain can start a spill below it. The fifteenth has no recorded start. And the overflows that pass the limits did worse in the test winter than the others. The score in the test winter for one overflow went with them, since it belonged to those levels.
- **Four fairer rivals.** The first list had no rival that used groundwater and rain together without choosing a borehole.
- **The score of the overflows that pass the limits**, to see whether a borehole that holds up also forecasts better.
- **What the rain answer says.** It said that the spills stop soon after the rain, also for 65 overflows with a spill of 60 days or more. Now it gives what was measured. From 30 days on it adds that groundwater may be part of the
  spill, and gives the company's reason if that is groundwater.
- **"No working record".** 62 overflows with a monitor that hardly worked were shown as overflows that hardly spill. The warning below 80% is new too.
- **The number and length of long spills** at 25 overflows. They were counted on unrounded hours, and the list of spills on hours to a tenth, so the two could differ by a few days. Both now use the hours to a tenth, as the test
  always did. No word and no score changed. We found this one ourselves.
- **On the page:** the 7 of 13 false long spills, the weak mixed group, and the two extra scores.
- **After the second round of the review:** that a long spill can have breaks of up to 3 days is now said in the README, on the page and in each answer, and not only here. The 19 overflows with a loose link say so, and so do those whose monitoring
  is not on record for a year.
