"""Phase 7: the water goal and its steady pace, the habit lessons' own-data numbers (services/habits.py), the endpoint that
serves them, and the gentle water reminder that only speaks when you're behind (routers/personalization.py)."""
import uuid
from datetime import datetime, timezone

from services import adventure, habits
from tests.client import client
from tests.test_adventure import account, init


def test_water_goal_is_the_today_cards_35_ml_per_kg_between_1_5_and_4_litres():
    assert habits.water_goal(None) == 2000 and habits.water_goal(50) == 1750 and habits.water_goal(40) == 1500
    assert habits.water_goal(80) == 2800 and habits.water_goal(130) == 4000      # 4550 capped at 4 L


def test_pace_spreads_the_goal_from_8_am_to_10_pm():
    assert habits.expected_by(2800, '06:30') == 0 and habits.expected_by(2800, '08:00') == 0
    assert habits.expected_by(2800, '15:00') == 1400 and habits.expected_by(2800, '23:30') == 2800


def test_a_reminder_only_when_a_glass_or_more_behind():
    assert habits.behind(500, 2800, '15:00') == 900          # 1400 expected by 3 pm
    assert habits.behind(1200, 2800, '15:00') == 0           # 200 behind: close enough, no nagging
    assert habits.behind(3000, 2800, '21:00') == 0           # goal already reached


def test_insights_from_a_week_of_meals_sleep_and_water():
    meals = [{'day': '2026-11-20', 'time': '08:30', 'meal_type': 'breakfast', 'calories': 300, 'protein': 10},
             {'day': '2026-11-20', 'time': '21:30', 'meal_type': 'dinner', 'calories': 900, 'protein': 30},
             {'day': '2026-11-21', 'time': '13:00', 'meal_type': 'lunch', 'calories': 600, 'protein': 20},
             {'day': '2026-11-21', 'time': '17:00', 'meal_type': 'snack', 'calories': 200, 'protein': 0}]
    got = habits.insights(meals, [6, 7.5, 0, 30], 80, 750, 2800)
    assert got['days_logged'] == 2 and got['biggest_meal'] == 'dinner' and got['biggest_share'] == 45
    assert got['meal_share'] == {'breakfast': 15, 'lunch': 30, 'dinner': 45, 'snack': 10}
    assert got['snacks'] == 1 and got['late_meals'] == 1 and got['meals'] == 4
    assert got['sleep_nights'] == 2 and got['sleep_avg_h'] == 6.8                 # 0 and 30 h are not real nights
    assert got['protein_avg_g'] == 30 and got['protein_target_g'] == 80           # 40 g one day, 20 g the other
    assert got['water_today_ml'] == 750 and got['water_goal_ml'] == 2800
    empty = habits.insights([], [], None, 0, 2000)
    assert empty['biggest_meal'] is None and empty['sleep_avg_h'] is None and empty['protein_avg_g'] is None


def save(h, body):
    r = client.post('/api/v1/personalization/measurements', headers=h, json=body); assert r.status_code == 200, r.text


def at(monkeypatch, *when):
    clock = datetime(*when, tzinfo=timezone.utc)
    monkeypatch.setattr(adventure, 'now', lambda: clock)


def meal(h, day, kind, kcal, protein):
    r = client.post('/api/v1/wellness/diary', headers=h, json={'id': str(uuid.uuid4()), 'day': day, 'meal_type': kind, 'method': 'manual', 'notes': '',
        'items': [{'name': 'Test meal', 'grams': 100, 'nutrients': {'calories': kcal, 'protein': protein, 'carbs': 10, 'fat': 5}, 'food_id': None,
                   'manual_override': True, 'estimated': False, 'source': 'test'}]})
    assert r.status_code == 200, r.text


def test_the_lessons_quote_your_own_week(monkeypatch):
    _, h = account(); init(h)                                 # UTC, so the clock below is the local time
    at(monkeypatch, 2026, 11, 20, 21, 45)                    # a late dinner, logged as it's eaten
    meal(h, '2026-11-20', 'dinner', 700, 35)
    at(monkeypatch, 2026, 11, 21, 8, 15)
    meal(h, '2026-11-21', 'breakfast', 300, 12)
    save(h, {'kind': 'sleep', 'value': 6.5, 'unit': 'hours', 'recorded_at': '2026-11-21T07:00:00Z'})
    save(h, {'kind': 'weight', 'value': 80, 'unit': 'kg', 'recorded_at': '2026-11-21T07:05:00Z'})
    at(monkeypatch, 2026, 11, 22, 15, 0)
    save(h, {'kind': 'hydration', 'value': 500, 'unit': 'ml', 'recorded_at': '2026-11-22T10:00:00Z'})
    got = client.get('/api/v1/personalization/habits', headers=h).json()
    assert got['today'] == '2026-11-22' and got['days_logged'] == 2 and got['late_meals'] == 1
    assert got['biggest_meal'] == 'dinner' and got['biggest_share'] == 70
    assert got['sleep_avg_h'] == 6.5 and got['weight_known'] and got['water_goal_ml'] == 2800
    assert got['water_today_ml'] == 500 and got['water_expected_ml'] == 1400


def test_the_water_reminder_is_gentle(monkeypatch):
    _, h = account(); init(h)
    state = client.get('/api/v1/personalization/state', headers=h).json()
    reminders = {**state['preferences']['reminders'], 'quiet_start': '00:00', 'quiet_end': '00:00', 'hydration': {'enabled': True, 'time': '09:00', 'days': list(range(7))}}
    assert client.post('/api/v1/personalization/onboarding', headers=h, json={'preferences': {**state['preferences'], 'reminders': reminders}, 'step': 2, 'revision': state['revision']}).status_code == 200
    at(monkeypatch, 2026, 11, 22, 15, 0)
    water = lambda: [i for i in client.get('/api/v1/personalization/reminders', headers=h).json()['items'] if i['category'] == 'hydration']
    assert 'No universal amount' in water()[0]['message']                    # no weight yet: the old neutral nudge
    save(h, {'kind': 'weight', 'value': 80, 'unit': 'kg', 'recorded_at': '2026-11-22T07:00:00Z'})
    save(h, {'kind': 'hydration', 'value': 500, 'unit': 'ml', 'recorded_at': '2026-11-22T10:00:00Z'})
    item = water()[0]
    assert '500 of your 2,800 ml' in item['message'] and item['href'] == '/habits'
    save(h, {'kind': 'hydration', 'value': 750, 'unit': 'ml', 'recorded_at': '2026-11-22T14:30:00Z'})
    assert water() == []                                                      # 1250 of 1400 expected: on pace, quiet
