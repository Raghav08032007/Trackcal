# Rings accuracy (Phase 23)

12 December 2026. Phase 23's test: **"Rings agree with the diary and training on 30 sample days."**

**Target, set before building:** each ring is closed on the same days as the person's own diary and training log says the goal was met, on at least 95% of ring-days (30 days × 3 rings = 90). The number itself agrees on at least 95% of ring-days: meals exactly, minutes within 2. The streak, the best streak and the freezes match a count done by hand.

## How it was tested

`backend/scripts/rings_bench.py` holds one sample person's 30 days, from 10 November to 9 December 2026. The person is in India (UTC+5:30), with Sunday as their planned rest day and the default goals (3 meals, 30 active minutes, 5 calm minutes).

Each day has two records:

- **The diary.** This is what the person wrote down: meals eaten, minutes of activity and calm minutes, counted the way a person counts them. "Dal and rice is one lunch." "The run counts once, even though the phone saw it too."
- **The app's logs.** The same day, recorded the way the app records it:
  - meals as separate logs, stored in UTC;
  - workouts logged by hand;
  - runs, rides and walks recorded by GPS;
  - the phone's active minutes;
  - mind sessions and mood check-ins;
  - one snack logged by mistake and deleted;
  - one "rest today".

The script loads the logs into the test database and works the rings out with the code the app uses (`services/rings.py`). It then compares every ring on every day with the diary. A test (`tests/test_rings.py`) runs it on every build.

Days chosen because they are easy to get wrong:

| Day | What it tests |
|---|---|
| 10 Nov | Dal and rice logged 2 minutes apart: one lunch. A GPS run that the phone also counted: counted once. |
| 12 Nov | A lassi 40 minutes after lunch is part of lunch. Yoga logged by hand on a day the phone counted a separate walk. |
| 13 Nov | Dinner at 23:50 is still that day. |
| 14 Nov | A snack at 00:20 local time belongs to Saturday, though in UTC it is Friday. |
| 15 Nov | 45 minutes of rain sounds count as 10 calm minutes. Sunday is a planned rest day. |
| 16 Nov | A snack logged by mistake and deleted does not count. |
| 18 Nov | A missed day, covered by the freeze earned the day before. |
| 19 Nov | A walk home that was neither logged nor seen by the phone. A 25-minute focus timer counts as 10. |
| 21 Nov | "Rest today" on a Saturday. |
| 28 Nov – 30 Nov | Nothing logged for three days. A freeze covers the first, Sunday rest the second, and the third ends the streak. |
| 2 Dec | Lunch logged as two "other" items 20 minutes apart: one meal. |
| 4 Dec | Two snack logs 45 minutes apart: one snack. |
| 5 Dec | A run at 05:00 local time is the day before in UTC. The phone saw only part of it, so the GPS minutes are used. |
| 6 Dec | Closing rings on a rest day still counts. |
| 8 Dec | No ring closed: the freeze earned the day before covers it. |
| 9 Dec | Today, with one meal so far: the streak is still going. |

## Results

| Measure | Result | Target |
|---|---|---|
| Ring closed on the same days as the diary | **89 of 90 (98.9%)** | 95%: met |
| Same number (meals exactly, minutes within 2) | **88 of 90 (97.8%)** | 95%: met |
| Streak, best streak and freezes | **7, 14, 0, as counted by hand** | match: met |

The two days that differ, both on the Move ring:

- **12 November.** The person did 15 minutes of yoga, logged by hand, and a 22-minute walk that only the phone counted. The diary says 37 minutes. The app takes the larger of the phone's count and the logged workouts (22), not their sum. This rule is there so that a run seen by both the phone and GPS is not counted twice. Here it leaves the ring open when the diary says it closed.
- **19 November.** A walk home that nothing recorded: the app has 30 minutes, the diary 50. The ring is closed either way.

## Weak spots

- **Two separate activities on one day.** One logged by hand and one seen only by the phone: the app keeps the larger, not both. Adding them would count most GPS runs twice.
- **The test uses sample data.** The 30 days were written to cover the hard cases. They were not kept by a real tester. The real test is a tester keeping a paper diary for a month alongside the app.
- **Meals.** A meal is breakfast, lunch or dinner (each once a day), or a snack an hour or more after the last thing logged. Someone who logs a whole day's food at night as "other" gets 1 meal. Logging with a meal type fixes it.
- **Mind.** Only the fact of a mood check-in is read (1 minute); the check-in itself stays sealed.

## The league

Each ring gives up to 100 points a day. Closing a ring is the most it can earn, so two hours of running scores the same as a 30-minute walk for someone whose goal is 30 minutes. Points are summed Monday to Sunday. Joining is optional. Other members see only a person's name, points and rings closed.
