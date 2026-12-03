"""Phase 11: Health Connect sync (routers/health_sync.py). Linking a phone with a one-time code, the sync key that can do
nothing else, phone values that never overwrite what the person typed, repeat syncs that store one copy, export of meals and
workouts to write back, unlinking, and the data export."""
import uuid
from datetime import date, datetime, timedelta, timezone

import database
import models
from tests.client import client
from tests.test_adventure import account, init


def linked(h, label='Pixel 8'):
    code = client.post('/api/v1/health-sync/link', headers=h).json()['code']
    got = client.post('/api/v1/health-sync/pair', json={'code': code, 'label': label})
    assert got.status_code == 200, got.get_json()
    return {'Authorization': f"Bearer {got.json()['key']}"}, got.json()['device_id']


def today():
    return datetime.now(timezone.utc).date()


def test_a_link_code_works_once_and_the_sync_key_is_not_a_sign_in():
    uid, h = account(); init(h)
    code = client.post('/api/v1/health-sync/link', headers=h).json()
    assert code['app_link'].startswith('intent://health-sync?code=') and 'package=app.trackcal' in code['app_link']
    first = client.post('/api/v1/health-sync/pair', json={'code': code['code'], 'label': 'Pixel'})
    assert first.status_code == 200 and first.json()['key'].startswith('tcs_')
    assert client.post('/api/v1/health-sync/pair', json={'code': code['code']}).status_code == 400      # used up
    assert client.post('/api/v1/health-sync/pair', json={'code': 'x' * 32}).status_code == 400          # made up
    key = {'Authorization': f"Bearer {first.json()['key']}"}
    assert client.get('/api/v1/users/profile', headers=key).status_code == 401                               # not a sign-in token
    assert client.post('/api/v1/health-sync/link', headers=key).status_code == 401
    assert client.post('/api/v1/health-sync/import', headers=h, json={}).status_code == 401              # a sign-in can't import
    with database.SessionLocal() as db:
        device = db.query(models.SyncDevice).filter_by(user_id=uid).one()
        assert first.json()['key'] not in (device.key_hash, device.label)                               # only a hash is kept


def test_an_expired_code_does_not_link():
    uid, h = account(); init(h)
    code = client.post('/api/v1/health-sync/link', headers=h).json()['code']
    with database.SessionLocal() as db:
        for row in db.query(models.SyncLinkCode).filter_by(user_id=uid): row.expires_at = datetime(2020, 1, 1)
        db.commit()
    assert client.post('/api/v1/health-sync/pair', json={'code': code}).status_code == 400


def test_phone_values_fill_gaps_but_never_overwrite_what_the_person_typed():
    uid, h = account(); init(h)
    key, _ = linked(h)
    d1, d2 = (today() - timedelta(days=1)).isoformat(), (today() - timedelta(days=2)).isoformat()
    client.post(f'/api/v1/personalization/days/{d1}', headers=h, json={'set': {'sleep_hours': 6.0, 'steps': 4000}})
    body = {'days': [{'day': d1, 'steps': 9000, 'resting_hr': 58, 'sleep': {'bed_time': '23:10', 'wake_time': '06:40', 'hours': 7.5, 'awakenings': 2}},
                     {'day': d2, 'steps': 7200, 'active_minutes': 35}]}
    got = client.post('/api/v1/health-sync/import', headers=key, json=body)
    assert got.status_code == 200, got.get_json()
    one = client.get(f'/api/v1/personalization/days/{d1}', headers=h).json()
    assert one['steps'] == 4000 and one['sleep_hours'] == 6.0                     # typed by hand: kept
    assert one['resting_hr'] == 58 and one['bed_time'] == '23:10' and one['awakenings'] == 2   # blank: filled from the phone
    two = client.get(f'/api/v1/personalization/days/{d2}', headers=h).json()
    assert two['steps'] == 7200 and two['active_minutes'] == 35 and set(two['from_phone']) == {'steps', 'active_minutes'}
    # A newer phone total updates a phone value; once the person edits it, it is theirs.
    client.post('/api/v1/health-sync/import', headers=key, json={'days': [{'day': d2, 'steps': 8100}]})
    assert client.get(f'/api/v1/personalization/days/{d2}', headers=h).json()['steps'] == 8100
    client.post(f'/api/v1/personalization/days/{d2}', headers=h, json={'set': {'steps': 5000}})
    client.post('/api/v1/health-sync/import', headers=key, json={'days': [{'day': d2, 'steps': 9999}]})
    after = client.get(f'/api/v1/personalization/days/{d2}', headers=h).json()
    assert after['steps'] == 5000 and 'steps' not in after['from_phone']


def test_repeat_syncs_store_one_copy_and_a_deleted_workout_stays_deleted():
    uid, h = account(); init(h)
    key, device = linked(h)
    at = datetime.now(timezone.utc) - timedelta(hours=3)
    body = {'weights': [{'id': 'w-1', 'at': at.isoformat(), 'kg': 72.4}],
            'workouts': [{'id': 'run-1', 'day': today().isoformat(), 'name': 'Running', 'minutes': 32}],
            'glucose': [{'id': 'g-1', 'at': at.isoformat(), 'mg_dl': 104, 'relation': 'fasting'}, {'id': 'g-2', 'at': (at + timedelta(hours=1)).isoformat(), 'mg_dl': 142, 'relation': 'after_meal'}]}
    assert client.post('/api/v1/health-sync/import', headers=key, json=body).json()['imported'] == {'days': 0, 'weights': 1, 'workouts': 1, 'glucose': 2}
    assert client.post('/api/v1/health-sync/import', headers=key, json=body).json()['imported'] == {'days': 0, 'weights': 0, 'workouts': 0, 'glucose': 0}
    with database.SessionLocal() as db:
        assert db.query(models.WellnessMeasurement).filter_by(user_id=uid, kind='weight').count() == 1
        entry = db.query(models.WorkoutEntry).filter_by(user_id=uid).one()
        assert entry.source == 'Health Connect' and entry.minutes == 32
        entry.is_deleted = True; db.commit()                                     # the person deletes it in TrackCal
    client.post('/api/v1/health-sync/import', headers=key, json=body)
    with database.SessionLocal() as db:
        assert db.query(models.WorkoutEntry).filter_by(user_id=uid, is_deleted=False).count() == 0
    status = client.get('/api/v1/health-sync/status', headers=h).json()
    assert status['devices'][0]['id'] == device and status['devices'][0]['last_sync_at'] and status['glucose_readings'] == 2


def test_export_gives_meals_and_own_workouts_to_write_back_never_the_phones_own():
    uid, h = account(); init(h)
    key, _ = linked(h)
    with database.SessionLocal() as db:
        db.add(models.MealLog(id=str(uuid.uuid4()), user_id=uid, logged_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=1),
                              total_calories=520, total_protein_g=31, total_carbs_g=60, total_fat_g=14))
        db.add(models.WorkoutEntry(id=str(uuid.uuid4()), user_id=uid, day=today().isoformat(), name='Squats', minutes=20))
        db.commit()
    client.post('/api/v1/health-sync/import', headers=key, json={'workouts': [{'id': 'walk', 'day': today().isoformat(), 'name': 'Walking', 'minutes': 40}]})
    got = client.get(f'/api/v1/health-sync/export?since={(today() - timedelta(days=2)).isoformat()}', headers=key).json()
    assert len(got['meals']) == 1 and got['meals'][0]['kcal'] == 520 and got['meals'][0]['protein_g'] == 31
    assert [w['name'] for w in got['workouts']] == ['Squats']                      # the phone's own walk isn't sent back
    assert client.get('/api/v1/health-sync/export?since=nope', headers=key).status_code == 422


def test_unlinking_stops_the_key_at_once_and_other_people_cannot_unlink():
    uid, h = account(); init(h)
    _, other = account(); init(other)
    key, device = linked(h)
    assert client.delete(f'/api/v1/health-sync/devices/{device}', headers=other).status_code == 404
    assert client.delete(f'/api/v1/health-sync/devices/{device}', headers=h).json() == {'unlinked': True}
    assert client.post('/api/v1/health-sync/import', headers=key, json={}).status_code == 401
    assert client.get('/api/v1/health-sync/status', headers=h).json()['devices'] == []


def test_the_data_export_has_readings_and_phones_but_never_the_key():
    uid, h = account(); init(h)
    key, _ = linked(h)
    client.post('/api/v1/health-sync/import', headers=key, json={'glucose': [{'id': 'g', 'at': datetime.now(timezone.utc).isoformat(), 'mg_dl': 99}]})
    records = client.get('/api/v1/users/export', headers=h).json()['account_records']
    assert len(records['glucose_readings']) == 1 and records['glucose_readings'][0]['mg_dl'] == 99
    assert records['sync_devices'][0]['label'] == 'Pixel 8' and 'key_hash' not in records['sync_devices'][0]
