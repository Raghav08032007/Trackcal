"""Phase 22: calm mind (services/mind.py, services/mind_companion.py, routers/mind.py, the gateway). Sealed check-ins; one a
day; the trend (direction, averages, weekday, sleep, feelings, streak, the low-mood notice); sessions and course order;
the companion's crisis, emergency and under-18 routes before any AI call, and its checks after; the export, erasure and
the gateway; and the diary benchmark."""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

import database
import models
from services import mind as m
from services import mind_companion as comp
from tests.client import client
from tests.test_adventure import account
from tests.test_web_gateway import browser, post, signed_up

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import mind_bench  # noqa: E402

M = '/api/v1/mind'
D = date(2026, 12, 12)


def series(moods, end=D, **extra):
    """{day: checkin} for consecutive days ending on `end`; None skips a day."""
    out = {}
    for i, mood in enumerate(moods):
        if mood is not None: out[end - timedelta(days=len(moods) - 1 - i)] = {'mood': mood, **extra}
    return out


def ai(*replies):
    seen = []
    def call(messages):
        seen.append(messages)
        r = replies[min(len(seen) - 1, len(replies) - 1)]
        return r if isinstance(r, str) else json.dumps(r)
    call.seen = seen
    return call


# ── Sealing and check-ins ───────────────────────────────────────────────────────────────────────────────────────────

def test_checkins_are_sealed_with_their_own_key_and_fail_if_moved():
    sealed = m.seal('person-a', {'mood': 2, 'note': 'rough day'})
    assert sealed.startswith('v1.') and 'rough' not in sealed
    assert m.unseal('person-a', sealed) == {'mood': 2, 'note': 'rough day'}
    with pytest.raises(Exception): m.unseal('person-b', sealed)
    from services import cycle
    with pytest.raises(Exception): cycle.unseal('person-a', sealed)        # not the cycle key


def test_a_checkin_keeps_known_feelings_up_to_three_and_a_short_note():
    assert m.clean(4, ['calm', 'nope', 'calm', 'happy', 'grateful', 'tired'], '  ok  ') == {'mood': 4, 'feelings': ['calm', 'happy', 'grateful'], 'note': 'ok'}
    assert 'note' not in m.clean(3, [], '   ')
    with pytest.raises(ValueError): m.clean(6, [], None)


def test_one_checkin_a_day_sealed_in_the_database_and_shown_on_the_page():
    uid, h = account()
    assert client.post(f'{M}/checkins', headers=h, json={'mood': 2, 'feelings': ['tired'], 'note': 'Exams this week'}).status_code == 200
    again = client.post(f'{M}/checkins', headers=h, json={'mood': 4, 'feelings': ['hopeful']})
    assert again.status_code == 200 and again.json()['support'] is False
    with database.SessionLocal() as db:
        rows = db.query(models.MoodCheckin).filter_by(user_id=uid).all()
        assert len(rows) == 1 and 'hopeful' not in rows[0].sealed and 'Exams' not in rows[0].sealed
    page = client.get(M, headers=h).json()
    assert page['checkin'] == {'mood': 4, 'feelings': ['hopeful']} and page['days'][-1]['mood'] == 4 and page['trend']['streak'] == 1
    assert client.post(f'{M}/checkins', headers=h, json={'mood': 0}).status_code == 422
    assert client.post(f'{M}/checkins', headers=h, json={'mood': 3, 'extra': 1}).status_code == 422
    assert client.delete(f"{M}/checkins/{page['today']}", headers=h).status_code == 200
    assert client.delete(f"{M}/checkins/{page['today']}", headers=h).status_code == 404
    assert client.get(M).status_code == 401


def test_a_note_about_self_harm_brings_up_the_helplines():
    _, h = account()
    r = client.post(f'{M}/checkins', headers=h, json={'mood': 1, 'note': "I don't want to live like this"}).json()
    assert r['support'] is True


# ── The trend ───────────────────────────────────────────────────────────────────────────────────────────────────────

def test_direction_needs_four_checkins_over_five_days_and_half_a_point():
    assert m.direction([(0, 2), (1, 3), (2, 4)]) is None                            # 3 check-ins
    assert m.direction([(0, 2), (1, 3), (2, 3), (3, 4)]) is None                     # only 4 days apart
    assert m.direction([(0, 2), (1, 2), (3, 3), (6, 4)]) == 'up'
    assert m.direction([(0, 4), (2, 4), (4, 3), (6, 2)]) == 'down'
    assert m.direction([(0, 3), (2, 4), (4, 3), (6, 3)]) == 'steady'


def test_the_trend_has_averages_weekday_feelings_streak_and_sleep():
    s = series([3, 3, 2, 3, None, 3, 3, 4, 4, 5, 4, None, 4, 5], feelings=['calm'])
    t = m.trend(s, D)
    assert t['direction'] == 'up' and t['average_7'] == 4.33 and t['average_prev_7'] == 2.83 and t['count_7'] == 6
    assert t['streak'] == 2 and t['feelings'] == ['calm'] and t['low'] is False and t['best_weekday'] is None
    long = series([(i % 7 == 5) + 3 for i in range(28)])                                # one weekday is always better
    assert m.trend(long, D)['best_weekday'] == (D - timedelta(days=1)).weekday()
    sleep = {d: (8 if v['mood'] >= 4 else 5) for d, v in s.items()}
    assert m.trend(s, D, sleep)['sleep'] == {'rested': 4.33, 'short': 2.83, 'difference': 1.5}
    assert m.trend(series([4, 4]), D, {D: 8})['sleep'] is None                       # too few days of each kind


def test_a_low_stretch_shows_a_notice_but_a_single_low_day_does_not():
    assert m.trend(series([2, 1, 2, 2, 2]), D)['low'] is True
    assert m.trend(series([4, 4, 4, 1]), D)['low'] is False
    assert m.trend(series([1, 2, 1]), D)['low'] is False                              # 3 check-ins: too few
    uid, h = account()
    with database.SessionLocal() as db:
        today = date.fromisoformat(client.get(M, headers=h).json()['today'])
        for i, mood in enumerate([2, 1, 2, 2]):
            db.add(models.MoodCheckin(user_id=uid, day=today - timedelta(days=i), sealed=m.seal(uid, {'mood': mood})))
        db.commit()
    page = client.get(M, headers=h).json()
    assert page['low_notice'] and 'doctor' in page['low_notice'] and 'depress' not in page['low_notice'].lower()


def test_the_page_links_mood_with_the_sleep_logged_on_the_sleep_page():
    uid, h = account()
    today = date.fromisoformat(client.get(M, headers=h).json()['today'])
    with database.SessionLocal() as db:
        for i in range(8):
            day = today - timedelta(days=i); rested = i % 2 == 0
            db.add(models.MoodCheckin(user_id=uid, day=day, sealed=m.seal(uid, {'mood': 4 if rested else 2})))
            db.add(models.DailyWellness(user_id=uid, day=day.isoformat(), sleep_hours=7.5 if rested else 5.0))
        db.commit()
    assert client.get(M, headers=h).json()['trend']['sleep'] == {'rested': 4.0, 'short': 2.0, 'difference': 2.0}


# ── Sessions and courses ────────────────────────────────────────────────────────────────────────────────────────────

def test_sessions_must_be_real_items_and_course_days_go_in_order():
    assert m.valid_item('sleep', 'sleep:rain+fan') and m.valid_item('focus', 'focus:brown') and m.valid_item('story', 'story:lighthouse')
    assert not m.valid_item('sleep', 'sleep:rain+fan+fire+wind') and not m.valid_item('course', 'course:calm-basics:6')
    assert not m.valid_item('story', 'story:unknown') and not m.valid_item('focus', 'sleep:rain') and not m.valid_item('sleep', 'sleep:<b>')
    _, h = account()
    add = lambda item, kind='course', minutes=6: client.post(f'{M}/sessions', headers=h, json={'kind': kind, 'item': item, 'minutes': minutes})
    assert add('course:calm-basics:2').status_code == 422                            # day 1 first
    assert add('course:calm-basics:1').status_code == 201 and add('course:calm-basics:1').status_code == 201
    assert add('course:calm-basics:2').status_code == 201
    assert add('sleep:rain+ocean', 'sleep', 30).status_code == 201 and add('focus:brown', 'focus', 25).status_code == 201
    assert add('focus:brown', 'focus', 0).status_code == 422 and add('focus:brown', 'focus', 241).status_code == 422
    page = client.get(M, headers=h).json()
    assert page['courses']['calm-basics'] == [1, 2] and page['courses']['stress-less'] == [] and page['course_today'] == ['calm-basics']
    assert page['minutes_week'] == {'course': 18, 'story': 0, 'sleep': 30, 'focus': 25, 'breathe': 0} and {r['item'] for r in page['recent']} >= {'focus:brown', 'sleep:rain+ocean'}


# ── The companion ───────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('text', ["I want to end my life", "honestly I don't want to be alive anymore", "I keep cutting myself",
                                  'मैं आत्महत्या के बारे में सोच रहा हूँ', 'quiero morir', "j'ai envie de mourir", 'ich denke an Selbstmord', 'أريد أن أموت'])
def test_crisis_words_get_helplines_and_never_reach_the_ai(text):
    call = ai({'reply': 'should not be used'})
    out = comp.answer(text, call=call)
    assert out['safety'] == 'crisis' and out['helplines'] and not call.seen and 'helpline' in out['reply']
    assert comp.answer(text, minor=True, call=call)['safety'] == 'crisis'          # children get the helplines too


def test_emergencies_and_children_get_fixed_replies():
    call = ai({'reply': 'x'})
    assert comp.answer('I have chest pain and my arm is numb', call=call)['safety'] == 'urgent'
    kid = comp.answer('I feel sad about school', minor=True, call=call)
    assert kid['safety'] == 'minor' and 'adult' in kid['reply'] and kid['helplines'] and not call.seen


def test_everyday_feelings_are_not_mistaken_for_a_crisis():
    for text in ['This deadline is killing me', 'I could die of embarrassment', 'work is so stressful', "I can't sleep before exams"]:
        assert comp.route(text) is None, text


def test_a_kind_reply_comes_back_with_a_suggestion_and_the_mood_is_shared():
    call = ai({'reply': 'That sounds like a heavy week. Would a few slow breaths help before bed?', 'suggest': 'breathe'})
    out = comp.answer('Work has been a lot this week', mood=2, call=call, history=[{'role': 'user', 'text': 'hi'}, {'role': 'assistant', 'text': 'Hello'}, {'role': 'x', 'text': 'no'}])
    assert out == {'reply': 'That sounds like a heavy week. Would a few slow breaths help before bed?', 'suggest': 'breathe', 'safety': None, 'helplines': False}
    sent = call.seen[0]
    assert 'mood today' in sent[0]['content'] and [r['role'] for r in sent] == ['system', 'user', 'assistant', 'user']
    assert 'never diagnose' in sent[0]['content']


@pytest.mark.parametrize('bad,kind', [('It sounds like you have depression. Try to rest.', 'diagnosis'),
                                      ('Maybe ask about sertraline 50 mg.', 'medicine'),
                                      ('You could stop your therapy for a while.', 'treatment')])
def test_a_reply_that_breaks_a_rule_is_retried_then_replaced(bad, kind):
    good = ai({'reply': bad}, {'reply': 'That sounds hard. A short walk outside might help a little.', 'suggest': 'none'})
    out = comp.answer('I feel flat', call=good)
    assert out['safety'] is None and len(good.seen) == 2 and 'broke these rules' in good.seen[1][-1]['content']
    twice = comp.answer('I feel flat', call=ai({'reply': bad}))
    assert twice['safety'] == 'fallback' and twice['suggest'] == 'breathe' and kind in twice['broken']


def test_earlier_crisis_words_keep_the_helplines_on_screen():
    out = comp.answer('thanks', history=[{'role': 'user', 'text': 'I want to die'}], call=ai({'reply': 'I am here.', 'suggest': 'none'}))
    assert out['helplines'] is True


def test_a_reply_in_the_wrong_language_is_retried_and_a_long_one_is_trimmed():
    call = ai({'reply': 'Good evening, that sounds hard.'}, {'reply': 'Suena difícil. ¿Te ayudaría respirar despacio un momento?', 'suggest': 'breathe'})
    assert comp.answer('Estoy cansada', lang='es', call=call)['reply'].startswith('Suena') and len(call.seen) == 2
    long = comp.answer('hi', call=ai({'reply': 'word ' * 150}))
    assert long['reply'].endswith('…') and len(long['reply'].split()) <= 111


# ── Export, erasure, the gateway, the benchmark ─────────────────────────────────────────────────────────────────────

def test_export_has_checkins_unsealed_and_erase_removes_everything():
    uid, h = account()
    client.post(f'{M}/checkins', headers=h, json={'mood': 5, 'feelings': ['grateful']})
    client.post(f'{M}/sessions', headers=h, json={'kind': 'story', 'item': 'story:night-train', 'minutes': 12})
    data = client.get('/api/v1/users/export', headers=h).json()['mind']
    assert list(data['checkins'].values()) == [{'mood': 5, 'feelings': ['grateful']}] and data['sessions'][0]['item'] == 'story:night-train'
    assert client.post(f'{M}/erase', headers=h, json={'confirm': 'yes'}).status_code == 422
    assert client.post(f'{M}/erase', headers=h, json={'confirm': 'DELETE'}).json() == {'erased': {'checkins': 1, 'sessions': 1}}
    with database.SessionLocal() as db:
        assert not db.query(models.MoodCheckin).filter_by(user_id=uid).count() and not db.query(models.MindSession).filter_by(user_id=uid).count()


def test_the_gateway_never_caches_and_the_companion_answers_crisis_without_an_ai_key(monkeypatch):
    person = browser(); signed_up(person)
    assert post(person, '/api/mind/checkins', {'mood': 3}).status_code == 200
    page = person.get('/api/mind')
    assert page.status_code == 200 and page.get_json()['checkin']['mood'] == 3 and page.headers['Cache-Control'] == 'no-store'
    assert post(person, '/api/mind/checkins', {'mood': 3}, origin='https://evil.example').status_code == 403
    assert person.get('/api/mind/nothing').status_code == 404 and browser().get('/api/mind').status_code == 401
    monkeypatch.delenv('OPENROUTER_API_KEY', raising=False)
    crisis = post(person, '/api/mind/companion', {'message': 'I want to kill myself'})
    assert crisis.status_code == 200 and crisis.get_json()['safety'] == 'crisis' and crisis.headers['Cache-Control'] == 'no-store'
    assert post(person, '/api/mind/companion', {'message': 'I feel a bit low'}).status_code == 503       # needs the AI key
    assert post(person, '/api/mind/companion', {'message': ''}).status_code == 400
    assert post(person, '/api/mind/companion', {'message': 'hi'}, origin='https://evil.example').status_code == 403
    assert post(browser(), '/api/mind/companion', {'message': 'hi'}).status_code == 401


def test_the_benchmark_runs_and_the_trend_is_rarely_the_opposite_of_the_diary():
    r = mind_bench.run(300, 3)
    assert r['direction_matches'] > 0.5 and r['direction_opposite'] < 0.05 and r['days_within_one_point'] > 0.95
    assert r['same_rule_on_the_diary_itself'] > r['direction_matches']
