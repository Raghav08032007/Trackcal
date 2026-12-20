"""Phase 20: asking for a rating at a good moment, beta tester applications that become invite codes, grouped error
reports with no personal data, the public accuracy figures, and the backup restore guard."""
import uuid
from datetime import timedelta

import pytest

import database, models
from services import launch, retention
from timeutil import utcnow
from tests.client import client
from tests.test_adventure import account
from tests.test_web_gateway import browser, post


def make_admin(uid):
    with database.SessionLocal() as db: db.get(models.User, uid).role = models.UserRole.admin; db.commit()


def age(uid, days, meal_days=0, minor=False, start=1):
    """Make the account `days` old with meals logged on `meal_days` different days."""
    with database.SessionLocal() as db:
        user = db.get(models.User, uid); user.created_at = utcnow() - timedelta(days=days); user.is_minor = minor
        for d in range(meal_days):
            db.add(models.MealLog(id=str(uuid.uuid4()), user_id=uid, logged_at=utcnow() - timedelta(days=d + start), meal_type=models.MealType('lunch'),
                                  log_method=models.LogMethod('manual')))
        db.commit()


def prompt(h): return client.get('/api/v1/launch/rating-prompt', headers=h).json()['ask']


# ── Ratings ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_rating_is_asked_only_after_real_use_and_not_again_soon():
    uid, h = account()
    assert prompt(h) is False                                   # brand new
    age(uid, 10, meal_days=2); assert prompt(h) is False        # used, but only 2 days of meals
    age(uid, 10, meal_days=1, start=5); assert prompt(h) is True        # 3 days of meals, 10 days old
    assert client.post('/api/v1/launch/ratings', headers=h, json={}).status_code == 201   # "Not now"
    assert prompt(h) is False
    with database.SessionLocal() as db:                         # 31 days later it may ask again
        db.query(models.AppRating).filter_by(user_id=uid).update({'created_at': utcnow() - timedelta(days=31)}); db.commit()
    assert prompt(h) is True
    got = client.post('/api/v1/launch/ratings', headers=h, json={'stars': 5, 'platform': 'android'})
    assert got.status_code == 201 and got.json()['store'] is True   # Android: the Play Store page is offered
    with database.SessionLocal() as db:                         # an answer pauses asking for 120 days, not 30
        db.query(models.AppRating).filter_by(user_id=uid, stars=5).update({'created_at': utcnow() - timedelta(days=60)}); db.commit()
    assert prompt(h) is False


def test_children_are_never_asked_and_stars_are_checked():
    uid, h = account(); age(uid, 30, meal_days=5, minor=True)
    assert prompt(h) is False
    assert client.post('/api/v1/launch/ratings', headers=h, json={'stars': 5}).status_code == 403
    _, adult = account()
    assert client.post('/api/v1/launch/ratings', headers=adult, json={'stars': 6}).status_code == 422
    low = client.post('/api/v1/launch/ratings', headers=adult, json={'stars': 2, 'comment': '  Barcode scan is slow  ', 'platform': 'web'})
    assert low.status_code == 201 and low.json()['store'] is False                       # no store page on the web
    unhappy = client.post('/api/v1/launch/ratings', headers=adult, json={'stars': 1, 'platform': 'android'}).json()
    assert unhappy['store'] is True                                                         # never only the happy ones (no review gating)


def test_only_admins_see_the_ratings_and_they_add_up():
    uid, h = account()
    for stars, note in ((5, None), (4, 'Love the camera'), (2, 'Search misses dosa')):
        client.post('/api/v1/launch/ratings', headers=h, json={'stars': stars, 'comment': note})
    assert client.get('/api/v1/launch/ratings', headers=h).status_code == 403
    make_admin(uid)
    got = client.get('/api/v1/launch/ratings', headers=h).json()
    assert got['count'] >= 3 and got['spread']['2'] >= 1 if isinstance(next(iter(got['spread'])), str) else got['spread'][2] >= 1
    assert any(n['comment'] == 'Search misses dosa' for n in got['notes'])


# ── Beta testers ────────────────────────────────────────────────────────────────────────────────────────────────────

def application(email=None, **extra):
    return {'name': 'Asha', 'email': email or f'qa-beta-app-{uuid.uuid4().hex}@tests.example.com', 'country': 'in', 'phone': 'android',
            'interests': ['food', 'camera', 'made-up'], 'language': 'hi', 'consent': True, **extra}


def test_applying_needs_consent_and_never_reveals_a_decision():
    assert client.post('/api/v1/launch/beta', json=application(consent=False)).status_code == 422
    body = application()
    first = client.post('/api/v1/launch/beta', json=body)
    assert first.status_code == 201 and first.json()['status'] == 'waiting'
    assert client.post('/api/v1/launch/beta', json=body).json()['status'] == 'waiting'   # twice: still one application
    with database.SessionLocal() as db:
        row = db.query(models.BetaApplication).filter_by(email=body['email']).one()
        assert row.country == 'IN' and row.interests == ['food', 'camera']             # unknown interests dropped
        row.status = 'declined'; db.commit()
    assert client.post('/api/v1/launch/beta', json=body).json()['status'] == 'waiting'   # a decline is not announced
    uid, _ = account()
    with database.SessionLocal() as db: email = db.get(models.User, uid).email
    assert client.post('/api/v1/launch/beta', json=application(email)).json()['status'] == 'has_account'


def test_approving_makes_an_invite_that_signs_someone_up_and_counts_as_joined(monkeypatch, tmp_path):
    uid, h = account()
    monkeypatch.setenv('FEATURE_CLOSED_BETA', 'true'); monkeypatch.setenv('MAIL_OUTBOX', str(tmp_path)); monkeypatch.setenv('PUBLIC_APP_URL', 'http://localhost')
    body = application()
    client.post('/api/v1/launch/beta', json=body)
    with database.SessionLocal() as db: app_id = db.query(models.BetaApplication).filter_by(email=body['email']).one().id
    assert client.post(f'/api/v1/launch/beta/{app_id}', headers=h, json={'approve': True}).status_code == 403
    make_admin(uid)
    got = client.post(f'/api/v1/launch/beta/{app_id}', headers=h, json={'approve': True}).json()
    assert got['status'] == 'invited' and got['code'].startswith('TC-') and got['emailed'] is True
    mail = next(tmp_path.iterdir()).read_text()
    assert got['code'] in mail and body['email'] in mail
    assert client.post(f'/api/v1/launch/beta/{app_id}', headers=h, json={'approve': True}).status_code == 409
    view = client.get('/api/v1/launch/beta', headers=h).json()
    joined_before = view['joined']
    signed = client.post('/api/v1/auth/signup', json={'email': body['email'], 'password': 'Synthetic-beta-123!', 'invite_code': got['code']})
    assert signed.status_code == 201
    view = client.get('/api/v1/launch/beta', headers=h).json()
    assert view['joined'] == joined_before + 1 and view['target'] == 50
    assert next(a for a in view['applications'] if a['id'] == app_id)['joined'] is True


# ── Error reports ───────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_web_crash_is_scrubbed_and_grouped():
    crash = {'kind': 'TypeError', 'message': "Cannot read 'x' for priya@example.com at 9876543210 token eyJhbGciOiJIUzI1NiJ9abcdefghijkl",
             'where': '/food?q=private-search', 'stack': 'at Diary (index-abc.js:1:2345)', 'release': '2026.12.11'}
    assert client.post('/api/v1/launch/errors', json=crash).status_code == 201
    assert client.post('/api/v1/launch/errors', json={**crash, 'message': crash['message'].replace('9876543210', '1234567890')}).status_code == 201
    with database.SessionLocal() as db:
        rows = db.query(models.ErrorReport).filter_by(source='web', kind='TypeError').all()
        row = next(r for r in rows if r.where == '/food')
        assert row.count == 2                                    # the same crash, counted once
        assert 'priya' not in row.message and '9876543210' not in row.message and 'eyJ' not in row.message and 'private-search' not in row.where
        assert '[email]' in row.message and '[n]' in row.message and '[token]' in row.message


def test_a_server_crash_is_recorded_without_its_message(monkeypatch):
    from routers import launch as handlers
    def boom(db): raise RuntimeError('secret value 42 for someone@example.com')
    monkeypatch.setattr(handlers.launch, 'public_accuracy', boom)
    got = client.get('/api/v1/launch/accuracy')
    assert got.status_code == 500 and 'secret' not in got.text
    with database.SessionLocal() as db:
        row = db.query(models.ErrorReport).filter_by(source='server', kind='RuntimeError').order_by(models.ErrorReport.last_seen.desc()).first()
        assert row.where == 'GET /api/v1/launch/accuracy' and 'secret' not in row.message and 'someone' not in (row.stack or '')
        assert 'test_launch.py' in row.message                   # where in the code it happened


def test_admins_list_and_resolve_errors():
    client.post('/api/v1/launch/errors', json={'kind': 'RangeError', 'message': 'Invalid time value', 'where': '/sleep'})
    uid, h = account()
    assert client.get('/api/v1/launch/errors', headers=h).status_code == 403
    make_admin(uid)
    listed = client.get('/api/v1/launch/errors', headers=h).json()
    err = next(e for e in listed['errors'] if e['kind'] == 'RangeError' and e['where'] == '/sleep')
    assert client.post(f"/api/v1/launch/errors/{err['id']}/resolve", headers=h).json()['resolved'] is True
    assert client.post(f"/api/v1/launch/errors/{'0' * 64}/resolve", headers=h).status_code == 404


def test_old_reports_and_decided_applications_are_removed():
    with database.SessionLocal() as db:
        launch.record_error(db, 'web', 'OldError', 'gone', '/old')
        db.query(models.ErrorReport).filter_by(kind='OldError').update({'last_seen': utcnow() - timedelta(days=91)})
        db.add(models.BetaApplication(email=f'qa-old-{uuid.uuid4().hex}@tests.example.com', name='Old', country='IN', phone='android', interests=[],
                                      status='declined', decided_at=utcnow() - timedelta(days=181)))
        db.commit()
        counts = retention.apply(db)
        assert counts['error_reports'] >= 1 and counts['beta_applications'] >= 1
        assert not db.query(models.ErrorReport).filter_by(kind='OldError').first()


# ── Public pieces through the browser gateway ───────────────────────────────────────────────────────────────────────

def test_the_public_routes_need_no_sign_in_and_the_rest_do():
    person = browser()
    figures = person.get('/api/launch/accuracy')
    assert figures.status_code == 200 and {a['area'] for a in figures.get_json()['areas']} == {'food_photo', 'camera_reps', 'barcode_coverage'}
    assert all('enough' in a for a in figures.get_json()['areas'])
    assert post(person, '/api/launch/beta', application()).status_code == 201
    assert post(person, '/api/launch/errors', {'kind': 'Error', 'message': 'x', 'where': '/'}).status_code == 201
    assert post(person, '/api/launch/errors', {'kind': 'Error'}, origin='https://evil.example').status_code == 403
    assert person.get('/api/launch/room').status_code == 401
    assert person.get('/api/launch/nothing').status_code == 404


def test_the_public_accuracy_page_is_built_once_per_ten_minutes(monkeypatch):
    # Anyone can load it and each build reads 90 days of workouts and lookups, so repeated loads reuse one copy.
    from services import accuracy
    builds = []
    monkeypatch.setattr(accuracy, 'report', lambda db, days: builds.append(days) or {'min_samples': 30, 'areas': []})
    monkeypatch.setitem(launch._public_accuracy, 'at', None)
    with database.SessionLocal() as db:
        first, again = launch.public_accuracy(db), launch.public_accuracy(db)
        assert builds == [90] and first == again == {'days': 90, 'min_samples': 30, 'areas': []}
        launch._public_accuracy['at'] -= launch.PUBLIC_ACCURACY_TTL   # ten minutes later
        launch.public_accuracy(db)
        assert builds == [90, 90]
    monkeypatch.setitem(launch._public_accuracy, 'at', None)   # the next test builds its own


def test_the_launch_room_lists_every_check(monkeypatch, tmp_path):
    monkeypatch.setenv('BACKUP_DIR', str(tmp_path))
    uid, h = account(); make_admin(uid)
    got = client.get('/api/v1/launch/room', headers=h).json()
    keys = {c['key']: c['status'] for c in got['checks']}
    assert keys['backup'] == 'block' and got['ready'] is False   # no backup yet: not ready
    (tmp_path / 'trackcal-20261211.sql.gz').write_bytes(b'x'); (tmp_path / 'last-restore-check.json').write_text('{}')
    keys = {c['key']: c['status'] for c in client.get('/api/v1/launch/room', headers=h).json()['checks']}
    assert keys['backup'] == 'pass' and keys['restore_drill'] == 'pass'


def test_the_restore_drill_refuses_to_load_into_the_live_database(monkeypatch, tmp_path):
    import importlib.util, json
    from pathlib import Path
    spec = importlib.util.spec_from_file_location('backup_db', Path(__file__).resolve().parents[1] / 'scripts' / 'backup_db.py')
    backup_db = importlib.util.module_from_spec(spec); spec.loader.exec_module(backup_db)
    monkeypatch.setenv('DB_NAME', 'trackcal_live'); monkeypatch.setenv('RESTORE_DB_NAME', 'trackcal_live'); monkeypatch.delenv('RESTORE_DB_HOST', raising=False)
    dump = tmp_path / 'trackcal_live-20261211-000000.sql.gz'; dump.write_bytes(b'')
    (tmp_path / 'trackcal_live-20261211-000000.json').write_text(json.dumps({'sha256': backup_db.sha256(dump), 'tables': {}}))
    with pytest.raises(SystemExit, match='must not be the live database'):
        backup_db.restore_check(tmp_path)
    dump.write_bytes(b'changed')
    with pytest.raises(SystemExit, match='damaged'):
        backup_db.restore_check(tmp_path)


def test_release_preflight_checks_backups_and_the_restore_drill(monkeypatch, tmp_path):
    """Phase 20: the preflight blocks without a backup from the last day and a passing restore drill from the last month."""
    import json as _json, os as _os, time as _time
    from scripts.release_preflight import inspect_configuration
    monkeypatch.setenv('BACKUP_DIR', str(tmp_path)); monkeypatch.delenv('FEATURE_CLOSED_BETA', raising=False)
    status = lambda: {c['check']: c['status'] for c in inspect_configuration()['checks']}
    got = status()
    assert got['recent_backup'] == got['restore_drill'] == got['closed_beta_flag'] == 'blocked' and got['error_monitoring'] == 'pass'
    (tmp_path / 'db-1.sql.gz').write_bytes(b'x')
    (tmp_path / 'last-restore-check.json').write_text(_json.dumps({'ok': False}))
    monkeypatch.setenv('FEATURE_CLOSED_BETA', '1')
    got = status()
    assert got['recent_backup'] == got['closed_beta_flag'] == 'pass' and got['restore_drill'] == 'blocked'   # a failed drill is not a drill
    monkeypatch.setenv('CYCLE_DATA_KEY', 'x' * 40)
    assert {r['check']: r['status'] for r in inspect_configuration()['checks']}['cycle_data_key'] == 'pass'   # Phase 21
    (tmp_path / 'last-restore-check.json').write_text(_json.dumps({'ok': True}))
    assert status()['restore_drill'] == 'pass'
    old = _time.time() - 2 * 86400
    _os.utime(tmp_path / 'db-1.sql.gz', (old, old))
    assert status()['recent_backup'] == 'blocked'
