"""Does the mood trend match what people write in their own diary? (Phase 22: "10 testers use it for a week; mood trend
matches their own diary".)

Until real testers have done it, this simulates them. Each simulated person has an underlying mood for each day that
improves, falls or stays level over the week, with ordinary day-to-day ups and downs. Two records are made from it:
  - the diary: each evening they rate the day 1 to 5, and at the end of the week say whether it got better, worse or
    stayed the same (better or worse when the last 3 days average half a point or more away from the first 3);
  - the app: a check-in at another time of day (so it differs from the diary by a little: about half a point), missed on
    15% of days (25% at weekends), worked out with the same code the app uses (services/mind.trend).
Then it compares: the app's direction against the diary's verdict (and how often they are opposite: better against worse),
the last 7 days' average against the diary's, and each day's check-in against that day's diary entry.

  python scripts/mind_bench.py              10 testers for a week (seed 22), then 1,000 for steady figures
  python scripts/mind_bench.py 1000 7       people, seed
"""
from __future__ import annotations

import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.mind import direction, trend  # noqa: E402

START = date(2026, 11, 30)   # a Monday


def clip(x: float) -> int:
    return max(1, min(5, round(x)))


def person(rng: random.Random, days: int = 7):
    kind = rng.choices(['better', 'worse', 'level'], [0.3, 0.25, 0.45])[0]
    base = rng.uniform(2.3, 3.8) if kind != 'level' else rng.uniform(1.8, 4.3)
    change = rng.uniform(0.8, 2.0) * (1 if kind == 'better' else -1 if kind == 'worse' else 0)
    if kind == 'worse': base = rng.uniform(3.0, 4.3)
    if kind == 'better': base = rng.uniform(1.7, 3.0)
    under = [base + change * i / (days - 1) + rng.gauss(0, 0.55) for i in range(days)]
    diary = [clip(u) for u in under]
    first, last = sum(diary[:3]) / 3, sum(diary[-3:]) / 3
    verdict = 'up' if last - first >= 0.5 else 'down' if last - first <= -0.5 else 'steady'
    app = {}
    for i, u in enumerate(under):
        day = START + timedelta(days=i)
        if rng.random() < (0.25 if day.weekday() >= 5 else 0.15): continue
        app[day] = {'mood': clip(u + rng.gauss(0, 0.5))}
    return diary, verdict, app


def pearson(xs, ys):
    n = len(xs)
    if n < 3: return None
    mx, my = sum(xs) / n, sum(ys) / n
    sx = sum((x - mx) ** 2 for x in xs) ** .5; sy = sum((y - my) ** 2 for y in ys) ** .5
    return None if not sx or not sy else sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)


def run(people: int = 1000, seed: int = 22, days: int = 7) -> dict:
    rng = random.Random(seed)
    match = opposite = too_few = avg_close = within1 = total_days = ceiling = 0
    rs, rows = [], []
    for _ in range(people):
        diary, verdict, app = person(rng, days)
        t = trend(app, START + timedelta(days=days - 1))
        got = t['direction']
        if got is None: too_few += 1
        elif got == verdict: match += 1
        elif {got, verdict} == {'up', 'down'}: opposite += 1
        ceiling += direction([(i, v) for i, v in enumerate(diary)]) == verdict      # the app's rule on a perfect copy of the diary
        week = diary[-7:]
        if t['average_7'] is not None and abs(t['average_7'] - sum(week) / len(week)) <= 0.5: avg_close += 1
        pairs = [(v['mood'], diary[(d - START).days]) for d, v in app.items()]
        within1 += sum(abs(a - b) <= 1 for a, b in pairs); total_days += len(pairs)
        r = pearson([a for a, _ in pairs], [b for _, b in pairs])
        if r is not None: rs.append(r)
        rows.append({'diary': diary, 'diary_says': verdict, 'app_says': got, 'checkins': len(app), 'app_average': t['average_7'],
                     'diary_average': round(sum(diary) / days, 2)})
    return {'people': people, 'seed': seed, 'days': days,
            'direction_matches': round(match / people, 3), 'direction_opposite': round(opposite / people, 3),
            'same_rule_on_the_diary_itself': round(ceiling / people, 3),
            'too_few_checkins': round(too_few / people, 3), 'week_average_within_half_point': round(avg_close / people, 3),
            'days_within_one_point': round(within1 / max(total_days, 1), 3),
            'daily_correlation_median': round(sorted(rs)[len(rs) // 2], 2) if rs else None,
            'testers': rows if people <= 20 else None}


if __name__ == '__main__':
    if len(sys.argv) > 1:
        print(json.dumps(run(int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 22), indent=1))
    else:
        print(json.dumps({'10_testers_one_week': run(10, 22), '1000_people_one_week': run(1000, 22),
                          '1000_people_two_weeks': run(1000, 22, 14)}, indent=1))
