"""Partners and work (Phase 24): the rules for points, and for what a company may see.

Verified movement only. Points and team challenges read records the server can stand behind, never a number typed in:
- steps only when the phone filled them in (Health Connect marks DailyWellness.device_fields with 'steps');
- workouts: completed sessions of 10+ recorded minutes, at most 2 a day, by the server's completed_at;
- GPS activities (distance and moving time), saved after the person joined, so nothing is backdated in;
- active minutes as in challenges: GPS moving time plus workouts not already inside an activity, 3 hours a session at
  most and 5 hours a day.

Points: 1 per 1,000 phone steps (up to 15), 5 per workout (up to 2) and 1 per GPS km (up to 10); 30 a day at most.
A day is paid once it is over; for 7 days after, a late phone sync can top it up, but points are never taken back.

Companies see groups, never people: every figure comes from at least MIN_GROUP people, and is rounded, or it is not shown.
They never see meals, weight, sleep, mood, cycle, glucose or lab results, because none of those are read here.
"""
import math
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import models

STEP_BLOCK, STEP_POINTS_MAX = 1000, 15
WORKOUT_POINTS, WORKOUTS_PER_DAY, WORKOUT_MIN = 5, 2, 10
KM_POINTS_MAX = 10
DAY_POINTS_MAX = 30
TOP_UP_DAYS = 7
SESSION_MINUTES, MINUTES_PER_DAY = 180, 300
MIN_GROUP = 5
ROUND = {'active_minutes': 5, 'steps': 100, 'workouts': 0.1, 'people': 1}
METRICS = ('active_minutes', 'steps', 'workouts')
BONUS_MAX = 500


def _utc(d, zone):
    return datetime.combine(d, time.min, zone).astimezone(timezone.utc).replace(tzinfo=None)


def _local(stamp, zone):
    return stamp.replace(tzinfo=timezone.utc).astimezone(zone).date()


def verified(db, since, tz, start, end):
    """{uid: {date: {steps, workouts, km, minutes}}} for start..end (local dates in tz). since: {uid: datetime joined}."""
    zone = ZoneInfo(tz); uids = list(since)
    out = {u: defaultdict(lambda: {'steps': 0, 'workouts': 0, 'km': 0.0, 'minutes': 0.0}) for u in uids}
    if not uids: return out
    lo, hi = _utc(start, zone), _utc(end + timedelta(days=1), zone)
    for row in db.query(models.DailyWellness).filter(models.DailyWellness.user_id.in_(uids), models.DailyWellness.day >= start.isoformat(),
                                                     models.DailyWellness.day <= end.isoformat()).all():
        d = date.fromisoformat(row.day)
        if 'steps' in (row.device_fields or []) and d >= _local(since[row.user_id], zone): out[row.user_id][d]['steps'] = row.steps or 0
    linked = set()
    for a in db.query(models.Activity).filter(models.Activity.user_id.in_(uids), models.Activity.is_deleted.is_(False),
                                              models.Activity.started_at >= lo, models.Activity.started_at < hi).all():
        if a.created_at < since[a.user_id] or a.started_at < since[a.user_id]: continue
        if a.session_id: linked.add(a.session_id)
        day = out[a.user_id][_local(a.started_at, zone)]
        day['km'] += (a.distance_m or 0) / 1000
        day['minutes'] += min(SESSION_MINUTES, (a.moving_s or 0) / 60)
    sessions = db.query(models.WorkoutSession).filter(models.WorkoutSession.user_id.in_(uids), models.WorkoutSession.status == 'completed',
                                                      models.WorkoutSession.is_deleted.is_(False), models.WorkoutSession.completed_at >= lo,
                                                      models.WorkoutSession.completed_at < hi).all()
    for s in sorted(sessions, key=lambda s: s.completed_at):
        if s.completed_at < since[s.user_id]: continue
        day = out[s.user_id][_local(s.completed_at, zone)]
        if (s.recorded_minutes or 0) >= WORKOUT_MIN and day['workouts'] < WORKOUTS_PER_DAY: day['workouts'] += 1
        if s.id not in linked: day['minutes'] += min(SESSION_MINUTES, s.recorded_minutes or 0)
    for days in out.values():
        for v in days.values(): v['minutes'] = min(MINUTES_PER_DAY, v['minutes']); v['km'] = round(v['km'], 2)
    return out


def day_points(v):
    """Points for one day's verified movement, with what each part gave."""
    parts = {'steps': min(STEP_POINTS_MAX, (v.get('steps') or 0) // STEP_BLOCK),
             'workouts': min(WORKOUTS_PER_DAY, v.get('workouts') or 0) * WORKOUT_POINTS,
             'km': min(KM_POINTS_MAX, math.floor(v.get('km') or 0))}
    return min(DAY_POINTS_MAX, sum(parts.values())), parts


def settle(db, user_id, joined_at, tz, today):
    """Pay every finished day since joining (from TOP_UP_DAYS back), and top up days a late sync improved. Returns the
    points added. Never lowers a day already paid."""
    first = max(_local(joined_at, ZoneInfo(tz)), today - timedelta(days=TOP_UP_DAYS))
    last = today - timedelta(days=1)
    if first > last: return 0
    days = verified(db, {user_id: joined_at}, tz, first, last)[user_id]
    paid = {e.key: e for e in db.query(models.PointsEntry).filter(models.PointsEntry.user_id == user_id, models.PointsEntry.kind == 'day',
                                                                   models.PointsEntry.key >= f'day:{first}', models.PointsEntry.key <= f'day:{last}').all()}
    added, d = 0, first
    while d <= last:
        total, parts = day_points(days.get(d, {}))
        row = paid.get(f'day:{d}')
        if row is None and total > 0:
            db.add(models.PointsEntry(user_id=user_id, key=f'day:{d}', kind='day', points=total, detail=parts)); added += total
        elif row is not None and total > row.points:
            added += total - row.points; row.points = total; row.detail = parts
        d += timedelta(days=1)
    db.flush()
    return added


def balance(db, user_id):
    from sqlalchemy import func
    return int(db.query(func.coalesce(func.sum(models.PointsEntry.points), 0)).filter(models.PointsEntry.user_id == user_id).scalar() or 0)


# ── Companies: groups only ───────────────────────────────────────────────────────────────────────────────────

def rounded(metric, value):
    step = ROUND[metric]
    return round(round(value / step) * step, 1) if step < 1 else int(round(value / step) * step)


def group_figures(days_by_user, start, end):
    """Averages per person across a group for start..end, or None when fewer than MIN_GROUP people are in it.
    steps: the average day among people whose phone counts steps (needs MIN_GROUP of them too)."""
    people = list(days_by_user)
    if len(people) < MIN_GROUP: return None
    n_days = (end - start).days + 1
    minutes = [sum(v['minutes'] for d, v in days.items() if start <= d <= end) for days in days_by_user.values()]
    workouts = [sum(v['workouts'] for d, v in days.items() if start <= d <= end) for days in days_by_user.values()]
    active = sum(1 for m, w in zip(minutes, workouts) if m > 0 or w > 0)
    stepped = [[v['steps'] for d, v in days.items() if start <= d <= end and v['steps'] > 0] for days in days_by_user.values()]
    stepped = [s for s in stepped if s]
    out = {'people': len(people), 'active_people': rounded('people', active) if active >= MIN_GROUP else None,
           'active_minutes': rounded('active_minutes', sum(minutes) / len(people)), 'workouts': rounded('workouts', sum(workouts) / len(people)),
           'steps': rounded('steps', sum(sum(s) / len(s) for s in stepped) / len(stepped)) if len(stepped) >= MIN_GROUP else None,
           'days': n_days}
    return out


def score(metric, days, start, end):
    """One person's contribution to a team challenge (shown only to them; teams compare averages)."""
    inside = [v for d, v in days.items() if start <= d <= end]
    if metric == 'steps': return sum(v['steps'] for v in inside)
    if metric == 'workouts': return sum(v['workouts'] for v in inside)
    return int(sum(v['minutes'] for v in inside))


def standings(metric, teams, start, end):
    """teams: {team_id: {uid: days}}. Teams with fewer than MIN_GROUP people are left out (counted in 'hidden').
    Teams compare their average per person, so a big team has no head start. Ties share a rank."""
    rows, hidden = [], 0
    for team_id, members in teams.items():
        if len(members) < MIN_GROUP: hidden += 1; continue
        avg = sum(score(metric, days, start, end) for days in members.values()) / len(members)
        rows.append({'team_id': team_id, 'people': len(members), 'average': rounded(metric, avg)})
    rows.sort(key=lambda r: -r['average'])
    for i, r in enumerate(rows): r['rank'] = rows[i - 1]['rank'] if i and r['average'] == rows[i - 1]['average'] else i + 1
    return rows, hidden
