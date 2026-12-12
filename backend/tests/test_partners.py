"""Phase 24: partners and work (services/partners.py, routers/rewards.py, routers/work.py). Points from verified movement
only (typed steps earn nothing), paid once per finished day and topped up but never taken back; redeeming partner rewards
(sample codes, real code pools, no double spend, once in 30 days); offers and sponsors for administrators only;
sponsored challenge bonuses; companies (pilot, join with consent and a code, seats, one company at a time, teams, leaving,
admins); group-only reports and team standings (nothing from fewer than 5 people); the export; the gateway; the pilot
benchmark."""
import sys
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

import database
import models
from routers import challenges as challenge_router
from routers import rewards as rewards_router
from services import adventure
from services import partners as p
from tests.client import client
from tests.test_adventure import account
from tests.test_web_gateway import browser, post, signed_up

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import work_pilot_bench  # noqa: E402

RW, WK = '/api/v1/rewards', '/api/v1/work'
NOW = datetime(2026, 12, 9, 6, 30, tzinfo=timezone.utc)      # 12:00 in India
TODAY = date(2026, 12, 9)
JOINED = datetime(2026, 11, 30, 18, 30)                      # 1 December, 00:00 in India
IST = timedelta(hours=5, minutes=30)


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(adventure, 'now', lambda: NOW)
    monkeypatch.setenv('FEATURE_REWARDS', 'true'); monkeypatch.setenv('FEATURE_WORK', 'true')


def person(tz='Asia/Kolkata', joined=JOINED, rewards=True, name=None, minor=False):
    uid, headers = account()
    with database.SessionLocal() as db:
        db.merge(models.PersonalizationProfile(user_id=uid, preferences={'timezone': tz}, step=1, revision=1))
        if rewards: db.add(models.RewardsAccount(user_id=uid, joined_at=joined))
        if name:
            profile = db.query(models.UserProfile).filter_by(user_id=uid).first()
            if profile: profile.display_name = name
            else: db.add(models.UserProfile(user_id=uid, display_name=name))
        if minor: db.get(models.User, uid).is_minor = True
        db.commit()
    return uid, headers


def admin():
    uid, headers = person(rewards=False)
    with database.SessionLocal() as db:
        db.get(models.User, uid).role = models.UserRole.admin; db.commit()
    return uid, headers


def noon(d):
    return datetime.combine(d, datetime.min.time()) + timedelta(hours=12) - IST


def steps(uid, d, n, phone=True):
    with database.SessionLocal() as db:
        db.add(models.DailyWellness(user_id=uid, day=str(d), steps=n, water_ml=0, active_minutes=0, activity='', burn_kcal=0, device_fields=['steps'] if phone else []))
        db.commit()


def workout(uid, d, minutes, deleted=False):
    with database.SessionLocal() as db:
        s = models.WorkoutSession(user_id=uid, name='Workout', status='completed', details={}, recorded_minutes=minutes, active_seconds=minutes * 60,
                                  started_at=noon(d) - timedelta(minutes=minutes), completed_at=noon(d), running_since=None, is_deleted=deleted)
        db.add(s); db.commit(); return s.id


def run(uid, d, km, minutes, created=None, session_id=None):
    with database.SessionLocal() as db:
        db.add(models.Activity(user_id=uid, sport='run', name='Run', started_at=noon(d) - timedelta(hours=3), distance_m=km * 1000, moving_s=minutes * 60,
                               elapsed_s=minutes * 60, stats={}, route=[], created_at=created or noon(d), session_id=session_id))
        db.commit()


# ── The point rules ──────────────────────────────────────────────────────────────────────────────────────

def test_day_points_follow_the_published_caps():
    assert p.day_points({'steps': 999})[0] == 0
    assert p.day_points({'steps': 8400})[0] == 8
    assert p.day_points({'steps': 40000}) == (15, {'steps': 15, 'workouts': 0, 'km': 0})
    assert p.day_points({'workouts': 3})[0] == 10                         # 2 a day
    assert p.day_points({'km': 9.99})[0] == 9                             # whole kilometres
    assert p.day_points({'steps': 20000, 'workouts': 2, 'km': 25})[0] == 30   # 15 + 10 + 10, held at 30


def test_only_verified_movement_counts():
    uid, _ = person()
    d = date(2026, 12, 3)
    steps(uid, d, 9000, phone=False)                                     # typed by hand
    steps(uid, d + timedelta(days=1), 9000)                              # counted by the phone
    workout(uid, d, 8); workout(uid, d, 25); workout(uid, d, 30, deleted=True)
    sid = workout(uid, d + timedelta(days=1), 30)
    run(uid, d + timedelta(days=1), 4.6, 30, session_id=sid)             # the app's run inside that workout: minutes once
    run(uid, d - timedelta(days=5), 5, 30)                               # before joining
    with database.SessionLocal() as db:
        days = p.verified(db, {uid: JOINED}, 'Asia/Kolkata', d - timedelta(days=5), d + timedelta(days=1))[uid]
    assert days[d]['steps'] == 0 and days[d]['workouts'] == 1 and days[d]['minutes'] == 33     # 8 + 25 minutes; the 8 earns no point
    assert days[d + timedelta(days=1)] == {'steps': 9000, 'workouts': 1, 'km': 4.6, 'minutes': 30}
    assert (d - timedelta(days=5)) not in days


# ── Rewards ──────────────────────────────────────────────────────────────────────────────────────────────

def test_rewards_are_switched_off_by_default(monkeypatch):
    monkeypatch.delenv('FEATURE_REWARDS')
    _, headers = person()
    assert client.get(RW, headers=headers).status_code == 404


def test_finished_days_are_paid_once_topped_up_and_never_taken_back():
    uid, headers = person()
    steps(uid, TODAY - timedelta(days=1), 12000); workout(uid, TODAY - timedelta(days=1), 20)    # 12 + 5
    steps(uid, TODAY, 15000)                                                                      # today: not paid yet
    first = client.get(RW, headers=headers).json()
    assert first['joined'] and first['balance'] == 17
    assert first['today']['points'] == 15 and first['today']['steps'] == 15000
    assert [e['key'] for e in first['history']] == [f'day:{TODAY - timedelta(days=1)}']
    assert client.get(RW, headers=headers).json()['balance'] == 17                               # not paid twice
    run(uid, TODAY - timedelta(days=1), 3.2, 25, created=noon(TODAY))                             # a late sync
    assert client.get(RW, headers=headers).json()['balance'] == 20
    with database.SessionLocal() as db:
        db.query(models.WorkoutSession).filter_by(user_id=uid).update({'is_deleted': True}); db.commit()
    assert client.get(RW, headers=headers).json()['balance'] == 20                               # never taken back


def test_turning_rewards_off_and_on():
    uid, headers = person(rewards=False)
    steps(uid, TODAY - timedelta(days=1), 12000)
    view = client.get(RW, headers=headers).json()
    assert view['joined'] is False and view['today'] is None and view['balance'] == 0
    on = client.post(RW + '/join', headers=headers, json={'on': True}).json()
    assert on['joined'] and on['balance'] == 0                     # counting starts from now: yesterday is not paid
    off = client.post(RW + '/join', headers=headers, json={'on': False}).json()
    assert off['joined'] is False
    assert client.post(RW + '/join', headers=headers, json={'on': True, 'x': 1}).status_code == 422


def offer(headers, **extra):
    body = {'partner': 'Sample Sports', 'title': 'Water bottle', 'body': '20% off', 'category': 'gear', 'kind': 'reward', 'cost': 40, 'sample': True, **extra}
    r = client.post(RW + '/admin/offers', headers=headers, json=body)
    assert r.status_code == 201, r.text
    return r.json()['offer']


def give(uid, points):
    with database.SessionLocal() as db:
        db.add(models.PointsEntry(user_id=uid, key=f'day:test-{uuid.uuid4().hex[:8]}', kind='day', points=points)); db.commit()


def test_redeeming_a_sample_reward():
    _, boss = admin()
    o = offer(boss)
    uid, headers = person()
    assert client.post(f'{RW}/offers/{o["id"]}/redeem', headers=headers).status_code == 409        # not enough points
    give(uid, 50)
    view = client.get(RW, headers=headers).json()
    assert view['rewards'][0]['id'] == o['id'] or any(r['id'] == o['id'] for r in view['rewards'])
    got = client.post(f'{RW}/offers/{o["id"]}/redeem', headers=headers).json()
    assert got['code'].startswith('SAMPLE-') and got['sample'] and got['balance'] == 10
    assert client.post(f'{RW}/offers/{o["id"]}/redeem', headers=headers).status_code == 409        # once in 30 days
    view = client.get(RW, headers=headers).json()
    assert view['codes'][0]['code'] == got['code'] and view['history'][0]['points'] == -40


def test_real_codes_run_out_and_are_never_given_twice():
    _, boss = admin()
    o = offer(boss, sample=False, cost=10)
    r = client.post(f'{RW}/admin/offers/{o["id"]}/codes', headers=boss, json={'codes': ['AAA-111', 'AAA-111', ' BBB-222 ', 'x']})
    assert r.json()['added'] == 2 and r.json()['offer']['left'] == 2
    codes = []
    for _ in range(3):
        uid, headers = person(); give(uid, 10)
        res = client.post(f'{RW}/offers/{o["id"]}/redeem', headers=headers)
        codes.append(res.json().get('code') if res.status_code == 200 else res.status_code)
    assert sorted(codes[:2]) == ['AAA-111', 'BBB-222'] and codes[2] == 409


def test_only_administrators_manage_offers_and_links_must_be_https():
    _, headers = person()
    assert client.get(RW + '/admin', headers=headers).status_code == 403
    assert client.post(RW + '/admin/offers', headers=headers, json={'partner': 'X', 'title': 'Bad', 'cost': 10}).status_code in (403, 422)
    _, boss = admin()
    bad = client.post(RW + '/admin/offers', headers=boss, json={'partner': 'Fresh Foods', 'title': 'Healthy box', 'kind': 'link', 'url': 'http://example.com'})
    assert bad.status_code == 422
    assert client.post(RW + '/admin/offers', headers=boss, json={'partner': 'Fresh Foods', 'title': 'Healthy box', 'kind': 'link'}).status_code == 422
    link = offer(boss, kind='link', url='https://example.com/box', cost=None)
    assert link['cost'] is None and link['url'] == 'https://example.com/box'
    off = client.put(f'{RW}/admin/offers/{link["id"]}', headers=boss, json={'partner': 'Fresh Foods', 'title': 'Healthy box', 'kind': 'link', 'url': 'https://example.com/box', 'active': False})
    assert off.status_code == 200
    _, someone = person()
    assert all(x['id'] != link['id'] for x in client.get(RW, headers=someone).json()['links'])


def challenge(creator, community_id=None):
    with database.SessionLocal() as db:
        c = models.Challenge(creator_id=creator, community_id=community_id, title='December steps', metric='active_days', target=5,
                             starts_on='2026-12-01', ends_on='2026-12-20', timezone='Asia/Kolkata')
        db.add(c); db.commit(); return c.id


def test_sponsored_challenges_are_labelled_and_pay_their_bonus_once():
    uid, headers = person()
    cid = challenge(uid)
    _, boss = admin()
    assert client.put(f'{RW}/admin/challenges/{cid}', headers=headers, json={'name': 'Sample Sports'}).status_code == 403
    r = client.put(f'{RW}/admin/challenges/{cid}', headers=boss, json={'name': 'Sample Sports', 'url': 'https://example.com', 'prize': 'A water bottle', 'bonus_points': 100})
    assert r.json()['challenge']['sponsor'] == {'name': 'Sample Sports', 'url': 'https://example.com', 'prize': 'A water bottle', 'bonus_points': 100, 'label': 'Sponsored'}
    with database.SessionLocal() as db:
        c = db.get(models.Challenge, cid)
        assert challenge_router.view(db, c, uid)['sponsor']['label'] == 'Sponsored'
        assert rewards_router.award_challenge(db, uid, c) == 100
        assert rewards_router.award_challenge(db, uid, c) == 0; db.commit()
        other, _ = person(rewards=False)
        assert rewards_router.award_challenge(db, other, c) == 0      # rewards off: no points
    assert client.get(RW, headers=headers).json()['balance'] == 100
    cleared = client.put(f'{RW}/admin/challenges/{cid}', headers=boss, json={'name': None, 'prize': 'left over'})
    assert cleared.json()['challenge']['sponsor'] is None


def test_private_club_challenges_cannot_be_sponsored():
    uid, _ = person()
    with database.SessionLocal() as db:
        club = models.Community(slug=f'club-{uuid.uuid4().hex[:8]}', name='Private runners', rules='Be kind', owner_id=uid, visibility='private')
        db.add(club); db.commit(); club_id = club.id
    cid = challenge(uid, club_id)
    _, boss = admin()
    assert client.put(f'{RW}/admin/challenges/{cid}', headers=boss, json={'name': 'Sample Sports'}).status_code == 409


# ── Companies ────────────────────────────────────────────────────────────────────────────────────────────

def start(headers, name='Acme Pilot', teams=('Sales', 'Engineering')):
    r = client.post(WK, headers=headers, json={'name': name, 'teams': list(teams), 'timezone': 'Asia/Kolkata'})
    assert r.status_code == 201, r.text
    return r.json()


def test_switched_off_by_default(monkeypatch):
    monkeypatch.delenv('FEATURE_WORK')
    _, headers = person()
    assert client.get(WK, headers=headers).status_code == 404


def test_starting_a_pilot_and_joining_with_consent():
    _, boss = person(name='Priya')
    made = start(boss, teams=['Sales', 'sales', ' Engineering '])
    assert len(made['code']) == 11 and made['org']['plan'] == 'pilot' and made['org']['seats'] == 60
    assert made['org']['pilot_ends_on'] == str(TODAY + timedelta(days=30)) and made['me']['role'] == 'admin'
    assert [t['name'] for t in made['teams']] == ['Engineering', 'Sales']
    uid, headers = person(name='Ravi')
    seen = client.post(WK + '/preview', headers=headers, json={'code': made['code'].lower()}).json()
    assert seen['org']['name'] == 'Acme Pilot' and seen['min_group'] == 5
    team = seen['teams'][1]['id']
    assert client.post(WK + '/join', headers=headers, json={'code': made['code']}).status_code == 422                    # no consent
    assert client.post(WK + '/join', headers=headers, json={'code': made['code'], 'consent': False}).status_code == 422
    assert client.post(WK + '/join', headers=headers, json={'code': 'WRONG-CODE1', 'consent': True}).status_code == 404
    joined = client.post(WK + '/join', headers=headers, json={'code': made['code'], 'team_id': team, 'consent': True}).json()
    assert joined['org']['used'] == 2 and joined['me']['team_id'] == team and joined['me']['role'] == 'member'
    assert client.post(WK, headers=headers, json={'name': 'Second', 'teams': ['A']}).status_code == 409                  # one company at a time
    assert client.get(WK + '/admin', headers=headers).status_code == 403
    moved = client.put(WK + '/team', headers=headers, json={'team_id': seen['teams'][0]['id']}).json()
    assert moved['me']['team_id'] == seen['teams'][0]['id']
    left = client.delete(WK + '/membership', headers=headers).json()
    assert left['org'] is None


def test_minors_seats_and_new_codes():
    _, boss = person()
    made = start(boss)
    _, child = person(minor=True)
    assert client.post(WK + '/join', headers=child, json={'code': made['code'], 'consent': True}).status_code == 403
    with database.SessionLocal() as db:
        db.query(models.Organisation).filter_by(id=made['org']['id']).update({'seats': 1}); db.commit()
    _, headers = person()
    assert client.post(WK + '/join', headers=headers, json={'code': made['code'], 'consent': True}).status_code == 409
    fresh = client.post(WK + '/admin/code', headers=boss).json()['code']
    assert client.post(WK + '/preview', headers=headers, json={'code': made['code']}).status_code == 404     # the old code stops working
    assert client.post(WK + '/preview', headers=headers, json={'code': fresh}).status_code == 200


def test_admins_manage_teams_people_and_hand_over():
    _, boss = person(name='Priya')
    made = start(boss)
    uid, headers = person(name='Ravi')
    client.post(WK + '/join', headers=headers, json={'code': made['code'], 'consent': True})
    assert client.delete(WK + '/membership', headers=boss).status_code == 409             # the only admin, with others in
    view = client.post(WK + '/admin/teams', headers=boss, json={'name': 'Support'}).json()
    assert [t['name'] for t in view['teams']] == ['Engineering', 'Sales', 'Support']
    assert client.post(WK + '/admin/teams', headers=boss, json={'name': 'support'}).status_code == 409
    sales = next(t for t in view['teams'] if t['name'] == 'Sales')['id']
    client.put(WK + '/team', headers=headers, json={'team_id': sales})
    view = client.delete(f'{WK}/admin/teams/{sales}', headers=boss).json()
    ravi = next(x for x in view['people'] if x['name'] == 'Ravi')
    assert ravi['team'] is None and set(ravi) == {'id', 'name', 'team', 'team_id', 'role', 'joined_on', 'me'}
    view = client.put(f'{WK}/admin/people/{uid}', headers=boss, json={'role': 'admin'}).json()
    assert next(x for x in view['people'] if x['name'] == 'Ravi')['role'] == 'admin'
    assert client.delete(WK + '/membership', headers=boss).json()['org'] is None          # now someone else runs it
    me = [x for x in client.get(WK + '/admin', headers=headers).json()['people'] if x['me']][0]
    assert client.put(f'{WK}/admin/people/{me["id"]}', headers=headers, json={'role': 'member'}).status_code == 409
    assert client.delete(f'{WK}/admin/people/{me["id"]}', headers=headers).status_code == 409
    assert client.delete(WK + '/admin', headers=headers).json()['org'] is None


def test_team_challenges_compare_averages_and_hide_small_teams():
    _, boss = person(name='Boss')
    made = start(boss, teams=['Big', 'Small'])
    big, small = sorted(made['teams'], key=lambda t: t['name'])
    members = []
    for i in range(7):
        uid, headers = person(name=f'P{i}')
        team = big['id'] if i < 5 else small['id']
        client.post(WK + '/join', headers=headers, json={'code': made['code'], 'team_id': team, 'consent': True})
        workout(uid, TODAY - timedelta(days=1), 20 + i)
        members.append((uid, headers))
    r = client.post(WK + '/admin/challenges', headers=boss, json={'title': 'Move more', 'metric': 'active_minutes', 'starts_on': str(TODAY - timedelta(days=3)), 'ends_on': str(TODAY + timedelta(days=10))})
    assert r.status_code == 200, r.text
    c = r.json()['challenges'][0]
    assert c['hidden_teams'] == 1 and len(c['standings']) == 1
    assert c['standings'][0] == {'team_id': big['id'], 'people': 5, 'average': 20, 'rank': 1, 'team': 'Big', 'mine': False}   # (20+21+22+23+24)/5 = 22, to 5 minutes
    mine = client.get(WK, headers=members[0][1]).json()['challenges'][0]
    assert mine['mine'] == 20 and mine['standings'][0]['mine'] is True
    assert client.post(WK + '/admin/challenges', headers=boss, json={'title': 'Too long', 'metric': 'steps', 'starts_on': str(TODAY), 'ends_on': str(TODAY + timedelta(days=70))}).status_code == 422
    cancelled = client.delete(f'{WK}/admin/challenges/{c["id"]}', headers=boss).json()
    assert cancelled['challenges'] == []


def test_group_figures_need_five_people():
    one = {TODAY: {'steps': 8000, 'workouts': 1, 'km': 0, 'minutes': 30}}
    assert p.group_figures({i: one for i in range(4)}, TODAY, TODAY) is None
    f = p.group_figures({i: one for i in range(5)}, TODAY, TODAY)
    assert f == {'people': 5, 'active_people': 5, 'active_minutes': 30, 'workouts': 1.0, 'steps': 8000, 'days': 1}
    mixed = {**{i: one for i in range(4)}, 9: {TODAY: {'steps': 0, 'workouts': 0, 'km': 0, 'minutes': 0}}}
    g = p.group_figures(mixed, TODAY, TODAY)
    assert g['steps'] is None and g['active_people'] is None          # only 4 phones, only 4 active
    rows, hidden = p.standings('workouts', {'a': {i: one for i in range(5)}, 'b': {i: one for i in range(5, 10)}, 'c': {1: one}}, TODAY, TODAY)
    assert [r['rank'] for r in rows] == [1, 1] and hidden == 1            # ties share a rank


def test_export_has_rewards_and_company():
    uid, headers = person(name='Asha')
    give(uid, 25)
    made = start(headers)
    data = client.get('/api/v1/users/export', headers=headers).json()
    assert data['rewards']['account']['user_id'] == uid and data['rewards']['points'][0]['points'] == 25
    assert data['work']['company'] == 'Acme Pilot' and data['work']['role'] == 'admin' and made['org']['id'] == data['work']['org_id']


def test_gateway_routes():
    web = browser(); signed_up(web)
    assert web.get('/api/rewards').status_code in (200, 404)        # flag from the environment
    assert post(web, '/api/rewards/join', {'on': True}, origin='https://evil.example').status_code == 403
    assert web.get('/api/rewards/nothing').status_code == 404
    assert web.get('/api/work').status_code in (200, 404)
    assert post(web, '/api/work/join', {'code': 'ABCDE-FGHJK', 'consent': True}, origin='https://evil.example').status_code == 403
    assert web.delete('/api/work/admin/people/not-an-id', headers={'Origin': 'http://localhost'}).status_code == 404
    r = web.get('/api/work')
    assert r.headers.get('Cache-Control') == 'no-store' or r.status_code == 404


def test_pilot_benchmark_agrees_everywhere(monkeypatch):
    monkeypatch.setenv('FEATURE_WORK', 'true')
    result = work_pilot_bench.run()
    assert result['points'] == {'checked': 600, 'agree': 600, 'pct': 100.0, 'misses': []}
    assert result['standings'] == {'checked': 2, 'agree': 2} and result['figures']['agree'] == result['figures']['checked'] == 20
    assert all(result['privacy'].values()) and result['settle_once'] and result['all_agree']
