"""Phase 13: the Wear OS watch (routers/watch.py). Linking with a short code typed on the web, the watch key that can do nothing
else, today's summary for the tile, saving a workout once with its heart rate and reps, how its calories are worked out,
unlinking, and the data export."""
import uuid
from datetime import datetime, timedelta, timezone

import pytest

import database
import models
from services import watch_calories as wc
from routers.watch import thin
from tests.client import client
from tests.test_adventure import account, init

W = '/api/v1/watch'


def linked(h, label='Pixel Watch 3'):
    started = client.post(f'{W}/start', json={'label': label}).json()
    assert client.post(f'{W}/approve', headers=h, json={'code': started['user_code']}).status_code == 200
    got = client.post(f'{W}/claim', json={'device_code': started['device_code']}).json()
    assert got['status'] == 'linked'
    return {'Authorization': f"Bearer {got['key']}"}, got['device_id']


def workout(**extra):
    body = {'id': str(uuid.uuid4()), 'kind': 'strength', 'started_at': (datetime.now(timezone.utc) - timedelta(minutes=40)).isoformat(),
            'seconds': 1800, 'reps': 96, 'hr': [[s, 110 + (s // 60) % 30] for s in range(0, 1800, 5)]}
    body.update(extra)
    return body


def test_a_watch_links_with_a_short_code_typed_on_the_web_and_the_key_is_not_a_sign_in():
    uid, h = account(); init(h)
    started = client.post(f'{W}/start', json={'label': 'Galaxy Watch'}).json()
    code = started['user_code']
    assert len(code) == 9 and code[4] == '-' and not set(code.replace('-', '')) & set('AEIOU01L')
    assert client.post(f'{W}/claim', json={'device_code': started['device_code']}).json() == {'status': 'pending'}
    assert client.post(f'{W}/approve', json={'code': code}).status_code in (401, 403)                       # must be signed in
    typed = code.lower().replace('-', ' ')                                                                 # typed loosely still works
    approved = client.post(f'{W}/approve', headers=h, json={'code': typed})
    assert approved.status_code == 200 and approved.json()['label'] == 'Galaxy Watch'
    got = client.post(f'{W}/claim', json={'device_code': started['device_code']}).json()
    assert got['status'] == 'linked' and got['key'].startswith('tcw_')
    assert client.post(f'{W}/claim', json={'device_code': started['device_code']}).status_code == 400      # collected once
    key = {'Authorization': f"Bearer {got['key']}"}
    assert client.get('/api/v1/users/profile', headers=key).status_code == 401                             # not a sign-in token
    assert client.get(f'{W}/status', headers=key).status_code == 401
    assert client.get(f'{W}/today', headers=h).status_code == 401                                          # a sign-in can't act as the watch
    assert client.get(f'{W}/today', headers=key).status_code == 200
    with database.SessionLocal() as db:
        device = db.query(models.WatchDevice).filter_by(user_id=uid).one()
        assert got['key'] not in (device.key_hash, device.label)
        assert not db.query(models.WatchPairing).filter_by(device_code_hash=started['device_code']).first()  # only hashes kept


def test_a_wrong_or_expired_code_does_not_link_and_someone_else_cant_take_an_approved_code():
    uid, h = account(); init(h)
    _, other = account(); init(other)
    assert client.post(f'{W}/approve', headers=h, json={'code': 'BCDF-GHJK'}).status_code == 400
    started = client.post(f'{W}/start', json={}).json()
    assert client.post(f'{W}/approve', headers=h, json={'code': started['user_code']}).status_code == 200
    assert client.post(f'{W}/approve', headers=other, json={'code': started['user_code']}).status_code == 400
    late = client.post(f'{W}/start', json={}).json()
    with database.SessionLocal() as db:
        db.query(models.WatchPairing).filter_by(user_code=late['user_code'].replace('-', '')).one().expires_at = datetime(2020, 1, 1); db.commit()
    assert client.post(f'{W}/approve', headers=h, json={'code': late['user_code']}).status_code == 400
    assert client.post(f'{W}/claim', json={'device_code': late['device_code']}).status_code == 400


def test_unlinking_stops_the_key_and_a_fourth_watch_replaces_the_oldest():
    uid, h = account(); init(h)
    keys = []
    for i in range(4):
        keys.append(linked(h, f'Watch {i}'))
        with database.SessionLocal() as db:                        # linked a minute apart, so "oldest" is clear
            db.get(models.WatchDevice, keys[-1][1]).created_at = datetime(2026, 1, 1, 12, i); db.commit()
    assert client.get(f'{W}/today', headers=keys[0][0]).status_code == 401                                # the oldest made room
    watches = client.get(f'{W}/status', headers=h).json()['watches']
    assert [w['label'] for w in watches] == ['Watch 3', 'Watch 2', 'Watch 1']
    assert client.delete(f'{W}/devices/{keys[3][1]}', headers=h).status_code == 200
    assert client.get(f'{W}/today', headers=keys[3][0]).status_code == 401
    _, other = account(); init(other)
    assert client.delete(f'{W}/devices/{keys[2][1]}', headers=other).status_code == 404                     # not theirs


def test_today_has_calories_eaten_left_and_burned_for_the_tile():
    uid, h = account(); init(h)
    key, _ = linked(h)
    before = client.get(f'{W}/today', headers=key).json()
    assert before['kcal_eaten'] == 0 and before['meals'] == 0 and before['kcal_burned'] == 0
    assert before['kcal_target'] is None or before['kcal_left'] == before['kcal_target']
    with database.SessionLocal() as db:
        db.get(models.User, uid).date_of_birth = datetime(1996, 1, 1); db.commit()
    assert client.get(f'{W}/today', headers=key).json()['max_hr'] == 186          # Tanaka: 208 - 0.7 x 30.9 years
    assert client.post(f'{W}/workouts', headers=key, json=workout(kcal=210)).status_code == 201
    after = client.get(f'{W}/today', headers=key).json()
    assert after['kcal_burned'] == 210 and after['active_min'] >= 30


def test_a_workout_is_saved_once_with_its_heart_rate_and_counts_as_a_workout():
    uid, h = account(); init(h)
    key, device = linked(h)
    body = workout()
    first = client.post(f'{W}/workouts', headers=key, json=body)
    assert first.status_code == 201 and first.json()['saved']
    saved = first.json()['workout']
    assert saved['reps'] == 96 and saved['name'] == 'Strength' and len(saved['hr']) == 360
    assert saved['avg_hr'] == round(sum(p[1] for p in body['hr']) / len(body['hr']))
    assert saved['max_hr'] == 139
    again = client.post(f'{W}/workouts', headers=key, json=body)
    assert again.status_code == 201 and not again.json()['saved']                                           # a retry: one copy
    with database.SessionLocal() as db:
        entry = db.get(models.WorkoutEntry, body['id'])
        assert entry.source == 'Watch' and entry.minutes == 30 and entry.reps == 96
        assert db.query(models.WatchWorkout).filter_by(user_id=uid).count() == 1
    status = client.get(f'{W}/status', headers=h).json()
    assert status['workouts'][0]['id'] == body['id'] and status['watches'][0]['last_seen_at']
    records = client.get('/api/v1/users/export', headers=h).json()['account_records']
    assert len(records['watch_workouts']) == 1 and 'key_hash' not in records['watch_devices'][0]


def test_bad_workouts_are_refused():
    _, h = account(); init(h)
    key, _ = linked(h)
    assert client.post(f'{W}/workouts', headers=key, json=workout(seconds=20)).status_code == 422
    assert client.post(f'{W}/workouts', headers=key, json=workout(kind='dance')).status_code == 422
    assert client.post(f'{W}/workouts', headers=key, json=workout(hr=[[10, 400]])).status_code == 422
    old = (datetime.now(timezone.utc) - timedelta(days=9)).isoformat()
    assert client.post(f'{W}/workouts', headers=key, json=workout(started_at=old)).status_code == 422
    assert client.post(f'{W}/workouts', headers=h, json=workout()).status_code == 401


def test_the_watch_sees_texts_in_its_language():
    _, h = account(); init(h)
    key, _ = linked(h)
    got = client.post(f'{W}/workouts', headers={**key, 'Accept-Language': 'hi-IN'}, json=workout(kind='run')).json()
    assert got['workout']['name'] == 'दौड़'
    gone = client.get(f'{W}/today', headers={'Authorization': 'Bearer tcw_nope', 'Accept-Language': 'es'})
    assert gone.status_code == 401 and gone.json()['detail'].startswith('Este reloj ya no está vinculado')


# ── Calories ────────────────────────────────────────────────────────────────

def test_calories_use_the_watch_first_then_heart_rate_then_mets():
    assert wc.workout_kcal('run', 1800, 330, 150, 70, 30, 'male') == (330, 'watch')
    # Keytel 2005, a 30-year-old 70 kg man at 150 bpm: (-55.0969 + 94.635 + 13.916 + 6.051) / 4.184 = 14.22 kcal a minute.
    kcal, source = wc.workout_kcal('run', 1800, None, 150, 70, 30, 'male')
    assert source == 'heart_rate' and kcal == pytest.approx(14.22 * 30, abs=1)
    kcal, source = wc.workout_kcal('run', 1800, None, 150, 60, 30, 'female')
    assert source == 'heart_rate' and kcal == pytest.approx((-20.4022 + 0.4472 * 150 - 0.1263 * 60 + 0.074 * 30) / 4.184 * 30, abs=1)
    assert wc.workout_kcal('run', 1800, 9000, None, 70, None, None) == (pytest.approx(8.3 * 70 * 0.5), 'estimate')   # unbelievable watch value
    assert wc.workout_kcal('yoga', 3600, None, 80, 70, 30, 'male') == (pytest.approx(2.5 * 70), 'estimate')          # 80 bpm: outside Keytel
    assert wc.workout_kcal('walk', 3600, None, 120, None, None, 'prefer_not') == (pytest.approx(3.5 * 70), 'estimate')


def test_long_heart_rate_records_are_thinned_but_keep_the_peak():
    samples = [[s, 100 + (40 if s == 1234 else 0)] for s in range(0, 4000)]
    kept = thin(samples)
    assert len(kept) == 360 and kept == sorted(kept) and [1234, 140] in kept


def test_the_gateway_only_passes_the_signed_in_linking_routes():
    assert client.get('/api/watch/status').status_code in (401, 403)                         # needs the web sign-in
    assert client.post('/api/watch/approve', json={'code': 'BCDF-GHJK'}).status_code in (401, 403)
    assert client.get('/api/watch/today').status_code == 404                                 # the watch's own routes aren't here
    assert client.post('/api/watch/workouts', json={}).status_code == 404
    assert client.post('/api/watch/start', json={}).status_code == 404
