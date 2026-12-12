"""Do the rings agree with the diary and training log? (Phase 23: "Rings agree with the diary and training on 30 sample days".)

A sample person in India (UTC+5:30, Sunday as the planned rest day) keeps a paper diary for 30 days: what they ate, the
training they did and their mindful minutes, written the way a person counts them ("dal and rice is one lunch", "the run
counts once even though the phone saw it too"). The same 30 days are logged in the app the way the app records them:
meals as separate logs in UTC (some just after midnight), workouts by hand, runs and rides by GPS, the phone's active minutes,
mind sessions and mood check-ins, one meal logged by mistake and deleted, and one "rest today".

Then each ring of each day is compared with the diary: is the ring closed when the diary says the goal was met, and is
the number the same (meals exactly, minutes within 2). The streak, best streak and freezes are compared with a count
done by hand from the diary. Some days are there on purpose because the app's rule and a person may disagree (a yoga
session logged by hand on a day the phone also counted a separate walk: the app takes the larger, not the sum).

  python scripts/rings_bench.py            runs against the test database (DB_NAME) and prints the table
"""
from __future__ import annotations

import sys
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

TZ = 'Asia/Kolkata'
OFFSET = timedelta(hours=5, minutes=30)
START = date(2026, 11, 10)            # a Tuesday
TODAY = START + timedelta(days=29)    # 9 December 2026, a Wednesday
GOALS = {'eat': 3, 'move': 30, 'mind': 5}
REST_WEEKDAYS = [6]

B, L, D, S, O = 'breakfast', 'lunch', 'dinner', 'snack', 'other'
STD = [('08:00', B), ('13:00', L), ('20:00', D)]

# One entry a day. m: meals (local time, type[, deleted]); w: workouts by hand (name, minutes); g: GPS (local time, sport,
# moving minutes, km); a: the phone's active minutes; s: mind sessions (kind, minutes); c: mood check-in; rest: "rest today".
# diary: what the person wrote: (meals eaten, active minutes, mindful minutes). Mindful minutes follow the app's published
# rule for what counts (a check-in is 1 minute, sleep sounds and focus up to 10).
DAYS = [
    dict(m=[('08:00', B), ('13:10', L), ('13:12', L), ('20:30', D)], g=[('07:00', 'run', 32, 5.1)], a=35, s=[('breathe', 5)], c=True, diary=(3, 35, 6), why='dal and rice logged one at a time: one lunch; the phone saw the run too'),
    dict(m=[('08:15', B), ('13:30', L), ('16:30', S), ('21:00', D)], w=[('Gym', 45)], a=50, c=True, diary=(4, 50, 1)),
    dict(m=[('09:00', B), ('14:00', L), ('14:40', S), ('21:30', D)], w=[('Yoga', 15)], a=22, s=[('course', 5)], c=True, diary=(3, 37, 6), why='lassi 40 minutes after lunch is part of lunch; yoga by hand and a walk the phone counted are separate'),
    dict(m=[('08:00', B), ('13:00', L), ('23:50', D)], a=40, diary=(3, 40, 0), why='a late dinner, still Friday'),
    dict(m=[('00:20', S), ('10:00', B), ('14:00', L), ('20:00', D)], g=[('08:00', 'ride', 60, 20.0)], a=62, s=[('story', 8)], c=True, diary=(4, 62, 9), why='a snack at 00:20 belongs to Saturday (Friday in UTC)'),
    dict(m=[('10:00', B), ('15:00', L)], a=12, s=[('sleep', 45)], c=True, diary=(2, 12, 11), why='Sunday rest; 45 minutes of rain sounds count as 10'),
    dict(m=STD + [('17:00', S, True)], w=[('Yoga', 30)], a=18, s=[('breathe', 3)], c=True, diary=(3, 30, 4), why='a snack logged by mistake and deleted'),
    dict(m=STD, a=45, diary=(3, 45, 0)),
    dict(m=[('08:30', B)], a=10, diary=(1, 10, 0), why='a missed day: the freeze earned yesterday covers it'),
    dict(m=STD, w=[('Gym', 30)], a=25, s=[('focus', 25)], c=True, diary=(3, 50, 11), why='the walk home was not logged and the phone missed it; focus counts 10'),
    dict(m=STD, a=33, s=[('course', 4)], c=True, diary=(3, 33, 5)),
    dict(m=[('08:00', B), ('13:00', L)], g=[('07:30', 'walk', 40, 3.5)], a=41, c=True, rest=True, diary=(2, 41, 1), why='"rest today" on a Saturday'),
    dict(m=STD, a=20, diary=(3, 20, 0)),
    dict(m=STD, a=30, c=True, diary=(3, 30, 1)),
    dict(m=STD + [('22:45', S)], a=28, s=[('breathe', 5)], diary=(4, 28, 5)),
    dict(m=STD, a=35, c=True, diary=(3, 35, 1)),
    dict(m=STD, a=31, c=True, diary=(3, 31, 1)),
    dict(m=STD, w=[('Gym', 40)], a=38, s=[('breathe', 4)], c=True, diary=(3, 40, 5)),
    dict(diary=(0, 0, 0), why='travelling, nothing logged: a freeze'),
    dict(diary=(0, 0, 0), why='Sunday rest'),
    dict(diary=(0, 0, 0), why='no freeze left: the streak ends'),
    dict(m=STD, a=30, c=True, diary=(3, 30, 1)),
    dict(m=[('08:00', B), ('13:00', O), ('13:20', O), ('20:00', D)], a=15, s=[('story', 10)], c=True, diary=(3, 15, 11), why='lunch logged as two "other" items 20 minutes apart'),
    dict(m=[('07:30', B), ('11:00', O), ('13:30', L)], a=45, diary=(3, 45, 0), why='a mid-morning fruit counts; no dinner'),
    dict(m=STD + [('17:00', S), ('17:45', S)], a=32, c=True, diary=(4, 32, 1), why='two snack logs 45 minutes apart are one snack'),
    dict(m=STD, g=[('05:00', 'run', 50, 8.0)], a=30, c=True, diary=(3, 50, 1), why='a 05:00 run is the day before in UTC; the phone saw only part of it'),
    dict(m=STD, a=35, s=[('breathe', 5)], c=True, diary=(3, 35, 6), why='Sunday: closing rings on a rest day still counts'),
    dict(m=STD, a=30, c=True, diary=(3, 30, 1)),
    dict(m=[('08:00', B), ('13:00', L)], a=28, s=[('course', 3)], c=True, diary=(2, 28, 4), why='no ring closed: the freeze earned yesterday covers it'),
    dict(m=[('08:00', B)], a=5, diary=(1, 5, 0), why='today, still going'),
]
assert len(DAYS) == 30

# Counted by hand from the diary (see the notes on each day): 5 counted, Sunday rest, 2 more (7: a freeze), a freeze used,
# 2 more, "rest today", Sunday, 5 more (14: a freeze), a freeze used, Sunday, a break; then 7 (a freeze), a freeze used, today.
EXPECTED_STREAK = {'current': 7, 'best': 14, 'freezes': 0}


def utc(day: date, hhmm: str) -> datetime:
    h, m = map(int, hhmm.split(':'))
    return datetime.combine(day, datetime.min.time()) + timedelta(hours=h, minutes=m) - OFFSET


def seed(db, user_id: str) -> None:
    import models
    db.merge(models.PersonalizationProfile(user_id=user_id, preferences={'timezone': TZ, 'rest_days': REST_WEEKDAYS}, step=1, revision=1))
    db.merge(models.RingSettings(user_id=user_id, eat_goal=GOALS['eat'], move_goal=GOALS['move'], mind_goal=GOALS['mind']))
    for i, d in enumerate(DAYS):
        day = START + timedelta(days=i)
        for meal in d.get('m', []):
            db.add(models.MealLog(user_id=user_id, logged_at=utc(day, meal[0]), meal_type=models.MealType(meal[1]), total_calories=400, is_deleted=len(meal) > 2 and meal[2]))
        for name, minutes in d.get('w', []):
            db.add(models.WorkoutEntry(id=str(uuid.uuid4()), user_id=user_id, day=day.isoformat(), name=name, minutes=minutes))
        for hhmm, sport, minutes, km in d.get('g', []):
            db.add(models.Activity(user_id=user_id, sport=sport, name=sport.title(), started_at=utc(day, hhmm), distance_m=km * 1000, moving_s=minutes * 60,
                                   elapsed_s=minutes * 60, stats={}, route=[]))
        if d.get('a') is not None:
            db.add(models.DailyWellness(user_id=user_id, day=day.isoformat(), active_minutes=d['a']))
        for kind, minutes in d.get('s', []):
            db.add(models.MindSession(user_id=user_id, kind=kind, item=f'{kind}:bench', minutes=minutes, day=day))
        if d.get('c'):
            db.add(models.MoodCheckin(user_id=user_id, day=day, sealed='v1.bench'))   # only the fact of a check-in is read
        if d.get('rest'):
            db.add(models.StreakRecord(user_id=user_id, local_day=day.isoformat(), kind='rest'))
    db.commit()


def compare(by_day: dict, streak: dict) -> dict:
    """by_day: {date: day_rings}. Returns the agreement figures and the days that differ."""
    rows, closed_ok, value_ok, total = [], 0, 0, 0
    for i, d in enumerate(DAYS):
        day = START + timedelta(days=i)
        got = by_day.get(day)
        for ring, want, tolerance in zip(('eat', 'move', 'mind'), d['diary'], (0, 2, 0)):
            value = got[ring]['value'] if got else 0
            closed, want_closed = bool(got and got[ring]['closed']), want >= GOALS[ring]
            total += 1; closed_ok += closed == want_closed; value_ok += abs(value - want) <= tolerance
            if closed != want_closed or abs(value - want) > tolerance:
                rows.append({'day': day.isoformat(), 'ring': ring, 'diary': want, 'app': value, 'closed_agrees': closed == want_closed, 'why': d.get('why', '')})
    got_streak = {k: streak[k] for k in EXPECTED_STREAK}
    return {'ring_days': total, 'closed_agree': closed_ok, 'value_agree': value_ok, 'closed_pct': round(100 * closed_ok / total, 1),
            'value_pct': round(100 * value_ok / total, 1), 'differences': rows, 'streak': got_streak, 'streak_expected': EXPECTED_STREAK,
            'streak_agrees': got_streak == EXPECTED_STREAK}


def run(db, user_id: str) -> dict:
    from routers import rings as router
    from services import rings
    raw = rings.collect(db, {user_id: TZ}, START, TODAY)[user_id]
    by_day = {d: rings.day_rings(v, GOALS) for d, v in raw.items()}
    rest = router._rest_days(db, user_id)
    return compare(by_day, rings.streak(by_day, TODAY, rest, set(REST_WEEKDAYS)))


if __name__ == '__main__':
    import json
    import database
    import models
    db = database.SessionLocal()
    try:
        uid = str(uuid.uuid4())
        db.add(models.User(id=uid, email=f'rings-bench-{uid[:8]}@tests.example.com', hashed_password='x')); db.commit()
        seed(db, uid)
        print(json.dumps(run(db, uid), indent=2, ensure_ascii=False))
        db.query(models.User).filter_by(id=uid).delete(); db.commit()
    finally:
        db.close()
