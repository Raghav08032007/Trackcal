"""Weight-loss medicine companion (Phase 5): schedules, missed doses, injection sites, side-effect advice, targets, the muscle
guard and the doctor report (services/glp1.py), then a 4-week walkthrough through the API (routers/medicine.py)."""
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest

from services import glp1
from tests.client import client
from tests.test_adventure import account, init

D = date(2026, 11, 2)   # a Monday
day = lambda n: (D + timedelta(days=n)).isoformat()


def test_weekly_schedule_due_days_follow_the_start_weekday():
    assert [d.isoformat() for d in glp1.due_days(D, 7, D, D + timedelta(days=21))] == [day(0), day(7), day(14), day(21)]
    assert glp1.due_days(D, 7, D - timedelta(days=10), D - timedelta(days=1)) == []


def test_a_weekly_dose_counts_one_day_early_or_up_to_five_days_late():
    assert glp1.covered(D, 7, {day(-1)}) and glp1.covered(D, 7, {day(5)})
    assert not glp1.covered(D, 7, {day(6)}) and not glp1.covered(D, 7, {day(-2)})
    assert glp1.covered(D, 1, {day(0)}) and not glp1.covered(D, 1, {day(1)})


def test_schedule_finds_due_today_next_due_and_missed():
    course = {'start_date': day(0), 'every_days': 7, 'ended_on': None}
    doses = [{'day': day(0), 'status': 'taken'}, {'day': day(8), 'status': 'taken'}]   # week 3 forgotten
    s = glp1.schedule(course, doses, D + timedelta(days=21))
    assert s['due_today'] and s['current_due'] == day(21) and s['missed'] == [day(14)] and s['adherence'] == 50
    s = glp1.schedule(course, doses + [{'day': day(21), 'status': 'taken'}], D + timedelta(days=21))
    assert not s['due_today'] and s['next_due'] == day(28)
    # Within the 5-day window a late dose is overdue, not yet missed.
    s = glp1.schedule(course, doses[:1], D + timedelta(days=10))
    assert s['overdue_days'] == 3 and s['missed'] == [] and s['next_due'] == day(7)


def test_injection_sites_rotate():
    assert glp1.next_site([]) == 'abdomen_left'
    assert glp1.next_site(['abdomen_left']) == 'abdomen_right'
    assert glp1.next_site(['arm_right']) == 'abdomen_left'


@pytest.mark.parametrize('symptom,severity,recent,advice', [
    ('severe_belly_pain', 1, [], 'urgent'), ('no_fluids', 2, [], 'urgent'), ('allergic', 1, [], 'urgent'), ('neck_lump', 1, [], 'doctor'),
    ('nausea', 1, [], 'ok'), ('nausea', 2, [], 'watch'), ('vomiting', 3, [], 'doctor'),
    ('nausea', 3, [{'day': day(0), 'symptom': 'nausea', 'severity': 3}, {'day': day(1), 'symptom': 'nausea', 'severity': 3}], 'doctor'),
    ('nausea', 3, [{'day': day(0), 'symptom': 'nausea', 'severity': 3}], 'watch'),
])
def test_side_effect_advice(symptom, severity, recent, advice):
    assert glp1.side_effect_advice(symptom, severity, recent) == advice


def test_unusual_dose_is_flagged_never_suggested():
    assert glp1.usual_dose('semaglutide_weekly', 0.25) and not glp1.usual_dose('semaglutide_weekly', 25)
    assert glp1.usual_dose('tirzepatide', 7.5) and glp1.usual_dose('other_weekly', 3.3)


def test_targets_protein_and_water_and_kidney_disease():
    t = glp1.targets(80, [])
    assert t['protein_g'] == 96 and t['water_ml'] == 2800
    assert glp1.targets(80, ['chronic kidney disease'])['protein_g'] is None
    assert glp1.targets(45, [])['water_ml'] == 2000 and glp1.targets(140, [])['water_ml'] == 3500


def test_loss_rate_and_muscle_guard():
    rate = glp1.loss_rate([(day(0), 100.0), (day(14), 97.0)], D + timedelta(days=14))
    assert rate['kg_per_week'] == 1.5 and rate['pct_per_week'] == 1.5
    fast = glp1.muscle_guard(rate, [60, 70], 120, 0)
    assert set(fast['nudges']) == {'protein', 'strength', 'fast_loss'} and fast['score'] < 40
    good = glp1.muscle_guard({'pct_per_week': .6}, [120, 125, 118], 120, 2)
    assert good['nudges'] == [] and good['score'] >= 98


def test_doctor_report_weeks():
    course = {'drug': 'semaglutide_weekly', 'dose': .5, 'start_date': day(0), 'every_days': 7}
    doses = [{'day': day(0), 'dose': .25, 'status': 'taken'}, {'day': day(7), 'dose': .25, 'status': 'taken'}, {'day': day(14), 'dose': .5, 'status': 'skipped'}]
    effects = [{'day': day(1), 'symptom': 'nausea', 'severity': 2}, {'day': day(2), 'symptom': 'nausea', 'severity': 1}, {'day': day(15), 'symptom': 'severe_belly_pain', 'severity': 3}]
    r = glp1.doctor_report(course, doses, effects, [(day(0), 100.0), (day(20), 97.4)], {day(1): 80, day(2): 100}, [day(3), day(10)], D + timedelta(days=20))
    assert len(r['weeks']) == 3 and r['weeks'][0]['taken'] == [{'day': day(0), 'dose': .25}] and r['weeks'][0]['effects'] == [('nausea', 2)]
    assert r['weeks'][0]['protein_avg_g'] == 90 and r['weeks'][2]['skipped'] == 1
    assert [w['missed'] for w in r['weeks']] == [0, 0, 0]   # week 3 was skipped on purpose, not missed
    today_due = glp1.doctor_report(course, doses[:2], [], [], {}, [], D + timedelta(days=14))
    assert today_due['weeks'][-1]['missed'] == 0              # due today: not missed yet
    assert r['weight_change'] == {'from_kg': 100.0, 'to_kg': 97.4, 'kg': -2.6, 'pct': -2.6}
    assert r['warning_signs'] == [{'day': day(15), 'symptom': 'severe_belly_pain'}]


# ── 4 weeks of sample doses, through the API ───────────────────────────────────────────────────────────────────────
def test_four_weeks_of_sample_doses_end_to_end():
    """Semaglutide weekly, started 28 days ago: three weekly doses taken (week 1 one day late), the fourth missed and
    past its window, today's due; nausea, then a severe vomiting day; weight from 96 to 93.6 kg; meals and two workouts."""
    owner, h = account(); init(h)
    today = date.fromisoformat(client.get('/api/v1/wellness/diary', headers=h).json()['today'])
    start = today - timedelta(days=28)
    d = lambda n: (start + timedelta(days=n)).isoformat()
    bad = client.post('/api/v1/medicine/course', headers=h, json={'drug': 'semaglutide_weekly', 'dose': 25, 'time': '09:00', 'start_date': d(0)})
    assert bad.status_code == 409 and 'usual steps' in bad.text             # "0.25" typed as "25" is caught
    assert client.post('/api/v1/medicine/course', headers=h, json={'drug': 'semaglutide_weekly', 'dose': .25, 'time': '00:00', 'start_date': d(0)}).status_code == 200
    for n, site in ((1, 'abdomen_left'), (7, 'abdomen_right'), (14, 'thigh_left')):
        assert client.post('/api/v1/medicine/doses', headers=h, json={'day': d(n), 'status': 'taken', 'site': site}).status_code == 200
    assert client.post('/api/v1/medicine/doses', headers=h, json={'day': (today + timedelta(days=1)).isoformat()}).status_code == 422   # not in the future
    for n, kg in ((0, 96.0), (7, 95.4), (14, 94.7), (21, 94.1), (28, 93.6)):
        at = (datetime.now(timezone.utc) - timedelta(minutes=1) if n == 28 else datetime.combine(start + timedelta(days=n), datetime.min.time()).replace(hour=8, tzinfo=timezone.utc)).isoformat()
        assert client.post('/api/v1/personalization/measurements', headers=h, json={'kind': 'weight', 'value': kg, 'unit': 'kg', 'recorded_at': at}).status_code == 200
    for n in range(22, 29):
        meal = {'id': str(uuid.uuid4()), 'day': d(n), 'meal_type': 'lunch', 'method': 'manual', 'notes': '',
                'items': [{'name': 'Paneer bhurji', 'grams': 400, 'nutrients': {'calories': 230, 'protein': 20, 'carbs': 6, 'fat': 17}, 'food_id': None, 'manual_override': True, 'estimated': False, 'source': 'test'}]}
        assert client.post('/api/v1/wellness/diary', headers=h, json=meal).status_code == 200   # 80 g protein a day
    nausea = client.post('/api/v1/medicine/effects', headers=h, json={'day': d(2), 'symptom': 'nausea', 'severity': 2}).json()
    vomit = client.post('/api/v1/medicine/effects', headers=h, json={'day': d(15), 'symptom': 'vomiting', 'severity': 3}).json()
    pain = client.post('/api/v1/medicine/effects', headers=h, json={'day': d(16), 'symptom': 'severe_belly_pain', 'severity': 3}).json()
    assert (nausea['advice'], vomit['advice'], pain['advice']) == ('watch', 'doctor', 'urgent')

    o = client.get('/api/v1/medicine', headers=h).json()
    s = o['schedule']
    assert s['due_today'] and s['current_due'] == d(28) and s['missed'] == [d(21)] and s['adherence'] == 60
    assert o['next_site'] == 'thigh_right' and o['targets']['protein_g'] == round(1.2 * 93.6)
    assert o['guard']['protein_avg'] == 80 and 'protein' in o['guard']['nudges'] and 'strength' in o['guard']['nudges']
    assert o['loss']['kg_per_week'] == pytest.approx(.6, abs=.05)

    assert client.post('/api/v1/medicine/doses', headers=h, json={'day': d(28), 'status': 'taken', 'site': 'thigh_right'}).status_code == 200
    assert not client.get('/api/v1/medicine', headers=h).json()['schedule']['due_today']

    r = client.get('/api/v1/medicine/report?weeks=12', headers=h).json()
    assert len(r['weeks']) == 5 and r['weight_change']['kg'] == -2.4 and r['drug_name'] == 'Semaglutide injection'
    assert sum(len(w['taken']) for w in r['weeks']) == 4 and {'day': d(16), 'symptom': 'severe_belly_pain'} in r['warning_signs']
    export = client.get('/api/v1/users/export', headers=h)
    assert export.status_code == 200 and 'medicine_doses' in export.text and 'severe_belly_pain' in export.text   # in "download my data"


def test_other_people_cannot_touch_your_doses():
    _, h = account(); init(h); _, other = account(); init(other)
    today = client.get('/api/v1/wellness/diary', headers=h).json()['today']
    client.post('/api/v1/medicine/course', headers=h, json={'drug': 'tirzepatide', 'dose': 2.5, 'time': '08:00', 'start_date': today})
    dose = client.post('/api/v1/medicine/doses', headers=h, json={'day': today, 'site': 'arm_left'}).json()['dose']
    assert client.delete(f"/api/v1/medicine/doses/{dose['id']}", headers=other).status_code == 404
    assert client.post('/api/v1/medicine/doses', headers=other, json={'day': today}).status_code == 409   # no course of their own


def test_the_dose_reminder_shows_on_the_due_day_until_the_dose_is_marked():
    _, h = account(); init(h)
    state = client.get('/api/v1/personalization/state', headers=h).json()
    prefs = {**state['preferences'], 'reminders': {**state['preferences']['reminders'], 'quiet_start': '00:00', 'quiet_end': '00:00'}}
    assert client.post('/api/v1/personalization/onboarding', headers=h, json={'preferences': prefs, 'step': 2, 'revision': state['revision']}).status_code == 200
    today = client.get('/api/v1/wellness/diary', headers=h).json()['today']
    client.post('/api/v1/medicine/course', headers=h, json={'drug': 'semaglutide_weekly', 'dose': .5, 'time': '00:00', 'start_date': today})
    items = client.get('/api/v1/personalization/reminders', headers=h).json()['items']
    assert [i['category'] for i in items if i['category'] == 'medicine'] == ['medicine'] and items[-1]['href'] == '/medicine'
    client.post('/api/v1/medicine/doses', headers=h, json={'day': today, 'site': 'abdomen_left'})
    assert not [i for i in client.get('/api/v1/personalization/reminders', headers=h).json()['items'] if i['category'] == 'medicine']


def test_the_web_gateway_forwards_the_medicine_page_and_guards_it():
    from tests.test_web_gateway import browser, post, signed_up
    c = browser(); signed_up(c)
    assert c.get('/api/medicine').status_code == 200 and c.get('/api/medicine').get_json()['course'] is None
    today = c.get('/api/wellness/diary').get_json()['today']
    assert post(c, '/api/medicine/course', {'drug': 'tirzepatide', 'dose': 2.5, 'time': '08:00', 'start_date': today}).status_code == 200
    assert post(c, '/api/medicine/doses', {'day': today, 'site': 'arm_left'}, origin='https://evil.example').status_code == 403
    assert post(c, '/api/medicine/doses', {'day': today, 'site': 'arm_left'}).status_code == 200
    assert c.get('/api/medicine/report?weeks=4').get_json()['drug_name'] == 'Tirzepatide injection'
    assert c.get('/api/medicine/secret').status_code == 404 and browser().get('/api/medicine').status_code == 401
