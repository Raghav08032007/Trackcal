"""Phase 23: rings, streaks and the recap (services/rings.py, routers/rings.py). The ring rules (meals, active minutes without
counting a walk twice, mindful minutes with caps); the streak with earned freezes, rest days and today; goals and "rest
today"; the monthly and yearly recap; the club league (opt-in, members only, points capped, blocked people hidden); the
export; the gateway; and the 30-day diary benchmark."""
import sys
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

import database
import models
from services import adventure
from services import rings as r
from tests.client import client
from tests.test_adventure import account
from tests.test_social import member
from tests.test_web_gateway import browser, post, signed_up

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import rings_bench  # noqa: E402

R = '/api/v1/rings'
C = '/api/v1/communities'
NOW = datetime(2026, 12, 9, 6, 30, tzinfo=timezone.utc)      # 12:00 in India, a Wednesday
TODAY = date(2026, 12, 9)


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(adventure, 'now', lambda: NOW)
    monkeypatch.setenv('FEATURE_SOCIAL_FEED', 'true'); monkeypatch.setenv('FEATURE_COMMUNITIES', 'true')


def at(hhmm, day=date(2026, 12, 1)):
    h, m = map(int, hhmm.split(':'))
    return datetime.combine(day, datetime.min.time()) + timedelta(hours=h, minutes=m)


def rings_on(meals=0, move=0, mind=0, goals=r.DEFAULT_GOALS):
    return r.day_rings({'meals': meals, 'move': move, 'mind': mind}, goals)


def days(statuses, end=TODAY):
    """{day: rings} from a string, oldest first: C counted (2 rings), . nothing logged, x logged but no ring closed."""
    out = {}
    for i, ch in enumerate(statuses):
        d = end - timedelta(days=len(statuses) - 1 - i)
        if ch == 'C': out[d] = rings_on(3, 30, 0)
        elif ch == 'x': out[d] = rings_on(1, 5, 0)
    return out


def seed(uid, tz='Asia/Kolkata', rest_days=None, **day_data):
    with database.SessionLocal() as db:
        prefs = {'timezone': tz, **({'rest_days': rest_days} if rest_days is not None else {})}
        db.merge(models.PersonalizationProfile(user_id=uid, preferences=prefs, step=1, revision=1))
        for day, items in day_data.items():
            d = date.fromisoformat(day.replace('_', '-')[1:])
            for hhmm, kind in items.get('meals', []):
                db.add(models.MealLog(user_id=uid, logged_at=at(hhmm, d) - timedelta(hours=5, minutes=30), meal_type=models.MealType(kind), total_calories=450))
            if items.get('active'): db.add(models.DailyWellness(user_id=uid, day=d.isoformat(), active_minutes=items['active']))
            for kind, minutes in items.get('mind', []): db.add(models.MindSession(user_id=uid, kind=kind, item=f'{kind}:t', minutes=minutes, day=d))
        db.commit()


# ── The ring rules ──────────────────────────────────────────────────────────────────────────────────────────────────

def test_meals_count_breakfast_lunch_and_dinner_once_and_snacks_an_hour_apart():
    assert r.count_meals([(at('13:00'), 'lunch'), (at('13:05'), 'lunch'), (at('08:00'), 'breakfast')]) == 2
    assert r.count_meals([(at('13:00'), 'lunch'), (at('13:40'), 'snack'), (at('16:00'), 'snack'), (at('16:30'), 'other')]) == 2
    assert r.count_meals([(at('10:00'), 'drink', 0), (at('12:00'), 'drink', 250)]) == 1        # water no, a shake yes
    assert r.count_meals([]) == 0


def test_mind_minutes_count_courses_in_full_cap_sleep_and_focus_and_add_a_minute_for_the_checkin():
    assert r.mind_minutes([('course', 5), ('breathe', 3)], False) == 8
    assert r.mind_minutes([('sleep', 45), ('sleep', 30), ('focus', 50)], True) == 21
    assert r.mind_minutes([], True) == 1


def test_a_ring_closes_at_its_goal_and_league_points_stop_at_the_goal():
    day = rings_on(meals=2, move=90, mind=5)
    assert (day['eat']['closed'], day['move']['closed'], day['mind']['closed'], day['closed']) == (False, True, True, 2)
    assert day['move']['pct'] == 300 and r.points(day) == 67 + 100 + 100


# ── The streak ──────────────────────────────────────────────────────────────────────────────────────────────────────

def test_seven_days_in_a_row_earn_a_freeze_that_covers_a_missed_day():
    s = r.streak(days('CCCCCCC.C'), TODAY, set(), set())
    assert (s['current'], s['best'], s['freezes']) == (8, 8, 0)
    assert [h['status'] for h in s['history']] == ['counted'] * 6 + ['earned', 'frozen', 'counted']


def test_without_a_freeze_a_missed_day_ends_the_streak_and_freezes_stop_at_two():
    assert r.streak(days('CCC.CC'), TODAY, set(), set())['current'] == 2
    s = r.streak(days('C' * 21), TODAY, set(), set())
    assert s['freezes'] == 2 and s['next_freeze_in'] is None
    after = r.streak(days('C' * 21 + '...C'), TODAY, set(), set())
    assert (after['current'], after['best'], after['freezes']) == (1, 21, 0) and [h['status'] for h in after['history'][-4:]] == ['frozen', 'frozen', 'missed', 'counted']


def test_rest_days_keep_the_streak_without_adding_and_today_never_breaks_it():
    rest = {TODAY - timedelta(days=1)}
    s = r.streak(days('CCC.x'), TODAY, rest, set())
    assert s['current'] == 3 and s['history'][-2]['status'] == 'rest' and s['history'][-1]['status'] == 'today' and not s['today_counts']
    sunday = r.streak(days('CC.C', end=date(2026, 12, 7)), date(2026, 12, 7), set(), {6})      # 6 December is a Sunday
    assert sunday['current'] == 3 and sunday['history'][2]['status'] == 'rest'
    assert r.streak({}, TODAY, set(), set())['current'] == 0


# ── The API ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_rings_come_from_the_persons_own_logs_in_their_time_zone():
    uid, h = account()
    seed(uid, d2026_12_09={'meals': [('00:20', 'snack'), ('08:00', 'breakfast'), ('13:00', 'lunch')], 'active': 34, 'mind': [('breathe', 4)]})
    data = client.get(R, headers=h).json()
    assert data['today'] == '2026-12-09' and data['goals'] == r.DEFAULT_GOALS
    assert (data['rings']['eat']['value'], data['rings']['move']['value'], data['rings']['mind']['value']) == (3, 34, 4)
    assert data['rings']['closed'] == 2 and data['streak']['today_counts'] and data['streak']['current'] == 1
    assert len(data['week']) == 7 and data['week'][-1]['day'] == '2026-12-09' and data['kcal_today'] == 1350


def test_goals_are_checked_and_change_what_closes():
    uid, h = account()
    seed(uid, d2026_12_09={'meals': [('08:00', 'breakfast'), ('13:00', 'lunch')], 'active': 15})
    assert client.put(f'{R}/settings', headers=h, json={'eat': 9, 'move': 30, 'mind': 5}).status_code == 422
    assert client.put(f'{R}/settings', headers=h, json={'eat': 2, 'move': 30, 'mind': 5, 'extra': 1}).status_code == 422
    data = client.put(f'{R}/settings', headers=h, json={'eat': 2, 'move': 15, 'mind': 1}).json()
    assert data['goals'] == {'eat': 2, 'move': 15, 'mind': 1} and data['rings']['closed'] == 2


def test_rest_today_twice_a_week_can_be_undone_and_planned_weekdays_need_a_plan():
    uid, h = account()
    seed(uid)
    first = client.post(f'{R}/rest', headers=h, json={'rest': True}).json()
    assert first['rest']['today'] and first['rest']['left'] == 1
    assert not client.post(f'{R}/rest', headers=h, json={'rest': False}).json()['rest']['today']
    with database.SessionLocal() as db:
        db.add(models.StreakRecord(user_id=uid, local_day='2026-12-07', kind='rest')); db.add(models.StreakRecord(user_id=uid, local_day='2026-12-08', kind='rest')); db.commit()
    assert client.post(f'{R}/rest', headers=h, json={'rest': True}).status_code == 409
    other, oh = account()
    seed(other, rest_days=[2])                        # chose Wednesday in the plan
    assert client.get(R, headers=oh).json()['rest'] == {'today': True, 'planned_weekday': True, 'weekdays': [2], 'left': 2}
    plain, ph = account()
    with database.SessionLocal() as db:               # a plan with no rest days chosen: the plan's defaults don't count
        db.merge(models.PersonalizationProfile(user_id=plain, preferences={'timezone': 'Asia/Kolkata'}, step=1, revision=1)); db.commit()
    assert client.get(R, headers=ph).json()['rest']['weekdays'] == []


def test_the_monthly_and_yearly_recap():
    uid, h = account()
    seed(uid, d2026_12_01={'meals': [('08:00', 'breakfast'), ('13:00', 'lunch'), ('20:00', 'dinner')], 'active': 40, 'mind': [('course', 5)]},
         d2026_12_02={'meals': [('08:00', 'breakfast')], 'active': 31}, d2026_11_20={'meals': [('08:00', 'breakfast')], 'active': 60})
    with database.SessionLocal() as db:
        meal = db.query(models.MealLog).filter(models.MealLog.user_id == uid, models.MealLog.logged_at >= datetime(2026, 12, 1)).first()
        db.add(models.MealItem(meal_log_id=meal.id, display_name='Poha', quantity_g=200))
        db.add(models.Activity(user_id=uid, sport='run', name='Run', started_at=datetime(2026, 12, 2, 1, 0), distance_m=5200, moving_s=1800, elapsed_s=1900, stats={}, route=[]))
        db.commit()
    month = client.get(f'{R}/recap?period=month&at=2026-12', headers=h).json()
    assert month['start'] == '2026-12-01' and month['end'] == '2026-12-09' and month['days_logged'] == 2
    assert month['perfect_days'] == 1 and month['closed'] == {'eat': 1, 'move': 2, 'mind': 1} and month['longest_streak'] == 1
    assert month['km'] == 5.2 and month['sports'] == {'run': 5.2} and month['top_foods'][0] == {'name': 'poha', 'times': 1} and len(month['series']) == 9
    year = client.get(f'{R}/recap?period=year&at=2026', headers=h).json()
    assert len(year['series']) == 12 and year['days_logged'] == 3 and year['best_month'] == '2026-12'
    for bad in ('period=month&at=2027-01', 'period=month&at=2026-13', 'period=year&at=1999', 'period=week&at=2026'):
        assert client.get(f'{R}/recap?{bad}', headers=h).status_code == 422, bad


# ── The league ──────────────────────────────────────────────────────────────────────────────────────────────────────

def club(h):
    slug = 'qa-' + uuid.uuid4().hex[:10]
    assert client.post(C, headers=h, json={'name': 'League ' + slug[-4:], 'slug': slug, 'category': 'running'}).status_code == 201
    return slug


def test_the_league_is_opt_in_for_members_and_shows_only_points():
    a, ah, a_handle = member(); b, bh, b_handle = member(); outsider, oh, _ = member()
    slug = club(ah)
    assert client.post(f'{C}/{slug}/membership', headers=bh).status_code == 200
    seed(a, d2026_12_08={'meals': [('08:00', 'breakfast'), ('13:00', 'lunch'), ('20:00', 'dinner')], 'active': 120})
    seed(b, d2026_12_09={'meals': [('08:00', 'breakfast')], 'active': 30, 'mind': [('course', 5)]})
    assert client.post(f'{C}/{slug}/league', headers=oh, json={'join': True}).status_code == 403          # not in the club
    first = client.post(f'{C}/{slug}/league', headers=ah, json={'join': True}).json()
    assert first['joined'] and [row['handle'] for row in first['table']] == [a_handle]
    table = client.post(f'{C}/{slug}/league', headers=bh, json={'join': True}).json()['table']
    assert [(row['handle'], row['points'], row['rank'], row['me']) for row in table] == [(b_handle, 233, 1, True), (a_handle, 200, 2, False)]
    assert set(table[0]) == {'handle', 'display_name', 'character_id', 'me', 'points', 'closed', 'perfect', 'rank'}
    assert client.get(f'{C}/{slug}/league', headers=oh).json()['joined'] is False                       # public club: can look
    client.post(f'/api/v1/social/block/{b_handle}', headers=ah, json={'kind': 'block'})
    assert [row['handle'] for row in client.get(f'{C}/{slug}/league', headers=ah).json()['table']] == [a_handle]
    left = client.post(f'{C}/{slug}/league', headers=bh, json={'join': False}).json()
    assert not left['joined']
    assert client.get(R, headers=ah).json()['leagues'] == [{'slug': slug, 'name': 'League ' + slug[-4:]}]


# ── Export, gateway, benchmark ──────────────────────────────────────────────────────────────────────────────────────

def test_export_has_goals_and_leagues():
    uid, h = account()
    client.put(f'{R}/settings', headers=h, json={'eat': 4, 'move': 45, 'mind': 10})
    data = client.get('/api/v1/users/export', headers=h).json()['rings']
    assert (data['goals']['eat_goal'], data['goals']['move_goal'], data['goals']['mind_goal']) == (4, 45, 10) and data['leagues'] == []


def test_the_gateway_forwards_rings_and_the_league_and_never_caches():
    person = browser(); signed_up(person)
    page = person.get('/api/rings')
    assert page.status_code == 200 and page.get_json()['goals'] == r.DEFAULT_GOALS and page.headers['Cache-Control'] == 'no-store'
    assert person.put('/api/rings/settings', json={'eat': 3, 'move': 20, 'mind': 5}, headers={'Origin': 'http://localhost'}).get_json()['goals']['move'] == 20
    assert person.get('/api/rings/recap?period=year&at=2026').status_code == 200
    assert post(person, '/api/rings/rest', {'rest': True}, origin='https://evil.example').status_code == 403
    assert person.get('/api/rings/nothing').status_code == 404 and browser().get('/api/rings').status_code == 401
    assert person.get('/api/communities/qa-nope-league/league').status_code in (404, 403)


def test_the_rings_agree_with_the_30_day_diary():
    uid = str(uuid.uuid4())
    with database.SessionLocal() as db:
        db.add(models.User(id=uid, email=f'rings-{uid[:8]}@tests.example.com', hashed_password='x')); db.commit()
        rings_bench.seed(db, uid)
        out = rings_bench.run(db, uid)
    assert out['ring_days'] == 90 and out['closed_pct'] >= 95 and out['value_pct'] >= 95 and out['streak_agrees']
    assert {d['day'] for d in out['differences']} <= {'2026-11-12', '2026-11-19'}
