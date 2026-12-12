"""Three daily rings (Eat, Move, Mind), the ring streak with earned freezes and rest days, the weekly club league and the
monthly and yearly recap (Phase 23). Every ring is worked out from what the person already logs; nothing here is typed in.

  Eat   meals logged. Breakfast, lunch and dinner count once each; a snack counts when it is an hour or more after the last
        thing logged, so logging dal and rice one at a time is still one meal. A drink counts as a snack only from 100 kcal
        (a shake, not a glass of water or black tea).
  Move  active minutes: the larger of the phone's active minutes and the workouts plus GPS activities logged that day, so the
        same walk is never counted twice (the rule Today and Progress use).
  Mind  mindful minutes: courses, breathing and sleep stories in full, sleep sounds and focus up to 10 minutes each a day, and
        1 minute for the mood check-in. Only the fact of a check-in is read; it is never unsealed here.

A day counts for the streak when 2 of the 3 rings close. Every 7 counted days in a row earn a freeze (2 held at most), and a
freeze covers a missed day on its own. Planned rest days (the weekdays chosen in the plan, or "rest today", 2 a week) keep the
streak without adding to it. Today never breaks the streak: it is still going.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import models

RINGS = ('eat', 'move', 'mind')
DEFAULT_GOALS = {'eat': 3, 'move': 30, 'mind': 5}
LIMITS = {'eat': (1, 6), 'move': (10, 180), 'mind': (1, 60)}
COUNT_RINGS = 2            # rings closed for a day to count
FREEZE_EVERY = 7           # counted days in a row that earn a freeze
FREEZE_MAX = 2
REST_PER_WEEK = 2          # "rest today" days a week, on top of the planned rest weekdays
MAIN_MEALS = ('breakfast', 'lunch', 'dinner')
SNACK_GAP = timedelta(minutes=60)
MIND_CAPPED = {'sleep': 10, 'focus': 10}
CHECKIN_MINUTES = 1
LOOKBACK = 400             # days of history read for the streak
POINT_CAP = 100            # league points per ring a day: closing it is the most it can give, so overdoing it never wins


def goals_for(row) -> dict:
    if not row: return dict(DEFAULT_GOALS)
    return {'eat': row.eat_goal, 'move': row.move_goal, 'mind': row.mind_goal}


DRINK_KCAL = 100


def count_meals(logs: list[tuple]) -> int:
    """logs: (local time, meal type[, kcal]). See the module notes for the rule."""
    seen, count, last = set(), 0, None
    for at, kind, *rest in sorted(logs, key=lambda x: x[0]):
        if kind == 'drink' and (rest[0] if rest else 0) < DRINK_KCAL: continue
        if kind in MAIN_MEALS:
            if kind not in seen: seen.add(kind); count += 1
        elif last is None or at - last >= SNACK_GAP:
            count += 1
        last = at
    return count


def mind_minutes(sessions: list[tuple[str, int]], checkin: bool) -> int:
    capped = defaultdict(int); total = 0
    for kind, minutes in sessions:
        minutes = max(0, int(minutes or 0))
        if kind in MIND_CAPPED:
            room = MIND_CAPPED[kind] - capped[kind]; take = max(0, min(room, minutes)); capped[kind] += take; total += take
        else: total += minutes
    return total + (CHECKIN_MINUTES if checkin else 0)


def ring(value: float, goal: int) -> dict:
    pct = round(100 * value / goal) if goal else 0
    return {'value': round(value), 'goal': goal, 'pct': pct, 'closed': value >= goal}


def day_rings(raw: dict, goals: dict) -> dict:
    out = {'eat': ring(raw.get('meals', 0), goals['eat']), 'move': ring(raw.get('move', 0), goals['move']), 'mind': ring(raw.get('mind', 0), goals['mind'])}
    out['closed'] = sum(out[r]['closed'] for r in RINGS)
    return out


def points(rings: dict) -> int:
    return sum(min(POINT_CAP, rings[r]['pct']) for r in RINGS)


def _local(at: datetime, tz: ZoneInfo) -> datetime:
    return at.replace(tzinfo=timezone.utc).astimezone(tz).replace(tzinfo=None)


def collect(db, tzs: dict[str, str], start: date, end: date) -> dict[str, dict[date, dict]]:
    """Raw daily numbers for several people at once, a handful of queries in all: {user id: {day: {meals, move, mind, ...}}}."""
    ids = list(tzs)
    out: dict[str, dict[date, dict]] = {u: {} for u in ids}
    if not ids: return out
    zones = {u: ZoneInfo(tzs[u]) for u in ids}
    s, e = start.isoformat(), end.isoformat()
    since, until = datetime.combine(start - timedelta(days=1), datetime.min.time()), datetime.combine(end + timedelta(days=2), datetime.min.time())

    def slot(uid, day):
        return out[uid].setdefault(day, {'meal_logs': [], 'kcal': 0.0, 'wellness': 0, 'logged': 0, 'sessions': [], 'checkin': False, 'workouts': 0, 'km': 0.0})

    for uid, at, kind, kcal in db.query(models.MealLog.user_id, models.MealLog.logged_at, models.MealLog.meal_type, models.MealLog.total_calories).filter(
            models.MealLog.user_id.in_(ids), models.MealLog.is_deleted.is_(False), models.MealLog.logged_at >= since, models.MealLog.logged_at < until):
        local = _local(at, zones[uid]); day = local.date()
        if start <= day <= end:
            d = slot(uid, day); d['meal_logs'].append((local, getattr(kind, 'value', kind) or 'other', kcal or 0)); d['kcal'] += kcal or 0
    for uid, day, minutes in db.query(models.DailyWellness.user_id, models.DailyWellness.day, models.DailyWellness.active_minutes).filter(
            models.DailyWellness.user_id.in_(ids), models.DailyWellness.day >= s, models.DailyWellness.day <= e):
        slot(uid, date.fromisoformat(day))['wellness'] = minutes or 0
    for uid, day, minutes in db.query(models.WorkoutEntry.user_id, models.WorkoutEntry.day, models.WorkoutEntry.minutes).filter(
            models.WorkoutEntry.user_id.in_(ids), models.WorkoutEntry.is_deleted.is_(False), models.WorkoutEntry.day >= s, models.WorkoutEntry.day <= e):
        d = slot(uid, date.fromisoformat(day)); d['logged'] += minutes or 0; d['workouts'] += 1
    for uid, at, moving, metres in db.query(models.Activity.user_id, models.Activity.started_at, models.Activity.moving_s, models.Activity.distance_m).filter(
            models.Activity.user_id.in_(ids), models.Activity.is_deleted.is_(False), models.Activity.started_at >= since, models.Activity.started_at < until):
        day = _local(at, zones[uid]).date()
        if start <= day <= end:
            d = slot(uid, day); d['logged'] += round((moving or 0) / 60); d['workouts'] += 1; d['km'] += (metres or 0) / 1000
    for uid, day, kind, minutes in db.query(models.MindSession.user_id, models.MindSession.day, models.MindSession.kind, models.MindSession.minutes).filter(
            models.MindSession.user_id.in_(ids), models.MindSession.day >= start, models.MindSession.day <= end):
        slot(uid, day)['sessions'].append((kind, minutes))
    for uid, day in db.query(models.MoodCheckin.user_id, models.MoodCheckin.day).filter(
            models.MoodCheckin.user_id.in_(ids), models.MoodCheckin.day >= start, models.MoodCheckin.day <= end):
        slot(uid, day)['checkin'] = True
    for days in out.values():
        for d in days.values():
            d['meals'] = count_meals(d['meal_logs']); d['move'] = max(d['wellness'], d['logged']); d['mind'] = mind_minutes(d['sessions'], d['checkin'])
    return out


def streak(days: dict[date, dict], today: date, rest: set[date], rest_weekdays: set[int]) -> dict:
    """days: {day: day_rings(...)} for the history read. Walks from the first day with anything logged up to today."""
    active = [d for d, r in days.items() if any(r[k]['value'] for k in RINGS) and d <= today]
    if not active: return {'current': 0, 'best': 0, 'freezes': 0, 'next_freeze_in': FREEZE_EVERY, 'history': [], 'today_counts': False}
    cursor, chain, best, freezes, history = min(active), 0, 0, 0, []
    while cursor <= today:
        r = days.get(cursor); counted = bool(r and r['closed'] >= COUNT_RINGS)
        if counted:
            chain += 1; status = 'counted'
            if chain % FREEZE_EVERY == 0 and freezes < FREEZE_MAX: freezes += 1; status = 'earned'
        elif cursor in rest or cursor.weekday() in rest_weekdays: status = 'rest'
        elif cursor == today: status = 'today'
        elif chain and freezes: freezes -= 1; status = 'frozen'
        else: status = 'missed' if chain else 'none'; chain = 0
        best = max(best, chain); history.append({'day': cursor.isoformat(), 'status': status, 'closed': r['closed'] if r else 0})
        cursor += timedelta(days=1)
    return {'current': chain, 'best': best, 'freezes': freezes, 'next_freeze_in': FREEZE_EVERY - chain % FREEZE_EVERY if freezes < FREEZE_MAX else None,
            'history': history[-35:], 'today_counts': bool(days.get(today) and days[today]['closed'] >= COUNT_RINGS)}


def longest_run(days: dict[date, dict], start: date, end: date) -> int:
    run = best = 0; cursor = start
    while cursor <= end:
        r = days.get(cursor); run = run + 1 if r and r['closed'] >= COUNT_RINGS else 0; best = max(best, run); cursor += timedelta(days=1)
    return best


# ── The recap ───────────────────────────────────────────────────────────────────────────────────────────────────────

def recap(raw: dict[date, dict], rings: dict[date, dict], start: date, end: date, period: str, foods: list[str], moods: list[int], sports: dict[str, float]) -> dict:
    inside = {d: r for d, r in rings.items() if start <= d <= end}
    logged = [d for d, r in inside.items() if any(r[k]['value'] for k in RINGS)]
    closed = {k: sum(r[k]['closed'] for r in inside.values()) for k in RINGS}
    weekday_move = defaultdict(list)
    for d in logged: weekday_move[d.weekday()].append(raw[d]['move'])
    best_weekday = max(weekday_move, key=lambda w: (sum(weekday_move[w]) / len(weekday_move[w]), -w)) if len(weekday_move) >= 3 else None
    series = []
    if period == 'year':
        for month in range(1, 13):
            ds = [r for d, r in inside.items() if d.month == month]
            series.append({'label': f'{start.year}-{month:02d}', 'closed': sum(r['closed'] for r in ds), 'perfect': sum(r['closed'] == 3 for r in ds),
                           'move': sum(raw[d]['move'] for d in raw if start <= d <= end and d.month == month)})
        best_month = max(series, key=lambda m: (m['closed'], m['move'])) if any(m['closed'] for m in series) else None
    else:
        cursor = start
        while cursor <= end:
            r = inside.get(cursor); series.append({'label': cursor.isoformat(), 'closed': r['closed'] if r else 0, 'rings': {k: bool(r and r[k]['closed']) for k in RINGS}})
            cursor += timedelta(days=1)
        best_month = None
    top = Counter(f.strip().lower() for f in foods if f and f.strip()).most_common(5)
    in_range = [d for d in raw if start <= d <= end]
    return {
        'period': period, 'start': start.isoformat(), 'end': end.isoformat(),
        'days_logged': len(logged), 'days_in_period': (end - start).days + 1,
        'closed': closed, 'perfect_days': sum(r['closed'] == 3 for r in inside.values()), 'counted_days': sum(r['closed'] >= COUNT_RINGS for r in inside.values()),
        'longest_streak': longest_run(rings, start, end),
        'meals': sum(len(raw[d]['meal_logs']) for d in in_range), 'kcal': round(sum(raw[d]['kcal'] for d in in_range)),
        'workouts': sum(raw[d]['workouts'] for d in in_range), 'move_minutes': sum(raw[d]['move'] for d in in_range),
        'km': round(sum(sports.values()), 1), 'sports': {k: round(v, 1) for k, v in sorted(sports.items(), key=lambda kv: -kv[1]) if v >= 0.05},
        'mind_minutes': sum(raw[d]['mind'] for d in in_range), 'checkins': sum(raw[d]['checkin'] for d in in_range),
        'mood_average': round(sum(moods) / len(moods), 1) if moods else None,
        'top_foods': [{'name': n, 'times': c} for n, c in top],
        'best_weekday': best_weekday, 'best_month': best_month['label'] if best_month else None,
        'series': series,
    }
