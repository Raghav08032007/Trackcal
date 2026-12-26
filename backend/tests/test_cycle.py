"""Phase 21: cycle tracking (services/cycle.py, routers/cycle.py). Sealed records that fail if changed or moved to another
person; the PIN, its 15-minute token and the lockout; period starts, predictions, the fertile window and the phase;
pregnancy, postpartum and perimenopause; the notices that say see a doctor; minors kept to plain tracking; a partner
seeing only what was chosen; the export unsealed; erasure; the gateway; and the accuracy benchmark."""
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

import database
import models
from flask_app.errors import ApiError
from services import cycle as c
from tests.client import client
from tests.test_adventure import account
from tests.test_web_gateway import browser, post, signed_up

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import cycle_bench  # noqa: E402

C = '/api/v1/cycle'
PASSWORD = 'Synthetic-play-test-123!'
TODAY = date.today()


def periods(starts, length=5):
    """Logged days for periods beginning on each date in `starts`."""
    out = {}
    for s in starts:
        for k in range(length): out[s + timedelta(days=k)] = {'flow': 'heavy' if k == 1 else 'medium' if k < 3 else 'light'}
    return out


def every(first, gap, n):
    return [first + timedelta(days=gap * i) for i in range(n)]


def log(h, day, **entry):
    return client.post(f'{C}/days/{day.isoformat()}', headers=h, json=entry)


def minor(user_id):
    with database.SessionLocal() as db:
        db.get(models.User, user_id).is_minor = True; db.commit()


# ── Sealing ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_records_are_sealed_and_fail_if_changed_or_moved_to_someone_else():
    sealed = c.seal('person-a', {'flow': 'heavy', 'note': 'private'})
    assert sealed.startswith('v1.') and 'heavy' not in sealed and 'private' not in sealed
    assert c.unseal('person-a', sealed) == {'flow': 'heavy', 'note': 'private'}
    assert c.seal('person-a', {'x': 1}) != c.seal('person-a', {'x': 1})               # a new nonce each time
    with pytest.raises(Exception): c.unseal('person-b', sealed)                         # moved to another row's owner
    raw = sealed[:-4] + ('AAAA' if not sealed.endswith('AAAA') else 'BBBB')
    with pytest.raises(Exception): c.unseal('person-a', raw)                            # changed


def test_the_database_holds_no_readable_cycle_data():
    uid, h = account()
    assert log(h, TODAY, flow='heavy', symptoms=['cramps'], note='Doctor on Friday').status_code == 200
    with database.SessionLocal() as db:
        row = db.query(models.CycleDay).filter_by(user_id=uid).one()
        assert row.day == TODAY and 'cramps' not in row.sealed and 'Doctor' not in row.sealed and 'heavy' not in row.sealed
        assert 'cycle' not in db.get(models.CycleProfile, uid).sealed


# ── The PIN ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_pin_locks_the_page_until_it_is_entered_and_five_wrong_tries_lock_it():
    uid, h = account()
    log(h, TODAY, flow='medium')
    assert client.post(f'{C}/pin', headers=h, json={'pin': '2468', 'password': 'wrong'}).status_code == 403
    made = client.post(f'{C}/pin', headers=h, json={'pin': '2468', 'password': PASSWORD})
    assert made.status_code == 200 and made.json()['token']
    locked = client.get(C, headers=h).json()
    assert locked['locked'] is True and 'days' not in locked and 'forecast' not in locked and locked['pin_set']
    assert log(h, TODAY, flow='heavy').status_code == 423
    assert client.post(f'{C}/settings', headers=h, json={'mode': 'pregnancy'}).status_code == 423
    token = client.post(f'{C}/unlock', headers=h, json={'pin': '2468'}).json()['token']
    opened = client.get(C, headers={**h, 'X-Cycle-Unlock': token}).json()
    assert opened['locked'] is False and TODAY.isoformat() in opened['days']
    assert client.get(C, headers={**h, 'X-Cycle-Unlock': token[:-1] + ('0' if token[-1] != '0' else '1')}).json()['locked']
    for left in (4, 3, 2, 1, 0):
        wrong = client.post(f'{C}/unlock', headers=h, json={'pin': '1111'})
        assert wrong.status_code == 403 and str(left) in wrong.json()['detail']
    assert client.post(f'{C}/unlock', headers=h, json={'pin': '2468'}).status_code == 423   # even the right PIN, now
    assert client.get(C, headers=h).json()['pin_locked'] is True
    assert client.post(f'{C}/pin/remove', headers=h, json={'password': PASSWORD}).status_code == 200
    assert client.get(C, headers=h).json()['locked'] is False                                 # the data is still there
    assert TODAY.isoformat() in client.get(C, headers=h).json()['days']


def test_tokens_expire_and_end_when_the_pin_changes():
    stored = c.hash_pin('1234')
    assert c.check_pin('1234', stored) and not c.check_pin('4321', stored)
    t = c.unlock_token('u', stored, now=1_000_000)
    assert c.token_ok('u', stored, t, now=1_000_000 + 60) and not c.token_ok('u', stored, t, now=1_000_000 + 16 * 60)
    assert not c.token_ok('v', stored, t, now=1_000_000) and not c.token_ok('u', c.hash_pin('1234'), t, now=1_000_000)
    assert not c.token_ok('u', stored, None) and not c.token_ok('u', stored, 'nonsense')


# ── Predictions ─────────────────────────────────────────────────────────────────────────────────────────────────────

def test_period_starts_ignore_spotting_and_short_gaps():
    first = date(2026, 1, 1)
    logged = periods([first, first + timedelta(days=28)])
    logged[first + timedelta(days=14)] = {'flow': 'spotting'}                           # mid-cycle spotting starts nothing
    logged[first + timedelta(days=7)] = {'flow': 'light'}                               # 2 days after the period: same bleed
    logged[first + timedelta(days=55)] = {'flow': 'spotting'}                           # the day before a period
    logged.update(periods([first + timedelta(days=56)]))
    assert c.period_starts(logged) == [first, first + timedelta(days=28), first + timedelta(days=56)]


def test_regular_cycles_predict_the_next_period_and_the_fertile_window():
    starts = every(date(2026, 1, 3), 29, 4)
    today = starts[-1] + timedelta(days=5)
    f = c.forecast(starts, 28, today, periods(starts))
    assert f.next_start == starts[-1] + timedelta(days=29) and f.regular and f.spread == 2 and f.cycles == 3
    assert f.ovulation == f.next_start - timedelta(days=14)
    assert f.fertile == (f.ovulation - timedelta(days=5), f.ovulation + timedelta(days=1))
    assert c.phase_of(today, starts, f, periods(starts))[0] == 'follicular'
    assert c.phase_of(starts[-1] + timedelta(days=1), starts, f, periods(starts)) == ('menstrual', 2)
    assert c.phase_of(f.ovulation, starts, f, periods(starts))[0] == 'fertile'
    assert c.phase_of(f.ovulation + timedelta(days=4), starts, f, periods(starts))[0] == 'luteal'


def test_a_missed_log_does_not_double_the_predicted_cycle():
    starts = every(date(2026, 1, 3), 30, 5)
    logged_starts = [s for i, s in enumerate(starts) if i != 2]                         # one period never logged
    f = c.forecast(logged_starts, 28, starts[-1] + timedelta(days=3), periods(logged_starts))
    assert abs((f.next_start - (starts[-1] + timedelta(days=30))).days) <= 1


def test_irregular_cycles_show_a_wider_range_and_say_so():
    first = date(2026, 1, 1); gaps = [24, 38, 27, 41, 30]
    starts = [first]
    for g in gaps: starts.append(starts[-1] + timedelta(days=g))
    f = c.forecast(starts, 28, starts[-1] + timedelta(days=2), periods(starts))
    assert not f.regular and 4 <= f.spread <= 7


def test_without_history_the_typical_length_is_used_and_lh_tests_teach_the_luteal_length():
    f = c.forecast([date(2026, 3, 1)], 32, date(2026, 3, 4), {})
    assert f.next_start == date(2026, 4, 2) and f.cycles == 0 and not f.regular
    starts = every(date(2026, 1, 1), 30, 4)
    logged = periods(starts)
    for s in starts[1:]: logged[s - timedelta(days=11)] = {'flow': 'none', 'lh': 'positive'}   # ovulation 10 days before each period
    f = c.forecast(starts, 28, starts[-1] + timedelta(days=3), logged)
    assert f.luteal_learned and f.luteal in (10, 11)
    assert c.forecast(starts, 28, starts[-1] + timedelta(days=3), logged, fertile=False).fertile is None


def test_a_late_period_rolls_the_forecast_forward_and_the_page_says_how_late():
    uid, h = account()
    starts = every(TODAY - timedelta(days=28 * 3 + 40), 28, 4)
    for s in starts:
        for k in range(4): log(h, s + timedelta(days=k), flow='medium')
    page = client.get(C, headers=h).json()
    assert page['forecast']['late_by'] >= 10
    assert date.fromisoformat(page['forecast']['next_start']) >= TODAY
    # The cycle is still open: no new ovulation or fertile window is predicted before the next period, on the page or the calendar.
    assert page['phase'] == 'luteal' and page['forecast']['ovulation'] is None and page['forecast']['fertile'] is None
    assert page['upcoming'][0]['fertile'] is None and page['upcoming'][1]['fertile'] is not None
    assert c.partner_view(page, ['fertile', 'phase'], None) == {'fertile': None, 'phase': 'luteal', 'cycle_day': page['cycle_day']}
    # Once the period comes, predictions start again.
    log(h, TODAY, flow='medium')
    page = client.get(C, headers=h).json()
    assert page['forecast']['late_by'] == 0 and page['phase'] == 'menstrual' and page['forecast']['fertile'] is not None


# ── Modes and notices ───────────────────────────────────────────────────────────────────────────────────────────────

def test_pregnancy_postpartum_and_perimenopause_modes():
    uid, h = account()
    due = TODAY + timedelta(days=280 - 70)                                              # 10 weeks pregnant
    client.post(f'{C}/settings', headers=h, json={'mode': 'pregnancy', 'due_date': due.isoformat()})
    page = client.get(C, headers=h).json()
    assert page['pregnancy']['week'] == 10 and page['pregnancy']['trimester'] == 1 and page['forecast']['fertile'] is None
    assert 'pregnancy_signs' in page['notices']
    log(h, TODAY, flow='light')
    assert 'bleeding_in_pregnancy' in client.get(C, headers=h).json()['notices']
    client.post(f'{C}/settings', headers=h, json={'mode': 'postpartum', 'birth_date': (TODAY - timedelta(days=21)).isoformat()})
    page = client.get(C, headers=h).json()
    assert page['postpartum']['weeks'] == 3 and 'postpartum_signs' in page['notices']
    client.post(f'{C}/settings', headers=h, json={'mode': 'perimenopause'})
    log(h, TODAY, flow='none', symptoms=['hot_flush', 'night_sweats'])
    assert client.get(C, headers=h).json()['perimenopause']['hot_flushes_30d'] == 1
    assert client.post(f'{C}/settings', headers=h, json={'due_date': (TODAY + timedelta(days=400)).isoformat()}).status_code == 422
    assert client.post(f'{C}/settings', headers=h, json={'mode': 'menopause'}).status_code == 422


def test_notices_point_to_a_doctor_for_short_long_absent_and_heavy_bleeding():
    s = {**c.DEFAULTS}
    today = date(2026, 6, 1)
    short = every(date(2026, 3, 1), 18, 5)
    assert 'short_cycles' in c.notices(s, short, periods(short), short[-1] + timedelta(days=3), c.forecast(short, 28, today))
    long = every(date(2025, 6, 1), 45, 5)
    assert 'long_cycles' in c.notices(s, long, periods(long), long[-1] + timedelta(days=3), c.forecast(long, 28, today))
    old = [date(2026, 1, 1)]
    assert 'no_period_90' in c.notices(s, old, periods(old), today, c.forecast(old, 28, today))
    assert 'no_period_90' not in c.notices({**s, 'contraception': 'hormonal'}, old, periods(old), today, c.forecast(old, 28, today))
    heavy = {today - timedelta(days=k): {'flow': 'heavy'} for k in range(5)}
    assert 'heavy_or_long' in c.notices(s, c.period_starts(heavy), heavy, today, c.forecast(c.period_starts(heavy), 28, today))
    assert c.notices(s, [], {}, today, c.forecast([], 28, today)) == []


def test_logging_checks_its_values_and_an_empty_day_is_removed():
    uid, h = account()
    assert log(h, TODAY + timedelta(days=1), flow='light').status_code == 422
    assert log(h, TODAY - timedelta(days=800), flow='light').status_code == 422
    assert log(h, TODAY, flow='gushing').status_code == 422
    assert log(h, TODAY, temperature=40).status_code == 422
    got = log(h, TODAY, flow='light', symptoms=['cramps', 'cramps', 'made_up'], moods=['calm'], temperature=36.55)
    assert got.status_code == 200 and got.json()['entry']['symptoms'] == ['cramps'] and got.json()['entry']['temperature'] == 36.55
    assert client.post(f'{C}/days/2026-02-30', headers=h, json={}).status_code == 404
    assert log(h, TODAY).json()['entry'] is None
    with database.SessionLocal() as db:
        assert db.query(models.CycleDay).filter_by(user_id=uid).count() == 0


def test_minors_track_periods_but_get_no_fertility_pregnancy_or_sharing():
    uid, h = account(); minor(uid)
    client.post(f'{C}/settings', headers=h, json={'mode': 'pregnancy', 'goal': 'conceive'})
    assert log(h, TODAY, flow='medium', lh='positive', pregnancy_test='positive').json()['entry']['lh'] is None
    page = client.get(C, headers=h).json()
    assert page['settings']['mode'] == 'cycle' and page['settings']['goal'] == 'track' and not page['adult']
    assert page['forecast']['fertile'] is None and page['forecast']['ovulation'] is None
    assert client.post(f'{C}/shares', headers=h, json={'shows': ['period']}).status_code == 403


# ── Partners ────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_partner_sees_only_what_was_chosen_and_either_side_can_stop():
    owner, oh = account(); partner_id, ph = account(); other, xh = account()
    for s in every(TODAY - timedelta(days=90), 29, 4):
        for k in range(4): log(oh, s + timedelta(days=k), flow='medium', symptoms=['cramps'], note='private note')
    log(oh, TODAY, moods=['happy'], symptoms=['headache'], note='secret')
    made = client.post(f'{C}/shares', headers=oh, json={'shows': ['period', 'mood']})
    assert made.status_code == 201 and made.json()['code'].startswith('CY-')
    code = made.json()['code']
    assert client.post(f'{C}/shares/accept', headers=oh, json={'code': code}).status_code == 409
    accepted = client.post(f'{C}/shares/accept', headers=ph, json={'code': code.lower()})
    assert accepted.status_code == 200
    assert client.post(f'{C}/shares/accept', headers=xh, json={'code': code}).status_code == 404     # one use
    sid = accepted.json()['id']
    seen = client.get(f'{C}/partner/{sid}', headers=ph).json()
    assert seen['next_start'] and seen['moods'] == ['happy'] and 'fertile' not in seen and 'phase' not in seen
    flat = str(seen)
    assert 'headache' not in flat and 'secret' not in flat and 'cramps' not in flat and 'private' not in flat
    assert client.get(f'{C}/partner/{sid}', headers=xh).status_code == 404
    assert client.get(f'{C}/partner/{sid}', headers=oh).status_code == 404
    assert client.get(f'{C}/shares', headers=ph).json()['received'][0]['id'] == sid
    assert client.get(f'{C}/shares', headers=oh).json()['given'][0]['accepted']
    assert client.delete(f'{C}/shares/{sid}', headers=xh).status_code == 404
    assert client.delete(f'{C}/shares/{sid}', headers=ph).status_code == 200
    assert client.get(f'{C}/partner/{sid}', headers=ph).status_code == 404


def test_a_partner_sees_nothing_while_the_owner_is_pregnant_or_postpartum():
    owner, oh = account(); _, ph = account()
    log(oh, TODAY - timedelta(days=3), flow='medium')
    code = client.post(f'{C}/shares', headers=oh, json={'shows': ['period', 'fertile', 'phase']}).json()['code']
    sid = client.post(f'{C}/shares/accept', headers=ph, json={'code': code}).json()['id']
    client.post(f'{C}/settings', headers=oh, json={'mode': 'pregnancy'})
    seen = client.get(f'{C}/partner/{sid}', headers=ph).json()
    assert seen['paused'] is True and 'next_start' not in seen and 'pregnancy' not in str(seen)


# ── Export, erasure, the gateway ────────────────────────────────────────────────────────────────────────────────────

def test_the_export_is_readable_and_erasing_leaves_nothing():
    uid, h = account()
    log(h, TODAY, flow='heavy', note='Exported note')
    client.post(f'{C}/settings', headers=h, json={'cycle_length': 31})
    exported = client.get('/api/v1/users/export', headers=h).json()['cycle']
    assert exported['settings']['cycle_length'] == 31 and exported['days'][TODAY.isoformat()]['note'] == 'Exported note'
    _, ph = account()
    code = client.post(f'{C}/shares', headers=h, json={'shows': ['period']}).json()['code']
    client.post(f'{C}/shares/accept', headers=ph, json={'code': code})
    assert client.post(f'{C}/erase', headers=h, json={'confirm': 'yes'}).status_code == 422
    assert client.post(f'{C}/erase', headers=h, json={'confirm': 'DELETE'}).json()['days'] == 1
    assert client.get(C, headers=h).json()['set_up'] is False
    assert client.get(f'{C}/shares', headers=ph).json()['received'] == []
    with database.SessionLocal() as db:
        assert db.query(models.CycleDay).filter_by(user_id=uid).count() == 0 and db.get(models.CycleProfile, uid) is None


def test_closing_the_account_erases_cycle_records():
    uid, h = account()
    log(h, TODAY, flow='light')
    assert client.delete('/api/v1/users/account', headers=h).status_code == 200
    from services.account_erasure import erase_account
    with database.SessionLocal() as db:
        erase_account(db, uid); db.commit()
        assert db.query(models.CycleDay).filter_by(user_id=uid).count() == 0


def test_the_gateway_forwards_the_unlock_token_and_never_caches():
    person = browser(); signed_up(person)
    assert post(person, '/api/cycle/days/' + TODAY.isoformat(), {'flow': 'light'}).status_code == 200
    page = person.get('/api/cycle')
    assert page.status_code == 200 and page.get_json()['set_up'] and page.headers['Cache-Control'] == 'no-store'
    assert post(person, '/api/cycle/days/' + TODAY.isoformat(), {'flow': 'light'}, origin='https://evil.example').status_code == 403
    assert person.get('/api/cycle/nothing').status_code == 404
    assert post(person, '/api/cycle/pin', {'pin': '9753', 'password': 'Synthetic-gateway-123!'}).status_code == 200
    assert person.get('/api/cycle').get_json()['locked'] is True
    token = post(person, '/api/cycle/unlock', {'pin': '9753'}).get_json()['token']
    assert person.get('/api/cycle', headers={'X-Cycle-Unlock': token}).get_json()['locked'] is False
    assert browser().get('/api/cycle').status_code == 401


def test_settings_validation_errors_are_raised():
    class U: id = 'x'; is_minor = False
    with pytest.raises(ApiError): c.clean_entry({'flow': 'nope'})
    with pytest.raises(ApiError): c.clean_entry({'temperature': 34})


# ── Accuracy ────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_benchmark_runs_and_beats_simple_counting():
    r = cycle_bench.run(150, 7)['3_cycles']['regular']
    assert r['within_2'] > r['baseline_28_days_within_2'] and r['within_2'] > r['baseline_last_cycle_within_2']
    assert r['within_3'] >= 0.8
