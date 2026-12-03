"""Phase 12, GPS outdoors: the route builder, the heatmap, running plans that adapt to what you run, live location links for a
trusted contact, and the summary after an activity."""
import math
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

import database
import models
from services import activity_summary, run_plans as rp
from tests.client import client
from tests.test_activities_helpers import LAT0, LON0, fixes_for
from tests.test_adventure import account, init

O = '/api/v1/outdoors'
A = '/api/v1/activities'


def east(metres):
    return [LAT0, LON0 + metres / (111195 * math.cos(math.radians(LAT0)))]


def run(h, seconds=1500, speed=10 / 3, minutes_ago=60, sport='run'):
    started = (datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)).isoformat()
    got = client.post(A, headers=h, json={'sport': sport, 'started_at': started, 'fixes': fixes_for([(seconds, speed)])})
    assert got.status_code == 201, got.text
    return got.json()['activity']


# ── Routes ──────────────────────────────────────────────────────────────────

def test_a_drawn_route_is_measured_on_the_server_and_private_to_its_owner():
    _, h = account(); init(h)
    _, other = account(); init(other)
    made = client.post(f'{O}/routes', headers=h, json={'name': 'River loop', 'points': [[LAT0, LON0], east(1000), east(2500)]})
    assert made.status_code == 201, made.text
    route = made.json()['route']
    assert route['distance_m'] == pytest.approx(2500, rel=0.003)
    looped = client.post(f'{O}/routes', headers=h, json={'name': 'Square', 'loop': True,
                                                         'points': [[LAT0, LON0], east(1000), [LAT0 + 1000 / 111195, LON0]]}).json()['route']
    assert looped['loop'] and looped['distance_m'] == pytest.approx(1000 + 1000 * math.sqrt(2) + 1000, rel=0.01)
    listed = client.get(f'{O}/routes', headers=h).json()['routes']
    assert {r['name'] for r in listed} == {'River loop', 'Square'} and 'points' not in listed[0]
    assert client.get(f'{O}/routes/{route["id"]}', headers=other).status_code == 404
    assert client.delete(f'{O}/routes/{route["id"]}', headers=other).status_code == 404
    assert client.get(f'{O}/routes', headers=other).json()['routes'] == []
    assert client.post(f'{O}/routes', headers=h, json={'name': 'Bad', 'points': [[95, 0], [0, 0]]}).status_code == 422
    assert client.post(f'{O}/routes', headers=h, json={'name': 'One', 'points': [[LAT0, LON0]]}).status_code == 422
    assert client.delete(f'{O}/routes/{route["id"]}', headers=h).status_code == 204
    assert client.get(f'{O}/routes/{route["id"]}', headers=h).status_code == 404


def test_an_activity_can_be_kept_as_a_route_to_follow_again():
    _, h = account(); init(h)
    _, other = account(); init(other)
    a = run(h, seconds=600)
    kept = client.post(f'{O}/routes', headers=h, json={'name': 'Again', 'from_activity': a['id']})
    assert kept.status_code == 201, kept.text
    assert kept.json()['route']['distance_m'] == pytest.approx(a['distance_m'], rel=0.05)
    assert client.post(f'{O}/routes', headers=other, json={'name': 'Theirs', 'from_activity': a['id']}).status_code == 404


def test_the_heatmap_has_only_your_own_routes():
    _, h = account(); init(h)
    _, other = account(); init(other)
    run(h, seconds=400); run(h, seconds=300, sport='walk', speed=1.4); run(other, seconds=400)
    mine = client.get(f'{O}/heatmap', headers=h).json()
    assert mine['activities'] == 2 and all(len(line['points']) >= 2 for line in mine['lines'])
    assert client.get(f'{O}/heatmap?sport=walk', headers=h).json()['activities'] == 1


# ── Running plans ───────────────────────────────────────────────────────────

def test_plans_have_sensible_weeks_and_paces_for_every_goal():
    for goal, (metres, weeks, _, peak) in rp.GOALS.items():
        for days in (3, 4, 5):
            plan = SimpleNamespace(goal=goal, level='regular', days=days, weeks=weeks, start_date=datetime(2026, 1, 5).date(),
                                   state={'p5': 330})
            runs = rp.schedule(plan, datetime(2026, 1, 1).date())
            assert len(runs) == weeks * days
            assert runs[-1]['type'] == 'race' and runs[-1]['steps'][0]['distance_m'] == metres
            longs = [r['metres'] for r in runs if r['type'] == 'long']
            assert max(longs) <= peak * 1000 * 1.05 and longs[0] < max(longs)
            assert {r['type'] for r in runs} >= {'easy', 'long', 'intervals', 'tempo', 'race'}
    p = 330
    assert rp.pace_for(p, 'interval') < p < rp.pace_for(p, 'tempo') < rp.pace_for(p, 'easy') < rp.pace_for(p, 'long')
    assert rp.goal_pace(p, '5k') == pytest.approx(p, abs=1) and rp.goal_pace(p, 'marathon') > rp.goal_pace(p, 'half') > rp.goal_pace(p, '10k') > p
    # Riegel: a 25:00 5 km predicts about 52:00 for 10 km and about 3:59 for the marathon.
    assert rp.riegel(1500, 5000, 10000) == pytest.approx(3127, abs=5)
    assert rp.riegel(1500, 5000, 42195) / 3600 == pytest.approx(3.99, abs=0.03)


def test_new_runners_start_with_run_walk_and_can_not_jump_to_a_marathon():
    _, h = account(); init(h)
    plan = client.post(f'{O}/plan', headers=h, json={'goal': '5k', 'level': 'new', 'days': 3}).json()['plan']
    first = plan['runs'][0]
    assert first['type'] == 'runwalk' and any(s['kind'] == 'walk' for s in first['steps'])
    assert plan['paces']['easy'] == round(rp.DEFAULT_5K_PACE['new'] * rp.ZONES['easy']) and plan['p5_source'] == 'default'
    assert client.post(f'{O}/plan', headers=h, json={'goal': 'marathon', 'level': 'new'}).status_code == 422


@pytest.mark.parametrize('goal', ['5k', '10k', 'half', 'marathon'])
def test_the_long_run_stays_the_biggest_session_of_each_week(goal):
    weeks = rp.GOALS[goal][1]
    for week in range(1, weeks + 1):
        runs = rp.week_plan(goal, 'run', 3, week, weeks)
        long = [r for r in runs if r['type'] == 'long']
        if not long:
            continue                                             # taper weeks end in the race
        long_m = long[0]['steps'][0]['distance_m']
        for r in runs:
            if r['type'] == 'intervals':
                hard = [s['distance_m'] for s in r['steps'] if s['kind'] == 'run']
                assert sum(hard) <= 0.6 * long_m or len(hard) == 3, (goal, week, hard, long_m)


def test_a_5k_loop_that_gps_measures_a_little_short_still_predicts_a_5k():
    efforts = [{'distance_m': 400, 'seconds': 110}, {'distance_m': 1000, 'seconds': 290}, {'distance_m': 1609.344, 'seconds': 470}]
    short = SimpleNamespace(stats={'best_efforts': efforts}, distance_m=4989, moving_s=1495)
    assert rp.predicted_5k(short) == pytest.approx(1495 * (5000 / 4989) ** 1.06)
    assert rp.predicted_5k(SimpleNamespace(stats={'best_efforts': efforts}, distance_m=2500, moving_s=750)) is None


def test_a_plan_uses_your_recent_gps_5k_and_one_plan_is_active_at_a_time():
    _, h = account(); init(h)
    run(h, seconds=1500)                                       # 5 km in 25:00
    first = client.post(f'{O}/plan', headers=h, json={'goal': '10k', 'days': 4}).json()['plan']
    assert first['p5_source'] == 'gps' and first['paces']['easy'] == pytest.approx(300 * 1.25, rel=0.04)
    assert first['predicted_s'] == pytest.approx(3127, rel=0.04)
    typed = client.post(f'{O}/plan', headers=h, json={'goal': 'half', 'recent_5k_s': 1800}).json()['plan']
    assert typed['p5_source'] == 'typed' and typed['paces']['tempo'] == round(360 * 1.08)
    got = client.get(f'{O}/plan', headers=h).json()['plan']
    assert got['id'] == typed['id']
    assert client.delete(f'{O}/plan/{typed["id"]}', headers=h).status_code == 204
    assert client.get(f'{O}/plan', headers=h).json()['plan'] is None


def _plan_this_week(h, **body):
    plan = client.post(f'{O}/plan', headers=h, json={'goal': '5k', 'days': 3, 'start': 'this_week', 'recent_5k_s': 1800, **body}).json()['plan']
    return plan


def test_a_run_counts_for_the_plan_and_a_faster_5k_makes_the_paces_faster_by_at_most_3_percent():
    _, h = account(); init(h)
    plan = _plan_this_week(h)
    a = run(h, seconds=1440, speed=5000 / 1440)               # 5 km in 24:00: much faster than the plan's 30:00
    key = plan['runs'][0]['key']
    got = client.post(f'{O}/plan/{plan["id"]}/runs/{key}', headers=h, json={'activity_id': a['id'], 'effort': 2})
    assert got.status_code == 200, got.text
    body = got.json()
    assert body['result']['completed'] > 0.9 and body['result']['verdict'] == 'fast'
    assert [c['why'] for c in body['changes']] == ['faster']
    assert body['plan']['paces']['tempo'] == pytest.approx(360 * 0.97 * 1.08, abs=1)
    assert next(r for r in body['plan']['runs'] if r['key'] == key)['status'] == 'done'
    # The same activity can't count twice, and someone else's activity can't count at all.
    assert client.post(f'{O}/plan/{plan["id"]}/runs/{plan["runs"][1]["key"]}', headers=h, json={'activity_id': a['id']}).status_code == 409
    _, other = account(); init(other)
    theirs = run(other, seconds=600)
    assert client.post(f'{O}/plan/{plan["id"]}/runs/{key}', headers=h, json={'activity_id': theirs['id']}).status_code == 404
    assert client.post(f'{O}/plan/{plan["id"]}/runs/{key}', headers=other, json={'activity_id': theirs['id']}).status_code == 404
    # The activity's summary says which planned run it was.
    summary = client.get(f'{A}/{a["id"]}', headers=h).json()['activity']['summary']
    assert summary[0]['kind'] == 'plan' and summary[0]['verdict'] == 'fast'


def test_two_hard_runs_in_a_row_ease_the_paces_and_the_next_week():
    _, h = account(); init(h)
    plan = _plan_this_week(h)
    keys = [r['key'] for r in plan['runs'][:2]]
    for key in keys:
        a = run(h, seconds=900, speed=10 / 3)
        body = client.post(f'{O}/plan/{plan["id"]}/runs/{key}', headers=h, json={'activity_id': a['id'], 'effort': 4}).json()
    assert [c['why'] for c in body['changes']] == ['hard']
    assert body['plan']['paces']['tempo'] == pytest.approx(360 * 1.03 * 1.08, abs=1)
    with database.SessionLocal() as db:
        state = db.get(models.RunPlan, plan['id']).state
    assert state['week_scale'] == {'2': 0.85}


def test_missed_runs_lighten_the_next_week_once():
    uid, h = account(); init(h)
    plan = _plan_this_week(h)
    with database.SessionLocal() as db:
        row = db.get(models.RunPlan, plan['id']); row.start_date = row.start_date - timedelta(days=7); db.commit()
    first = client.get(f'{O}/plan', headers=h).json()['plan']
    again = client.get(f'{O}/plan', headers=h).json()['plan']
    assert [c['why'] for c in first['changes']] == ['missed'] and len(again['changes']) == 1
    assert sum(r['status'] == 'missed' for r in first['runs']) >= 2


# ── Live location ───────────────────────────────────────────────────────────

def test_a_live_link_shows_the_trail_to_anyone_with_it_until_it_ends():
    uid, h = account(); init(h)
    _, other = account(); init(other)
    started = client.post(f'{O}/live', headers=h, json={'sport': 'run', 'name': 'Asha'})
    assert started.status_code == 201, started.text
    share, token = started.json()['id'], started.json()['token']
    assert len(token) >= 30
    view = client.get(f'{O}/live/view/{token}')                       # no sign-in
    assert view.status_code == 200 and view.json()['status'] == 'waiting' and view.json()['name'] == 'Asha'
    for i in range(3):
        assert client.post(f'{O}/live/{share}/point', headers=h, json={'lat': LAT0, 'lon': LON0 + i / 1000, 'distance_m': 100 * i, 'elapsed_s': 30 * i}).status_code == 200
    seen = client.get(f'{O}/live/view/{token}').json()
    assert seen['status'] == 'live' and len(seen['trail']) == 3 and seen['progress']['distance_m'] == 200
    assert client.post(f'{O}/live/{share}/point', headers=other, json={'lat': 0, 'lon': 0}).status_code == 404
    assert client.get(f'{O}/live/view/{"x" * 32}').status_code == 404
    with database.SessionLocal() as db:
        row = db.get(models.LiveShare, share)
        assert token not in (row.token_hash, row.name)
    assert client.post(f'{O}/live/{share}/end', headers=h).status_code == 200
    assert client.get(f'{O}/live/view/{token}').json()['status'] == 'finished'
    assert client.post(f'{O}/live/{share}/point', headers=h, json={'lat': LAT0, 'lon': LON0}).status_code == 410
    with database.SessionLocal() as db:
        db.get(models.LiveShare, share).expires_at = datetime(2020, 1, 1); db.commit()
    assert client.get(f'{O}/live/view/{token}').status_code == 404


def test_stopping_a_live_link_deletes_it_and_a_new_one_ends_the_old():
    _, h = account(); init(h)
    one = client.post(f'{O}/live', headers=h, json={'name': 'Ravi'}).json()
    two = client.post(f'{O}/live', headers=h, json={'name': 'Ravi'}).json()
    assert client.get(f'{O}/live/view/{one["token"]}').json()['status'] == 'finished'
    assert client.delete(f'{O}/live/{two["id"]}', headers=h).status_code == 204
    assert client.get(f'{O}/live/view/{two["token"]}').status_code == 404


def test_the_live_link_through_the_web_gateway_needs_no_sign_in():
    _, h = account(); init(h)
    token = client.post(f'{O}/live', headers=h, json={'name': 'Mia'}).json()['token']
    got = client.get(f'/api/live/{token}')
    assert got.status_code == 200 and got.json()['name'] == 'Mia'
    assert got.headers['Cache-Control'] == 'no-store' and got.headers['Referrer-Policy'] == 'no-referrer'
    assert client.get('/api/live/not!a+token').status_code == 404
    assert client.get('/api/outdoors/heatmap').status_code in (401, 403)


def test_a_live_trail_keeps_only_the_latest_240_points():
    _, h = account(); init(h)
    share = client.post(f'{O}/live', headers=h, json={'name': 'Lee'}).json()
    with database.SessionLocal() as db:
        db.get(models.LiveShare, share['id']).trail = [[LAT0, LON0, i] for i in range(240)]; db.commit()
    assert client.post(f'{O}/live/{share["id"]}/point', headers=h, json={'lat': LAT0 + 0.001, 'lon': LON0}).status_code == 200
    trail = client.get(f'{O}/live/view/{share["token"]}').json()['trail']
    assert len(trail) == 240 and trail[-1][0] == round(LAT0 + 0.001, 6)


def test_the_export_has_routes_plans_and_live_links_but_never_the_link_secret():
    _, h = account(); init(h)
    assert client.post(f'{O}/routes', headers=h, json={'name': 'Park loop', 'points': [east(0), east(800)]}).status_code == 201
    assert client.post(f'{O}/plan', headers=h, json={'goal': '5k', 'level': 'new', 'days': 3}).status_code == 201
    token = client.post(f'{O}/live', headers=h, json={'name': 'Kai'}).json()['token']
    records = client.get('/api/v1/users/export', headers=h).json()['account_records']
    assert records['saved_routes'][0]['name'] == 'Park loop' and len(records['run_plans']) == 1
    assert len(records['live_shares']) == 1 and 'token_hash' not in records['live_shares'][0]
    assert token not in str(records)


# ── Summary ─────────────────────────────────────────────────────────────────

def _split(km, pace):
    return {'km': km, 'distance_m': 1000, 'moving_s': pace, 'pace_s_per_km': pace}


def test_the_summary_notices_a_strong_finish_a_usual_pace_and_a_first_activity():
    now = datetime(2026, 12, 1, 7)
    row = SimpleNamespace(sport='run', distance_m=5000, moving_s=1500, elevation_gain_m=60, started_at=now,
                          stats={'splits': [_split(1, 310), _split(2, 305), _split(3, 300), _split(4, 292), _split(5, 290)], 'records_set': ['5 km']})
    earlier = [SimpleNamespace(distance_m=5000, moving_s=1600 + 10 * i, started_at=now - timedelta(days=3 + i)) for i in range(4)]
    kinds = [n['kind'] for n in activity_summary.notes(row, earlier)]
    assert kinds[:3] == ['faster_than_usual', 'negative_split', 'fastest_km'] and 'climb' in kinds
    notes = {n['kind']: n for n in activity_summary.notes(row, earlier)}
    assert notes['faster_than_usual']['seconds'] == pytest.approx(25, abs=2) and notes['fastest_km']['km'] == 5
    assert 'longest_this_month' not in notes
    first = activity_summary.notes(SimpleNamespace(sport='walk', distance_m=900, moving_s=700, elevation_gain_m=0, started_at=now, stats={}), [])
    assert [n['kind'] for n in first] == ['first']
    fade = SimpleNamespace(sport='run', distance_m=4000, moving_s=1300, elevation_gain_m=0, started_at=now,
                           stats={'splits': [_split(1, 300), _split(2, 305), _split(3, 340), _split(4, 355)]})
    assert any(n['kind'] == 'positive_split' and n['seconds'] >= 40 for n in activity_summary.notes(fade, earlier))


def test_only_the_owner_sees_the_summary():
    _, h = account(); init(h)
    a = run(h, seconds=600)
    mine = client.get(f'{A}/{a["id"]}', headers=h).json()['activity']
    assert [n['kind'] for n in mine['summary']] == ['first']
