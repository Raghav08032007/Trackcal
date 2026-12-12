"""Phase 24 benchmark: a simulated pilot company, 20 staff in 4 teams (6, 6, 5 and 3 people), for 30 days.

Each person follows a plan written out below: phone steps on some days, steps typed by hand on others, recorded workouts
(some under 10 minutes, one over 3 hours), GPS walks and runs, and one workout recorded inside a GPS run (counted once).
The expected results are worked out by hand from the plan (simple sums, without the app's code), then compared with
what the app gives:
  - points for every person and every day they were in rewards,
  - the standings of a 30-day team challenge on active minutes, and on steps,
  - the company and team figures for each of the last 4 weeks,
  - privacy: the team of 3 never appears, no figure comes from fewer than 5 people, and no admin answer carries anyone's
    own numbers.

Run: DB_NAME=trackcal_phase3_test .venv/Scripts/python scripts/work_pilot_bench.py
"""
import json
import os
import math
import sys
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import database  # noqa: E402
import models  # noqa: E402
from services import partners  # noqa: E402

TZ = 'Asia/Kolkata'
END = date(2026, 12, 9)                     # the last day (a Wednesday)
START = END - timedelta(days=29)            # 30 days
JOINED = datetime(2026, 11, 9, 18, 30)      # 10 November, 00:00 in India, in UTC
TEAMS = {'Sales': 6, 'Engineering': 6, 'Support': 5, 'Design': 3}
OFFSET = timedelta(hours=5, minutes=30)


def plan(person, d):
    """What person (0-19) did on day d: a dict the seeding and the hand count both read."""
    k = (d - START).days
    day = {'phone_steps': 0, 'typed_steps': 0, 'workouts': [], 'runs': []}
    if person % 4 != 3:                                  # three in four carry a phone that counts steps
        if (k + person) % 7 != 0: day['phone_steps'] = 3000 + 650 * ((k * 7 + person * 3) % 19)   # 3,000 to 14,700
    else:
        day['typed_steps'] = 9000                        # typed by hand: never counts
    if (k + person) % 3 == 0: day['workouts'].append(25 + (person % 5) * 5)
    if (k + person) % 5 == 1: day['workouts'].append(8)  # too short for points; its minutes still count as active
    if person % 2 == 0 and (k + person) % 4 == 2: day['runs'].append((2.5 + (person % 3) * 1.7, 20 + person))   # (km, minutes)
    if person == 4 and k == 12: day['workouts'].append(240)   # a long session: 180 minutes count, as in challenges
    return day


def hand_points(day):
    steps = min(15, day['phone_steps'] // 1000)
    workouts = min(2, sum(1 for m in day['workouts'] if m >= 10)) * 5
    km = min(10, math.floor(sum(r[0] for r in day['runs'])))
    return min(30, steps + workouts + km)


def hand_minutes(day):
    return min(300, sum(min(180, m) for m in day['workouts']) + sum(min(180, r[1]) for r in day['runs']))


def hand_workouts(day):
    return min(2, sum(1 for m in day['workouts'] if m >= 10))


def seed(db):
    stamp = uuid.uuid4().hex[:8]
    org = models.Organisation(name=f'Pilot {stamp}', plan='pilot', seats=60, timezone=TZ)
    db.add(org); db.flush()
    teams, people = {}, []
    for name in TEAMS:
        t = models.OrgTeam(org_id=org.id, name=name); db.add(t); db.flush(); teams[name] = t.id
    order = [name for name, n in TEAMS.items() for _ in range(n)]
    for i, team in enumerate(order):
        u = models.User(email=f'pilot-{stamp}-{i}@tests.example.com', hashed_password='x', email_verified=True)
        db.add(u); db.flush(); people.append((u.id, team))
        db.add(models.UserProfile(user_id=u.id, display_name=f'Staff {i + 1}'))
        db.add(models.OrgMember(user_id=u.id, org_id=org.id, team_id=teams[team], role='admin' if i == 0 else 'member', joined_at=JOINED, consent_at=JOINED))
        db.add(models.RewardsAccount(user_id=u.id, joined_at=JOINED))
        db.merge(models.PersonalizationProfile(user_id=u.id, preferences={'timezone': TZ}, step=1, revision=1))
        d = START
        while d <= END:
            day = plan(i, d)
            if day['phone_steps'] or day['typed_steps']:
                db.add(models.DailyWellness(user_id=u.id, day=str(d), steps=day['phone_steps'] or day['typed_steps'], water_ml=0, active_minutes=0, activity='', burn_kcal=0,
                                            device_fields=['steps'] if day['phone_steps'] else []))
            noon = datetime.combine(d, datetime.min.time()) + timedelta(hours=12) - OFFSET
            for j, minutes in enumerate(day['workouts']):
                at = noon + timedelta(hours=j)
                db.add(models.WorkoutSession(user_id=u.id, name='Workout', status='completed', details={}, recorded_minutes=minutes, active_seconds=minutes * 60,
                                             started_at=at - timedelta(minutes=minutes), completed_at=at, running_since=None))
            for km, minutes in day['runs']:
                at = noon - timedelta(hours=4)
                db.add(models.Activity(user_id=u.id, sport='run', name='Run', started_at=at, distance_m=km * 1000, moving_s=minutes * 60, elapsed_s=minutes * 60 + 60,
                                       stats={}, route=[], created_at=at + timedelta(hours=1)))
            d += timedelta(days=1)
    # A workout recorded inside a GPS run: its minutes count once.
    inside_day = START + timedelta(days=20)
    noon = datetime.combine(inside_day, datetime.min.time()) + timedelta(hours=7) - OFFSET
    s = models.WorkoutSession(user_id=people[3][0], name='Run with the app', status='completed', details={}, recorded_minutes=30, active_seconds=1800,
                              started_at=noon - timedelta(minutes=30), completed_at=noon, running_since=None)
    db.add(s); db.flush()
    db.add(models.Activity(user_id=people[3][0], sport='run', name='Run with the app', started_at=noon - timedelta(minutes=30), distance_m=4200, moving_s=1800,
                           elapsed_s=1850, stats={}, route=[], created_at=noon, session_id=s.id))
    db.commit()
    return org, people, teams


def run():
    with database.SessionLocal() as db:
        org, people, teams = seed(db)
        index = {uid: i for i, (uid, _) in enumerate(people)}
        hand = {i: {} for i in range(len(people))}
        for i in hand:
            d = START
            while d <= END:
                day = plan(i, d)
                if i == 3 and d == START + timedelta(days=20): day = {**day, 'workouts': day['workouts'] + [30], 'runs': day['runs'] + [(4.2, 30)], 'inside': True}
                hand[i][d] = day
                d += timedelta(days=1)

        # 1. Points for every day (settled for the 7 days the app pays at a time; checked here day by day for all 30).
        days = partners.verified(db, {uid: JOINED for uid, _ in people}, TZ, START, END)
        point_checks = point_ok = 0; misses = []
        for uid, _ in people:
            i = index[uid]
            for d, day in hand[i].items():
                expected = hand_points(day) if not day.get('inside') else min(30, min(15, day['phone_steps'] // 1000) + min(2, sum(1 for m in day['workouts'] if m >= 10)) * 5 + min(10, math.floor(sum(r[0] for r in day['runs']))))
                got = partners.day_points(days[uid].get(d, {}))[0]
                point_checks += 1; point_ok += got == expected
                if got != expected: misses.append({'person': i, 'day': str(d), 'expected': expected, 'got': got})

        # 2. Team challenge standings (active minutes, then steps), teams compare their average per person.
        def hand_minutes_any(day):
            if day.get('inside'):   # the workout inside the run counts once: the run's 30 minutes
                return min(300, sum(min(180, m) for m in day['workouts'][:-1]) + sum(min(180, r[1]) for r in day['runs']))
            return hand_minutes(day)

        def hand_standings(metric):
            rows = []
            for name, n in TEAMS.items():
                if n < partners.MIN_GROUP: continue
                members = [index[uid] for uid, team in people if team == name]
                totals = []
                for i in members:
                    if metric == 'active_minutes': totals.append(int(sum(hand_minutes_any(day) for day in hand[i].values())))
                    else: totals.append(sum(day['phone_steps'] for day in hand[i].values()))
                rows.append((teams[name], partners.rounded(metric, sum(totals) / len(totals))))
            return sorted(rows, key=lambda r: -r[1])

        by_team = {}
        for uid, team in people: by_team.setdefault(teams[team], {})[uid] = days[uid]
        standing_checks = standing_ok = 0
        for metric in ('active_minutes', 'steps'):
            got, hidden = partners.standings(metric, by_team, START, END)
            want = hand_standings(metric)
            standing_checks += 1
            standing_ok += [(r['team_id'], r['average']) for r in got] == want and hidden == 1

        # 3. Weekly figures, company and teams, for the last 4 weeks; groups under 5 show nothing.
        from routers import work
        report = work.report(db, org, db.query(models.OrgMember).filter_by(org_id=org.id).all(), END)
        figure_checks = figure_ok = 0
        for week in report['weeks']:
            a, b = date.fromisoformat(week['start']), date.fromisoformat(week['end'])

            def hand_group(members):
                if len(members) < partners.MIN_GROUP: return None
                mins = [sum(hand_minutes_any(day) for d, day in hand[i].items() if a <= d <= b) for i in members]
                wk = [sum(hand_workouts(day) for d, day in hand[i].items() if a <= d <= b) for i in members]
                stepped = [[day['phone_steps'] for d, day in hand[i].items() if a <= d <= b and day['phone_steps']] for i in members]
                stepped = [s for s in stepped if s]
                active = sum(1 for m, w in zip(mins, wk) if m or w)
                return {'people': len(members), 'active_people': active if active >= 5 else None,
                        'active_minutes': partners.rounded('active_minutes', sum(mins) / len(members)), 'workouts': partners.rounded('workouts', sum(wk) / len(members)),
                        'steps': partners.rounded('steps', sum(sum(s) / len(s) for s in stepped) / len(stepped)) if len(stepped) >= 5 else None, 'days': (b - a).days + 1}

            figure_checks += 1; figure_ok += week['company'] == hand_group(list(range(len(people))))
            for t in week['teams']:
                name = next(n for n, tid in teams.items() if tid == t['team_id'])
                figure_checks += 1; figure_ok += t['figures'] == hand_group([index[uid] for uid, team in people if team == name])

        # 4. Privacy: nothing from fewer than 5 people, and the admin answer holds no one's own numbers.
        small = [t for w in report['weeks'] for t in w['teams'] if t['team'] == 'Design']
        privacy = {'small_team_hidden_in_report': all(t['figures'] is None for t in small),
                   'small_team_hidden_in_standings': all(r['team_id'] != teams['Design'] for r in partners.standings('active_minutes', by_team, START, END)[0]),
                   'every_shown_group_has_5_or_more': all((f is None) or f['people'] >= 5 for w in report['weeks'] for f in [w['company']] + [t['figures'] for t in w['teams']])}
        admin = db.get(models.User, people[0][0])
        view = work.admin_view(admin, db)
        text = json.dumps(view, default=str)
        privacy['admin_answer_has_no_personal_figures'] = all(set(p) == {'id', 'name', 'team', 'team_id', 'role', 'joined_on', 'me'} for p in view['people']) \
            and not any(word in text for word in ('meal', 'weight', 'sleep', 'mood', 'cycle', 'glucose', 'points'))

        # 5. Settling pays the last 7 finished days once and never twice.
        uid = people[5][0]
        first = partners.settle(db, uid, JOINED, TZ, END); again = partners.settle(db, uid, JOINED, TZ, END); db.commit()
        expected7 = sum(hand_points(hand[5][END - timedelta(days=n)]) for n in range(1, 8))
        settle_ok = first == expected7 and again == 0

        result = {'people': len(people), 'teams': TEAMS, 'days': 30,
                  'points': {'checked': point_checks, 'agree': point_ok, 'pct': round(100 * point_ok / point_checks, 1), 'misses': misses[:5]},
                  'standings': {'checked': standing_checks, 'agree': standing_ok},
                  'figures': {'checked': figure_checks, 'agree': figure_ok, 'pct': round(100 * figure_ok / figure_checks, 1)},
                  'privacy': privacy, 'settle_once': settle_ok}
        result['all_agree'] = point_ok == point_checks and standing_ok == standing_checks and figure_ok == figure_checks and all(privacy.values()) and settle_ok
        db.delete(org); db.commit()
        return result


if __name__ == '__main__':
    os.environ.setdefault('FEATURE_WORK', 'true')
    print(json.dumps(run(), indent=1))
