"""Running plans from 5 km to marathon (Phase 12): the weeks, each run's steps with pace targets, and how the plan adapts.

Paces come from one number, your 5 km pace (seconds per km): typed in, taken from a recent GPS 5 km, or a safe default for the level.
The zones follow common coaching practice: easy and long runs well slower than 5 km pace, tempo near the pace you could hold for an
hour, intervals a touch faster than 5 km pace. A goal time is predicted with Riegel's formula (T2 = T1 × (D2/D1)^1.06).

The plan adapts from what you actually run:
  * a GPS 5 km (or a run that predicts one) faster than the plan's pace makes the paces faster (never more than 3 % at a time);
  * two hard runs in a row (rated "too hard", or well short of the distance) make the paces 3 % easier and the next week lighter;
  * two or more missed runs in the last 7 days make the next week lighter, so you come back gently instead of catching up.
Every change is written down with its reason so the person sees why the plan moved."""
from __future__ import annotations

from datetime import date, timedelta

GOALS = {
    # goal: (distance m, weeks, first long run km, peak long run km)
    '5k': (5000, 8, 3, 7),
    '10k': (10000, 10, 5, 13),
    'half': (21097.5, 12, 8, 19),
    'marathon': (42195, 16, 12, 32),
}
DAYS = {3: (1, 3, 6), 4: (1, 3, 5, 6), 5: (0, 1, 3, 5, 6)}     # weekdays (Monday 0); the long run is always the last
DEFAULT_5K_PACE = {'new': 480, 'regular': 360}                  # s/km: an 40:00 and a 30:00 5 km
ZONES = {'easy': 1.25, 'long': 1.28, 'tempo': 1.08, 'interval': 0.98}
BAND = {'easy': 0.08, 'long': 0.08, 'tempo': 0.04, 'interval': 0.04, 'race': 0.03}   # ± share of the target pace that is "on pace"
MIN_PACE, MAX_PACE = 150, 720                                   # 2:30 to 12:00 per km


def riegel(seconds, from_m, to_m):
    return seconds * (to_m / from_m) ** 1.06


def pace_for(p5, zone):
    return round(p5 * ZONES[zone])


def goal_pace(p5, goal):
    metres = GOALS[goal][0]
    return round(riegel(p5 * 5, 5000, metres) / (metres / 1000))


def _long_km(goal, week, weeks):
    _, _, first, peak = GOALS[goal]
    taper = 2 if goal == 'marathon' else 1
    build = max(1, weeks - taper - 1)
    if week > weeks - taper:                                     # taper weeks, the last one ending in the race
        return None
    km = first + (peak - first) * min(1.0, (week - 1) / build)
    if week % 4 == 0:                                            # every fourth week is a lighter one
        km *= 0.8
    return round(km)


def _steps_runwalk(week, weeks):
    """New runners on the 5 km plan start with run-walk minutes and build to 25-30 minutes of running."""
    run_s = [60, 90, 120, 180, 300, 480, 600, 1500][min(week - 1, 7)] if weeks == 8 else 60 * week
    walk_s = 90 if run_s < 300 else 120 if run_s < 1500 else 0
    total = 1500 if run_s < 1500 else run_s
    reps = max(1, total // (run_s + walk_s)) if walk_s else 1
    steps = [{'kind': 'warmup', 'duration_s': 300}]
    for i in range(reps):
        steps.append({'kind': 'run', 'duration_s': run_s, 'zone': 'easy'})
        if walk_s and i < reps - 1:
            steps.append({'kind': 'walk', 'duration_s': walk_s})
    steps.append({'kind': 'cooldown', 'duration_s': 300})
    return steps


def _interval_steps(goal, week, weeks, long_km=None):
    sets = {'5k': [(6, 400), (8, 400), (5, 600), (4, 800), (6, 600), (5, 800), (4, 1000)],
            '10k': [(5, 800), (6, 800), (4, 1000), (5, 1000), (3, 1600), (6, 1000)],
            'half': [(5, 1000), (6, 1000), (4, 1600), (3, 2000), (5, 1600)],
            'marathon': [(6, 1000), (5, 1600), (4, 2000), (3, 3000), (6, 1600)]}[goal]
    reps, metres = sets[(week // 2) % len(sets)]
    if long_km:                                                  # the long run stays the week's biggest session: hard metres
        reps = max(3, min(reps, int(long_km * 600 // metres)))   # at most 60% of it, never fewer than 3 repeats
    steps = [{'kind': 'warmup', 'duration_s': 600}]
    for i in range(reps):
        steps.append({'kind': 'run', 'distance_m': metres, 'zone': 'interval'})
        if i < reps - 1:
            steps.append({'kind': 'recover', 'duration_s': 90 if metres <= 800 else 120})
    steps.append({'kind': 'cooldown', 'duration_s': 600})
    return steps


def _tempo_steps(goal, week, weeks):
    minutes = min({'5k': 25, '10k': 35, 'half': 45, 'marathon': 50}[goal], 15 + 2 * (week - 1))
    return [{'kind': 'warmup', 'duration_s': 600}, {'kind': 'run', 'duration_s': minutes * 60, 'zone': 'tempo'}, {'kind': 'cooldown', 'duration_s': 600}]


def week_plan(goal, level, days, week, weeks, scale=1.0):
    """The runs of one week, before paces: [{'key', 'day' (weekday), 'type', 'steps'}]."""
    weekdays = DAYS[days]
    long_km = _long_km(goal, week, weeks)
    runs = []
    if long_km is None:                                          # taper: short and sharp, then the race on the last day
        last = week == weeks
        base = max(2, round(GOALS[goal][2] * (0.5 if last else 0.75)))
        for i, d in enumerate(weekdays):
            if last and i == len(weekdays) - 1:
                runs.append({'day': d, 'type': 'race', 'steps': [{'kind': 'run', 'distance_m': GOALS[goal][0], 'zone': 'race'}]})
            elif i == 1:
                runs.append({'day': d, 'type': 'tempo', 'steps': [{'kind': 'warmup', 'duration_s': 600}, {'kind': 'run', 'duration_s': 900 if last else 1200, 'zone': 'tempo'}, {'kind': 'cooldown', 'duration_s': 600}]})
            else:
                runs.append({'day': d, 'type': 'easy', 'steps': [{'kind': 'run', 'distance_m': base * 1000, 'zone': 'easy'}]})
        return [dict(r, key=f'w{week}d{r["day"]}') for r in runs]
    long_km = max(2, round(long_km * scale))
    easy_km = max(2, round(long_km * 0.5))
    for i, d in enumerate(weekdays):
        if i == len(weekdays) - 1:
            runs.append({'day': d, 'type': 'long', 'steps': [{'kind': 'run', 'distance_m': long_km * 1000, 'zone': 'long'}]})
        elif level == 'new' and goal == '5k':
            runs.append({'day': d, 'type': 'runwalk', 'steps': _steps_runwalk(week, weeks)})
        elif i == 1 and level != 'new':
            runs.append({'day': d, 'type': 'intervals' if week % 2 else 'tempo',
                         'steps': _interval_steps(goal, week, weeks, long_km) if week % 2 else _tempo_steps(goal, week, weeks)})
        else:
            runs.append({'day': d, 'type': 'easy', 'steps': [{'kind': 'run', 'distance_m': easy_km * 1000, 'zone': 'easy'}]})
    return [dict(r, key=f'w{week}d{r["day"]}') for r in runs]


def with_paces(run, p5, goal):
    """Each running step gets its target pace and the band that counts as on pace; totals for the card."""
    steps, metres, seconds = [], 0.0, 0.0
    for s in run['steps']:
        s = dict(s)
        zone = s.get('zone')
        if s['kind'] == 'run' and zone:
            pace = goal_pace(p5, goal) if zone == 'race' else pace_for(p5, zone)
            s['pace_s'] = pace
            s['band_s'] = max(5, round(pace * BAND[zone]))
            if 'distance_m' in s:
                seconds += s['distance_m'] / 1000 * pace; metres += s['distance_m']
            else:
                seconds += s['duration_s']; metres += s['duration_s'] / pace * 1000
        else:
            gentle = pace_for(p5, 'easy') * (1.0 if s['kind'] in ('warmup', 'cooldown') else 1.8)   # recoveries and walks are slow
            seconds += s['duration_s']; metres += s['duration_s'] / gentle * 1000
        steps.append(s)
    return {**run, 'steps': steps, 'metres': round(metres, -1), 'seconds': round(seconds)}


def start_monday(today: date):
    return today - timedelta(days=today.weekday())


def schedule(plan_row, today: date):
    """Every run of the plan with its date, paces and result."""
    state = plan_row.state or {}
    p5, results = state.get('p5', DEFAULT_5K_PACE['regular']), state.get('results', {})
    scales = {int(k): v for k, v in state.get('week_scale', {}).items()}
    out = []
    for week in range(1, plan_row.weeks + 1):
        for run in week_plan(plan_row.goal, plan_row.level, plan_row.days, week, plan_row.weeks, scales.get(week, 1.0)):
            day = plan_row.start_date + timedelta(days=(week - 1) * 7 + run['day'])
            item = with_paces(run, p5, plan_row.goal)
            item.update(week=week, date=day.isoformat(), result=results.get(run['key']))
            item['status'] = 'done' if item['result'] else 'missed' if day < today else 'today' if day == today else 'planned'
            out.append(item)
    return out


def adapt(plan_row, today: date, effort=None, result=None, fresh_5k_s=None):
    """Apply the rules above after a run is saved (or when the plan is opened). Returns the changes made, newest last."""
    state = dict(plan_row.state or {})
    p5 = state.get('p5', DEFAULT_5K_PACE[plan_row.level])
    changes = list(state.get('changes', []))
    scales = dict(state.get('week_scale', {}))
    current_week = max(1, min(plan_row.weeks, (today - plan_row.start_date).days // 7 + 1))
    made = []

    if fresh_5k_s and MIN_PACE * 5 <= fresh_5k_s <= MAX_PACE * 5:
        new_p5 = fresh_5k_s / 5
        if new_p5 < p5 * 0.995:
            new_p5 = max(new_p5, p5 * 0.97)                       # at most 3 % faster at a time
            made.append({'on': today.isoformat(), 'why': 'faster', 'from': round(p5), 'to': round(new_p5)})
            p5 = new_p5

    hard = list(state.get('hard', []))
    if result is not None:
        hard.append(bool(effort == 4 or (result.get('completed', 1) < 0.8)))
        hard = hard[-2:]
        if hard == [True, True]:
            new_p5 = min(MAX_PACE, p5 * 1.03)
            nxt = current_week + 1
            if nxt <= plan_row.weeks:
                scales[str(nxt)] = round(min(scales.get(str(nxt), 1.0), 0.85), 2)
            made.append({'on': today.isoformat(), 'why': 'hard', 'from': round(p5), 'to': round(new_p5)})
            p5, hard = new_p5, []

    # Missed runs: count once per week, so opening the plan twice doesn't lighten it twice.
    if result is None:
        runs = schedule(plan_row, today)
        missed = [r for r in runs if r['status'] == 'missed' and today - timedelta(days=7) <= date.fromisoformat(r['date']) < today]
        nxt = current_week + 1
        flag = f'missed:{current_week}'
        if len(missed) >= 2 and nxt <= plan_row.weeks and flag not in state.get('flags', []):
            scales[str(nxt)] = round(min(scales.get(str(nxt), 1.0), 0.85), 2)
            state['flags'] = state.get('flags', []) + [flag]
            made.append({'on': today.isoformat(), 'why': 'missed', 'count': len(missed)})

    state.update(p5=round(p5, 1), week_scale=scales, hard=hard, changes=(changes + made)[-20:])
    plan_row.state = state
    return made


def grade(run, activity, step_results=None):
    """How a saved activity went against the planned run: share of the distance done and the pace against target.
    The distance always comes from the server's GPS measurement; the phone's per-step times only grade intervals."""
    planned = run['metres'] or 1
    completed = min(1.5, activity.distance_m / planned)
    targets = [s for s in run['steps'] if s['kind'] == 'run' and 'pace_s' in s]
    pace = None
    if step_results and run['type'] in ('intervals', 'runwalk', 'tempo'):
        ratios = []
        for s, r in zip([s for s in run['steps']], step_results):
            if s['kind'] == 'run' and 'pace_s' in s and isinstance(r, dict) and (r.get('metres') or 0) > 50 and (r.get('seconds') or 0) > 10:
                ratios.append((float(r['seconds']) / (float(r['metres']) / 1000)) / s['pace_s'])
        if ratios:
            pace = sum(ratios) / len(ratios)
    if pace is None and targets and activity.distance_m > 200 and activity.moving_s > 0:
        target = sum(s['pace_s'] * (s.get('distance_m') or s['duration_s'] / s['pace_s'] * 1000) for s in targets) / \
            sum(s.get('distance_m') or s['duration_s'] / s['pace_s'] * 1000 for s in targets)
        pace = (activity.moving_s / (activity.distance_m / 1000)) / target
    band = max((BAND.get(s.get('zone'), 0.05) for s in targets), default=0.05)
    verdict = None if pace is None else 'fast' if pace < 1 - band * 1.5 else 'slow' if pace > 1 + band * 1.5 else 'on'
    return {'completed': round(completed, 2), 'pace_ratio': None if pace is None else round(pace, 3), 'verdict': verdict}


def predicted_5k(activity):
    """A 5 km time from this activity's best efforts: the 5 km itself, else Riegel from the longest effort of at least 3 km, else
    Riegel from the whole run when it is 3 km or more (a "5 km" loop that GPS measures at 4.99 km has no 5 km effort)."""
    efforts = (activity.stats or {}).get('best_efforts', [])
    five = [e for e in efforts if abs(e.get('distance_m', 0) - 5000) < 1]
    if five:
        return five[0]['seconds']
    longer = [e for e in efforts if e.get('distance_m', 0) >= 3000]
    if longer:
        e = max(longer, key=lambda e: e['distance_m'])
        return riegel(e['seconds'], e['distance_m'], 5000)
    distance, moving = getattr(activity, 'distance_m', 0) or 0, getattr(activity, 'moving_s', 0) or 0
    if distance >= 3000 and moving > 0:
        return riegel(moving, distance, 5000)
    return None
