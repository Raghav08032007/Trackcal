# Does the mood trend match people's own diaries?

Measured 12 December 2026 (Phase 22). Re-run any time:

```
cd backend
python scripts/mind_bench.py            # 10 testers for a week (seed 22), then 1,000 people for steadier figures
```

`tests/test_mind.py` runs a smaller version (300 people) on every test run. It fails if the trend is the opposite of the diary (rising against worse, or the other way round) for 5% of people or more, if the direction matches for half the people or fewer, or if fewer than 95% of days are within one point.

## What was tested

The phase plan's test is: *10 testers use it for a week; the mood trend matches their own diary.* Until real testers have done that, the benchmark simulates them:

- **The diary.** Each simulated person has an underlying mood for each day. Over the week it improves (30% of people), falls (25%) or stays level (45%), with ordinary day-to-day ups and downs. Each evening they rate the day from 1 to 5. At the end of the week they say whether it got better, worse or stayed the same: better or worse when the last 3 days average half a point or more away from the first 3.
- **The app.** A check-in at another time of day, so it differs from the diary by about half a point. It is missed on 15% of days (25% at weekends). The trend is worked out with the same code the app uses (`services/mind.trend`): a straight line through the last 14 days, needing at least 4 check-ins over at least 4 days. A change of half a point or more over the period counts as rising or dipping.

**Target, set before the run:** the trend's direction matches the diary for at least 80% of people, and is never the opposite.

## The result

| Group | Direction matches the diary | Opposite (rising against worse) | Too few check-ins to say | Week's average within ½ point of the diary | Days within 1 point | Daily correlation (median) |
|---|---|---|---|---|---|---|
| 10 testers, 1 week | **80%** (8 of 10) | 0% | 10% | 70% | 100% | 0.70 |
| 1,000 people, 1 week | **62.5%** | 1.4% | 3.3% | 92.3% | 99.4% | 0.75 |
| 1,000 people, 2 weeks | **70.6%** | 1.3% | 0% | 92.9% | 99.3% | 0.70 |

**The 10-tester week meets the target. The steadier 1,000-person figure (62.5% after one week, 70.6% after two) does not.** The 10-person result is luck as much as accuracy: with 10 people, one more match or miss moves it by 10 points.

What holds up well:
- **The week's average and the daily bars match the diary.** 92% of weekly averages are within half a point, and 99% of days are within one point. The chart itself shows people what their diary shows.
- **The trend almost never points the wrong way.** It is the opposite of the diary for about 1 person in 70, and in those cases the change is small.

## Why the direction is harder

- **Even the diary itself doesn't agree with the diary.** The app's rule, run on a perfect copy of the diary, matches the diary's own verdict for only 88.5–90% of people. The two rules ask slightly different questions: a straight line through every day, against the first 3 days compared with the last 3. A week with a bad Wednesday can look level to one rule and "worse" to the other.
- **A check-in isn't the diary.** It is taken at another time of day and some days are missed. That costs most of the remaining gap. After one week many people have only 5 or 6 check-ins, so one unusual day moves the line.
- **Tuning doesn't fix it.** Other thresholds, tried on a different seed (5) so as not to tune on the reported one, gave 59–64% after one week. 0.5 was kept because lower values call more level weeks "rising" or "dipping", which is the more harmful mistake for a mood app.

## What the app does about it

- The trend waits for 4 check-ins on 4 different days, and says so ("Check in on 4 different days to see your trend").
- The words are soft ("Your mood is rising over the last two weeks"), and the chart and table are always shown, so people can judge for themselves.
- The low-mood notice uses the average, not the direction: a 7-day average of 2 or less from at least 4 check-ins. It suggests talking to someone and never diagnoses.

## Weak spots

- Everything here is simulated. The real test is 10 people keeping a paper diary for a week alongside the app.
- Mood is not a number. People use the five faces differently, and the simulation assumes they use them the same way every day.
- One week is short. The direction is more reliable after two weeks (70.6%), and the app's text speaks of "the last two weeks" for that reason.
