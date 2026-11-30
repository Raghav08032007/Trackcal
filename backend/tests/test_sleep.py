"""Phase 8: sleep score, readiness and the morning report (services/sleep.py), checked on two weeks of nights for four kinds
of sleeper, then end to end through the API with the good-night XP (routers/readiness.py)."""
import random
from datetime import date, datetime, timedelta, timezone

import pytest

from services import adventure, sleep as rules
from tests.client import client
from tests.test_adventure import account, init


def test_duration_across_midnight():
    assert rules.duration('23:30', '06:45') == 7.25 and rules.duration('01:00', '07:00') == 6.0 and rules.duration('22:00', '22:00') == 0


def test_sleep_score_parts():
    best = rules.sleep_score({'sleep_hours': 8, 'awakenings': 0, 'sleep_quality': 'good', 'bed_time': '23:00'}, ['23:10', '22:50', '23:00'])
    assert best['score'] == 100 and set(best['parts']) == {'duration', 'restfulness', 'consistency'}
    short = rules.sleep_score({'sleep_hours': 5, 'sleep_quality': 'poor'}, [])
    assert short['score'] == 30 and 'consistency' not in short['parts']                     # (16.7 + 7.5) of 80
    assert rules.sleep_score({'sleep_hours': 7}, [], minor=True)['score'] == 75              # teens need 8-10 hours
    assert rules.sleep_score({'sleep_hours': 11}, [])['score'] == 80                          # long nights lose a little
    assert rules.sleep_score({'sleep_hours': None}, []) is None


def test_consistency_measures_bedtime_across_midnight():
    late = rules.sleep_score({'sleep_hours': 8, 'bed_time': '01:30'}, ['23:00'] * 5)
    assert late['bedtime_shift_min'] == 150 and late['parts']['consistency']['points'] == 4
    near = rules.sleep_score({'sleep_hours': 8, 'bed_time': '00:20'}, ['23:50', '00:10', '23:55'])
    assert near['bedtime_shift_min'] == 25 and near['parts']['consistency']['points'] == 20


def test_heart_load_and_body_parts():
    assert rules.heart_part(60, [60, 61, 59, 60]) == {'today': 60, 'normal': 60, 'diff': 0, 'score': 100}
    assert rules.heart_part(66, [60, 61, 59, 60])['score'] == 52 and rules.heart_part(66, [60, 61]) is None
    assert [rules.load_part(r) for r in (None, .5, 1.0, 1.4, 1.7, 3)] == [None, 90, 100, 80, 40, 20]
    assert rules.body_part(None, None, None) is None and rules.body_part(90, 'very', None) == 35 and rules.body_part(None, None, 'low') == 55


def test_readiness_uses_whatever_is_known():
    sleep = {'score': 80}
    full = rules.readiness(sleep, {'score': 100, 'diff': 0}, 100, 90)
    assert full['score'] == round((40 * 80 + 25 * 100 + 20 * 100 + 15 * 90) / 100) and full['label'] == 'Ready to push' and full['missing'] == []
    part = rules.readiness(sleep, None, None, None)
    assert part['score'] == 80 and part['missing'] == ['heart', 'load', 'body']
    assert rules.readiness(None, None, 100, 100) is None
    assert rules.readiness({'score': 30}, None, None, None)['label'] == 'Rest and recover'


def fortnight(person, seed=7):
    """14 nights for one kind of sleeper: (sleep, heart) parts per day, scored as the API does."""
    rnd = random.Random(seed); beds, hrs, out = [], [], []
    for day in range(14):
        if person == 'good': hours, wake_ups, feel, bed, hr = rnd.uniform(7.4, 8.3), rnd.choice([0, 0, 1]), 'good', 23 * 60 + rnd.randint(-15, 15), 58 + rnd.randint(-1, 1)
        elif person == 'short': hours, wake_ups, feel, bed, hr = rnd.uniform(5, 6), rnd.choice([2, 3]), rnd.choice(['ok', 'poor']), 24 * 60 + rnd.randint(-90, 90), 66 + rnd.randint(-2, 2)
        elif person == 'falling ill':
            sick = day >= 11
            hours, wake_ups, feel, bed, hr = (rnd.uniform(5.5, 6.5), 3, 'poor', 23 * 60 + 30, 67 + rnd.randint(0, 2)) if sick else (rnd.uniform(7.3, 8), 0, 'good', 23 * 60, 58 + rnd.randint(-1, 1))
        else: hours, wake_ups, feel, bed, hr = rnd.uniform(6.8, 7.6), 1, 'ok', 23 * 60 + 15, 61 + rnd.randint(-1, 1)   # 'trainer'
        clock = f'{(bed // 60) % 24:02d}:{bed % 60:02d}'
        sleep = rules.sleep_score({'sleep_hours': round(hours, 2), 'awakenings': wake_ups, 'sleep_quality': feel, 'bed_time': clock}, beds[-7:])
        out.append((sleep, rules.heart_part(hr, hrs[-14:][::-1])))
        beds.append(clock); hrs.append(hr)
    return out


def test_two_weeks_of_nights_give_sensible_scores():
    good, short, ill, trainer = (fortnight(p) for p in ('good', 'short', 'falling ill', 'trainer'))
    mean = lambda xs: sum(xs) / len(xs)
    # A good sleeper scores high every night and is ready to train from the fourth morning (once a heart baseline exists).
    assert all(s['score'] >= 85 for s, _ in good)
    assert all(rules.readiness(s, h, 100, 100)['score'] >= 80 for s, h in good[3:])
    # A short, broken, irregular sleeper scores low, and readiness says go easy or rest.
    ready = lambda nights: [rules.readiness(s, h, 100, 100)['score'] for s, h in nights[3:]]
    assert mean([s['score'] for s, _ in short]) < 55 and mean(ready(short)) <= mean(ready(good)) - 15
    assert all(r < 60 for (s, _), r in zip(short[3:], ready(short)) if s['score'] < 45)          # the worst nights: go easy or rest
    # Falling ill: the heart rate climbs about 9 beats and sleep gets worse, so readiness drops below 60 and the heart warns.
    before, after = [rules.readiness(s, h, 100, 100)['score'] for s, h in ill[3:11]], [rules.readiness(s, h, 100, 100)['score'] for s, h in ill[11:]]
    assert min(before) >= 80 and max(after) < 60 and all(h['diff'] >= 7 for _, h in ill[11:])
    # Same nights, a sudden jump in training load (ratio 1.7) lowers readiness.
    assert all(rules.readiness(s, h, rules.load_part(1.7), 100)['score'] < rules.readiness(s, h, rules.load_part(1.0), 100)['score'] for s, h in trainer[3:])
    # The morning report points at the weakest part.
    assert rules.report(short[5][0], [5.5] * 7)['tip_key'] in ('duration', 'restfulness', 'consistency') and rules.report(good[5][0], [8] * 7)['tip_key'] == 'none'


def at(monkeypatch, when):
    monkeypatch.setattr(adventure, 'now', lambda: when)


def test_a_fortnight_through_the_api_with_xp_for_a_good_night(monkeypatch):
    _, h = account(); init(h)
    end = date(2026, 11, 22)
    for n in range(13, -1, -1):
        day = (end - timedelta(days=n)).isoformat()
        at(monkeypatch, datetime(end.year, end.month, end.day, 7, 30, tzinfo=timezone.utc) - timedelta(days=n))
        night = {'bed_time': '23:00', 'wake_time': '07:00', 'awakenings': 0, 'sleep_quality': 'good', 'resting_hr': 58 + n % 2}
        r = client.post(f'/api/v1/personalization/days/{day}', headers=h, json={'set': night})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body['sleep_hours'] == 8 and body['bed_time'] == '23:00' and body['resting_hr'] == night['resting_hr']
        assert body.get('awarded_xp') == 10                                        # each good night, logged that morning
    again = client.post(f'/api/v1/personalization/days/{end}', headers=h, json={'set': {'awakenings': 1}}).json()
    assert 'awarded_xp' not in again                                               # once a day
    got = client.get('/api/v1/personalization/readiness?muscles=95', headers=h).json()
    assert got['today'] == end.isoformat() and len(got['nights']) == 14
    assert got['sleep']['score'] >= 90 and got['report']['label'] in ('Excellent', 'Good') and got['heart']['normal'] in (58, 59)
    assert got['readiness']['score'] >= 85 and got['readiness']['label'] == 'Ready to push' and got['readiness']['missing'] == ['load']
    assert got['night']['wake_time'] == '07:00' and got['notes'] == []
    # A bad morning: short night and the heart 9 beats up.
    client.post(f'/api/v1/personalization/days/{end}', headers=h, json={'set': {'bed_time': '02:00', 'wake_time': '06:30', 'awakenings': 3, 'sleep_quality': 'poor', 'resting_hr': 67}})
    bad = client.get('/api/v1/personalization/readiness', headers=h).json()
    assert bad['readiness']['score'] < 50 and bad['report']['tip_key'] in ('duration', 'restfulness', 'consistency') and len(bad['notes']) == 2


def test_water_on_the_today_card_counts_for_the_habits_page(monkeypatch):
    _, h = account(); init(h)
    at(monkeypatch, datetime(2026, 11, 22, 15, tzinfo=timezone.utc))
    client.post('/api/v1/personalization/days/2026-11-22', headers=h, json={'add': {'water_ml': 750}, 'set': {'water_goal_ml': 3000}})
    got = client.get('/api/v1/personalization/habits', headers=h).json()
    assert got['water_today_ml'] == 750 and got['water_goal_ml'] == 3000 and got['water_goal_basis'] == 'yours'
