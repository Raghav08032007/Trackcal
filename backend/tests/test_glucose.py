"""Phase 19: glucose and meals (services/glucose.py, services/cgm_import.py, routers/glucose.py). Each meal's rise, peak and
return; meter readings as well as sensors; meals that overlap; foods that go with bigger rises; time in range; lows; suggested
eating times; LibreView, Dexcom and plain CSV exports; and the API: typed readings, imports without copies, removing a source,
moving a meal's time, and nobody touching another person's data."""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import database
import models
from services import cgm_import, glucose as g
from tests.client import client
from tests.test_adventure import account, init

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import glucose_bench  # noqa: E402

T0 = datetime(2026, 11, 20, 13, 0)


def trace(points, every=5):
    """Readings every `every` minutes from 30 minutes before T0, following `points` [(minute, mg/dL)] by straight lines."""
    out, m = [], -30
    while m <= 240:
        for (a, va), (b, vb) in zip(points, points[1:]):
            if a <= m <= b:
                out.append(g.Reading(T0 + timedelta(minutes=m), va + (vb - va) * (m - a) / (b - a))); break
        m += every
    return out


SPIKE = [(-30, 90), (0, 90), (45, 160), (120, 95), (240, 90)]
STEADY = [(-30, 92), (0, 92), (50, 110), (120, 93), (240, 92)]


def test_a_meal_has_its_rise_peak_and_return():
    r = g.analyse(trace(SPIKE), [g.Meal('m', T0, 'Biryani', ('Biryani',))])['meals'][0]
    assert (r['baseline'], r['peak'], r['rise'], r['peak_minutes'], r['level']) == (90, 160, 70, 45, 'spike')
    assert 100 <= r['back_minutes'] <= 125 and r['sure'] and not r['overlap']
    s = g.analyse(trace(STEADY), [g.Meal('m', T0, 'Dal', ('Dal',))])['meals'][0]
    assert (s['rise'], s['level']) == (18, 'steady')


def test_the_top_of_the_target_range_makes_a_spike_even_with_a_small_rise():
    high_start = [(-30, 125), (0, 125), (45, 152), (120, 126), (240, 125)]
    meal = [g.Meal('m', T0, 'x', ('x',))]
    assert g.analyse(trace(high_start), meal)['meals'][0]['level'] == 'spike'               # 152 is over 140
    assert g.analyse(trace(high_start), meal, 'diabetes')['meals'][0]['level'] == 'steady'  # under 180, rise 27


def test_a_meter_reading_before_and_one_after_still_measures_a_meal():
    readings = [g.Reading(T0 - timedelta(minutes=20), 96), g.Reading(T0 + timedelta(minutes=60), 150), g.Reading(T0 + timedelta(minutes=120), 118)]
    r = g.analyse(readings, [g.Meal('m', T0, 'Poha', ('Poha',))])
    assert (r['meals'][0]['rise'], r['meals'][0]['level'], r['meals'][0]['sure']) == (54, 'spike', True)
    assert r['stats']['sensor'] is False and 'in_range' not in r['stats']                  # a few readings say nothing of the rest of the day
    assert r['meals'][0]['suggest'] is None and r['unlogged'] == []


def test_a_meal_without_readings_or_a_starting_value_says_so():
    after_only = [g.Reading(T0 + timedelta(minutes=60), 150)]
    r = g.analyse(after_only, [g.Meal('m', T0, 'x', ('x',)), g.Meal('n', T0 + timedelta(days=1), 'y', ('y',))])['meals']
    assert (r[0]['peak'], r[0]['rise'], r[0]['level']) == (150, None, 'unknown')
    assert (r[1]['peak'], r[1]['level']) == (None, 'unknown')


def test_a_second_meal_soon_after_cuts_the_first_short_and_marks_it():
    meals = [g.Meal('a', T0, 'Lunch', ('Rice',)), g.Meal('b', T0 + timedelta(minutes=60), 'Sweet', ('Jalebi',))]
    r = g.analyse(trace(SPIKE), meals)['meals']
    assert r[0]['overlap'] and not r[1]['overlap']
    assert g.foods(r)['spike'] == []                                                      # overlapping meals don't rank foods


def test_copies_of_a_reading_from_two_sources_count_once():
    same = [g.Reading(T0, 100), g.Reading(T0 + timedelta(seconds=40), 101), g.Reading(T0 + timedelta(minutes=5), 104)]
    assert [r.mg_dl for r in g.clean(same)] == [100, 104]


def test_foods_are_named_only_when_meals_with_them_rose_clearly_more():
    rows = lambda foods, rise: {'rise': rise, 'overlap': False, 'foods': foods}
    meals = [rows(['White rice', 'Dal'], 62), rows(['White rice', 'Sabzi'], 66), rows(['Roti', 'Dal'], 30), rows(['Roti', 'Sabzi'], 26),
             rows(['Oats'], 18), rows(['Oats', 'Milk'], 22)]
    f = g.foods(meals)
    assert [x['food'] for x in f['spike']] == ['White rice']
    assert f['spike'][0]['rise'] == 64 and f['spike'][0]['without'] == 24 and not f['spike'][0]['sure']
    assert [x['food'] for x in f['steady']] == ['Oats', 'Roti']
    assert 'Dal' not in [x['food'] for x in f['spike']]                                   # in a spiky meal and a calm one


def test_time_in_range_lows_and_safety():
    day = [g.Reading(T0 + timedelta(minutes=15 * i), v) for i, v in enumerate([100] * 70 + [150] * 20 + [65] * 6)]
    s = g.stats(day, 70, 140)
    assert s['sensor'] and (s['in_range'], s['above'], s['below'], s['lows'], s['very_lows']) == (73, 21, 6, 6, 0)
    assert g.safety(day) == 'low'
    assert g.safety(day + [g.Reading(day[-1].at + timedelta(minutes=15), 50)]) == 'urgent'
    assert g.safety([g.Reading(T0, 260), g.Reading(T0 + timedelta(hours=1), 270)]) == 'high'
    assert g.safety([g.Reading(T0, 110)]) == 'ok'


def test_a_meal_logged_late_gets_the_time_its_rise_began():
    readings = trace(SPIKE)
    r = g.analyse(readings, [g.Meal('m', T0 + timedelta(minutes=55), 'Biryani', ('Biryani',))])
    hint = r['meals'][0]['suggest']
    assert hint is not None and abs((hint - T0).total_seconds()) <= 15 * 60 and hint.minute % 5 == 0
    on_time = g.analyse(readings, [g.Meal('m', T0, 'Biryani', ('Biryani',))])
    assert on_time['meals'][0]['suggest'] is None and on_time['unlogged'] == []
    assert g.analyse(readings, [])['unlogged'][0]['rise'] >= 60                            # nothing logged: a rise to ask about


def test_the_benchmark_holds():
    for every in (15, 5):
        res, _ = glucose_bench.run(0, every)
        assert res['rise_ok'] / res['meals'] >= 0.95
        assert res['clear_ok'] / res['clear'] >= 0.85
        assert res['late_close'] / res['late'] >= 0.8 and res['on_time_moved'] <= 4
        assert res['spike_wrong'] == 0 and res['steady_wrong'] == 0


# ── Files ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_libreview_day_first_in_mmol_and_month_first_in_mg():
    day_first = ('Glucose Data,Generated on,21-12-2026 10:00 AM UTC,Generated by,X\n'
                 'Device,Serial Number,Device Timestamp,Record Type,Historic Glucose mmol/L,Scan Glucose mmol/L,Notes\n'
                 'FreeStyle LibreLink,A,13-11-2026 08:00,0,5.4,,\nFreeStyle LibreLink,A,13-11-2026 08:15,1,,7.2,\n'
                 'FreeStyle LibreLink,A,13-11-2026 08:30,6,,,note\n')
    got = cgm_import.read(day_first)
    assert (got['source'], got['unit']) == ('libreview', 'mmol/L')
    assert got['readings'] == [(datetime(2026, 11, 13, 8, 0), 97.3), (datetime(2026, 11, 13, 8, 15), 129.7)]
    month_first = ('Device,Serial Number,Device Timestamp,Record Type,Historic Glucose mg/dL,Scan Glucose mg/dL\n'
                   'L,A,11-13-2026 08:00 AM,0,98,\nL,A,11-13-2026 08:15 AM,0,104,\nL,A,11-13-2026 01:30 PM,0,140,\n')
    got = cgm_import.read(month_first)
    assert [t for t, _ in got['readings']] == [datetime(2026, 11, 13, 8, 0), datetime(2026, 11, 13, 8, 15), datetime(2026, 11, 13, 13, 30)]


def test_dexcom_reads_only_sensor_values_with_low_and_high():
    text = ('Index,Timestamp (YYYY-MM-DDThh:mm:ss),Event Type,Event Subtype,Patient Info,Device Info,Source Device ID,Glucose Value (mg/dL),'
            'Insulin Value (u),Carb Value (grams),Duration (hh:mm:ss),Glucose Rate of Change (mg/dL/min),Transmitter Time (Long Integer),Transmitter ID\n'
            '1,,FirstName,,X,,,,,,,,,\n2,2026-11-13T08:00:00,EGV,,,,G7,102,,,,0.5,1,T\n3,2026-11-13T08:05:00,EGV,,,,G7,Low,,,,,2,T\n'
            '4,2026-11-13T08:07:00,Carbs,,,,G7,,,40,,,3,T\n5,2026-11-13T08:10:00,EGV,,,,G7,High,,,,,4,T\n')
    got = cgm_import.read(text)
    assert got['source'] == 'dexcom' and [v for _, v in got['readings']] == [102, 39, 401]


# The full column list of a LibreView export, as the site writes it: a Ketone column in mmol/L sits beside glucose in mg/dL.
LIBRE_COLUMNS = ('Device,Serial Number,Device Timestamp,Record Type,Historic Glucose {u},Scan Glucose {u},Non-numeric Rapid-Acting Insulin,'
                 'Rapid-Acting Insulin (units),Non-numeric Food,Carbohydrates (grams),Carbohydrates (servings),Non-numeric Long-Acting Insulin,'
                 'Long-Acting Insulin Value (units),Notes,Strip Glucose {u},Ketone mmol/L,Meal Insulin (units),Correction Insulin (units),'
                 'User Change Insulin (units)\n')


def test_a_full_libreview_export_in_mg_keeps_mg_despite_the_ketone_column_and_reads_strip_tests():
    text = ('Glucose Data,Generated on,11-20-2026 09:00 AM,Generated by,X\n' + LIBRE_COLUMNS.format(u='mg/dL')
            + 'FreeStyle LibreLink,A,11-13-2026 08:00 AM,0,98,,,,,,,,,,,,,,\n'
            + 'FreeStyle LibreLink,A,11-13-2026 08:15 AM,1,,121,,,,,,,,,,,,,\n'
            + 'FreeStyle LibreLink,A,11-13-2026 08:20 AM,3,,,,,,,,,,,,0.4,,,\n'      # a ketone test: not glucose
            + 'FreeStyle LibreLink,A,11-13-2026 08:30 AM,2,,,,,,,,,,,52,,,,\n')     # a finger-prick strip test
    got = cgm_import.read(text)
    assert (got['source'], got['unit'], got['skipped']) == ('libreview', 'mg/dL', 0)
    assert got['readings'] == [(datetime(2026, 11, 13, 8, 0), 98), (datetime(2026, 11, 13, 8, 15), 121), (datetime(2026, 11, 13, 8, 30), 52)]
    semicolons = ('Glukosedaten;Erstellt am;20.11.2026 09:00;Erstellt von;X\n' + LIBRE_COLUMNS.format(u='mmol/L').replace(',', ';')
                  + 'FreeStyle LibreLink;A;13.11.2026 08:00;0;5,4' + ';' * 14 + '\n')
    assert cgm_import.read(semicolons)['readings'] == [(datetime(2026, 11, 13, 8, 0), 97.3)]


def test_low_and_high_in_a_mmol_file_stay_a_low_and_a_high():
    # Dexcom writes "Low" under 2.2 mmol/L and "High" over 22.2: they must not be multiplied by 18 and thrown away as impossible.
    text = ('Index,Timestamp (YYYY-MM-DDThh:mm:ss),Event Type,Event Subtype,Patient Info,Device Info,Source Device ID,Glucose Value (mmol/L),'
            'Insulin Value (u),Carb Value (grams),Duration (hh:mm:ss),Glucose Rate of Change (mmol/L/min),Transmitter Time (Long Integer),Transmitter ID\n'
            '1,2026-11-13T08:00:00,EGV,,,,G7,5.7,,,,0.1,1,T\n2,2026-11-13T08:05:00,EGV,,,,G7,Low,,,,,2,T\n3,2026-11-13T08:10:00,EGV,,,,G7,High,,,,,3,T\n')
    got = cgm_import.read(text)
    assert (got['unit'], got['skipped'], [v for _, v in got['readings']]) == ('mmol/L', 0, [102.7, 39, 401])
    assert g.safety([g.Reading(t, v) for t, v in got['readings']]) == 'urgent'
    unitless = cgm_import.read('Time,Glucose\n2026-11-13 08:00,5.5\n2026-11-13 08:15,LOW\n')
    assert (unitless['unit'], [v for _, v in unitless['readings']]) == ('mmol/L', [99.1, 39])
    try: cgm_import.read('Timestamp,Ketone mmol/L\n2026-11-13 08:00,0.4\n'); assert False
    except cgm_import.ImportError_: pass


def test_any_csv_with_a_time_and_a_glucose_column_semicolons_and_decimal_commas():
    got = cgm_import.read('Date;Time;Glucose\n13.11.2026 07:45;x;5,6\n13.11.2026 09:00;x;8,1\n'.replace('Date;Time', 'Date time;Note'))
    assert got['source'] == 'csv' and got['unit'] == 'mmol/L' and got['readings'][0] == (datetime(2026, 11, 13, 7, 45), 100.9)
    for bad in ('', 'a,b\n1,2\n', 'time,glucose\nyesterday,abc\n'):
        try: cgm_import.read(bad); assert False, bad
        except cgm_import.ImportError_: pass


# ── API ───────────────────────────────────────────────────────────────────────────────────────────────────────────

def now_utc(): return datetime.now(timezone.utc).replace(tzinfo=None)


def meal(h, name='White rice', carbs=45.0):
    body = {'id': str(uuid.uuid4()), 'day': client.get('/api/v1/wellness/diary', headers=h).json()['today'], 'meal_type': 'lunch',
            'items': [{'name': name, 'grams': 150, 'nutrients': {'calories': 130, 'protein': 2.7, 'carbs': carbs / 1.5, 'fat': 0.3}}], 'method': 'manual'}
    got = client.post('/api/v1/wellness/diary', headers=h, json=body)
    assert got.status_code == 200, got.json()
    return body['id']


def libre_file(start: datetime, values, every=15):
    lines = ['Device,Serial Number,Device Timestamp,Record Type,Historic Glucose mg/dL,Scan Glucose mg/dL']
    lines += [f'L,A,{start + timedelta(minutes=every * i):%d-%m-%Y %H:%M},0,{v},' for i, v in enumerate(values)]
    return '\n'.join(lines) + '\n'


def test_a_typed_reading_in_mmol_is_kept_in_mg_and_only_typed_ones_can_be_deleted():
    uid, h = account(); init(h)
    at = (now_utc() - timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M')
    got = client.post('/api/v1/glucose/readings', headers=h, json={'at': at, 'mmol_l': 5.5, 'relation': 'fasting'})
    assert got.status_code == 201 and got.json()['mg_dl'] == 99
    assert client.post('/api/v1/glucose/readings', headers=h, json={'at': at}).status_code == 422                       # no value
    assert client.post('/api/v1/glucose/readings', headers=h, json={'at': at, 'mg_dl': 99, 'mmol_l': 5.5}).status_code == 422
    future = (now_utc() + timedelta(hours=3)).strftime('%Y-%m-%dT%H:%M')
    assert client.post('/api/v1/glucose/readings', headers=h, json={'at': future, 'mg_dl': 99}).status_code == 422
    # A phone in India (UTC+05:30) on a profile still set to UTC: the time it sends carries its offset and is taken as meant.
    india_now = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).strftime('%Y-%m-%dT%H:%M:00+05:30')
    sent = client.post('/api/v1/glucose/readings', headers=h, json={'at': india_now, 'mg_dl': 104})
    assert sent.status_code == 201, sent.json()
    assert client.delete(f"/api/v1/glucose/readings/{sent.json()['id']}", headers=h).status_code == 200
    other_uid, other = account(); init(other)
    assert client.delete(f"/api/v1/glucose/readings/{got.json()['id']}", headers=other).status_code == 404               # not theirs
    with database.SessionLocal() as db:
        db.add(models.GlucoseReading(id=str(uuid.uuid4()), user_id=uid, at=now_utc(), mg_dl=110, relation='', source='Health Connect')); db.commit()
        phone = db.query(models.GlucoseReading).filter_by(user_id=uid, source='Health Connect').one().id
    assert client.delete(f'/api/v1/glucose/readings/{phone}', headers=h).status_code == 404                               # it would only come back
    assert client.delete(f"/api/v1/glucose/readings/{got.json()['id']}", headers=h).status_code == 200


def test_an_export_imports_once_and_a_source_can_be_removed():
    uid, h = account(); init(h)
    start = (now_utc() - timedelta(hours=6)).replace(second=0, microsecond=0)
    text = libre_file(start, [95, 96, 120, 150, 140, 110, 98, 97])
    first = client.post('/api/v1/glucose/import', headers=h, json={'name': 'libre.csv', 'text': text}).json()
    assert (first['source'], first['added'], first['already']) == ('libreview', 8, 0)
    again = client.post('/api/v1/glucose/import', headers=h, json={'name': 'libre.csv', 'text': text}).json()
    assert (again['added'], again['already']) == (0, 8)
    bad = client.post('/api/v1/glucose/import', headers=h, json={'name': 'x.csv', 'text': 'hello,world\n1,2\n'})
    assert bad.status_code == 422 and 'LibreView' in str(bad.json())
    old = client.post('/api/v1/glucose/import', headers=h, json={'text': libre_file(datetime(2020, 1, 1), [100, 101])})
    assert old.status_code == 422
    assert client.delete('/api/v1/glucose/sources/libreview', headers=h).json() == {'deleted': 8}
    assert client.delete('/api/v1/glucose/sources/phone', headers=h).status_code == 404


def test_the_summary_measures_a_meal_and_its_time_can_be_moved():
    uid, h = account(); init(h)
    mid = meal(h)
    with database.SessionLocal() as db:
        log = db.get(models.MealLog, mid)
        logged = log.logged_at - timedelta(hours=3)
        if logged.date() == log.logged_at.date(): log.logged_at = logged; db.commit()   # (near midnight UTC the meal stays put)
        eaten = log.logged_at - timedelta(minutes=60)     # logged an hour after eating
        if eaten.date() != log.logged_at.date(): eaten = log.logged_at
    start = eaten - timedelta(minutes=45)
    values = [92, 91, 92, 93, 120, 150, 160, 150, 130, 112, 100, 95, 93, 92]
    client.post('/api/v1/glucose/import', headers=h, json={'text': libre_file(start, values)})
    s = client.get('/api/v1/glucose/summary?days=2', headers=h).json()
    assert s['range'] == {'kind': 'standard', 'low': 70, 'high': 140} and s['stats']['readings'] == 14
    m = next(x for x in s['meals'] if x['meal_id'] == mid)
    assert m['name'] == 'White rice' and m['carbs'] == 45.0
    if eaten != log.logged_at:
        assert m['suggest'] is not None
        moved = client.post(f'/api/v1/glucose/meals/{mid}/time', headers=h, json={'time': m['suggest']})
        assert moved.status_code == 200
        m = next(x for x in client.get('/api/v1/glucose/summary?days=2', headers=h).json()['meals'] if x['meal_id'] == mid)
        assert m['suggest'] is None and m['rise'] >= 60 and m['level'] == 'spike' and m['curve']
    assert client.get('/api/v1/glucose/summary?days=2&range=diabetes', headers=h).json()['range']['high'] == 180
    other_uid, other = account(); init(other)
    assert client.post(f'/api/v1/glucose/meals/{mid}/time', headers=other, json={'time': '12:00'}).status_code == 404
    assert client.post(f'/api/v1/glucose/meals/{mid}/time', headers=h, json={'time': '25:00'}).status_code == 422
    assert client.get('/api/v1/glucose/summary', headers={}).status_code == 401


def test_times_follow_the_persons_time_zone():
    uid, h = account(); init(h)
    with database.SessionLocal() as db:
        row = db.get(models.PersonalizationProfile, uid)
        if row is None: row = models.PersonalizationProfile(user_id=uid, preferences={}); db.add(row)
        row.preferences = {**(row.preferences or {}), 'timezone': 'Asia/Kolkata'}; db.commit()
    at = (datetime.now(timezone.utc) - timedelta(hours=3)).astimezone(timezone(timedelta(hours=5, minutes=30)))
    got = client.post('/api/v1/glucose/readings', headers=h, json={'at': at.strftime('%Y-%m-%dT%H:%M'), 'mg_dl': 104}).json()
    assert got['at'] == at.strftime('%Y-%m-%dT%H:%M')
    with database.SessionLocal() as db:
        stored = db.get(models.GlucoseReading, got['id']).at
    assert abs((stored + timedelta(hours=5, minutes=30)) - at.replace(tzinfo=None, second=0, microsecond=0)) < timedelta(minutes=1)
