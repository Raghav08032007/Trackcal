"""Phase 9: follow-along class results and the weekly leaderboard (routers/classes.py): ranking each person's best, privacy
(handles only for public profiles, under-18s never on a board), each move's class average, and checks on what is saved."""
import uuid

import database
import models
from tests.client import client
from tests.test_adventure import account, init

CLASS = f'test-class-{uuid.uuid4().hex[:8]}'


def save(h, steps, seconds=600, cls=CLASS):
    return client.post(f'/api/v1/classes/{cls}/results', headers=h, json={'reps': sum(steps), 'seconds': seconds, 'steps': steps})


def minor(user_id):
    with database.SessionLocal() as db:
        db.get(models.User, user_id).is_minor = True; db.commit()


def handle(user_id, name, private=False):
    with database.SessionLocal() as db:
        db.add(models.SocialProfile(user_id=user_id, handle=name, display_name=name, private=private)); db.commit()


def test_saving_checks_the_moves_add_up_and_the_class_id():
    _, h = account(); init(h)
    assert client.post(f'/api/v1/classes/{CLASS}/results', headers=h, json={'reps': 30, 'seconds': 60, 'steps': [10, 10]}).status_code == 422
    assert client.post('/api/v1/classes/Bad_Id!/results', headers=h, json={'reps': 0, 'seconds': 0, 'steps': []}).status_code == 404
    assert client.post(f'/api/v1/classes/{CLASS}/results', headers=h, json={'reps': 10, 'seconds': 60, 'steps': [10], 'xp': 99}).status_code == 422


def test_the_board_ranks_each_persons_best_and_keeps_names_private():
    cls = f'board-{uuid.uuid4().hex[:8]}'
    (a, ha), (b, hb), (c, hc), (kid, hk) = account(), account(), account(), account()
    handle(a, f'ann{uuid.uuid4().hex[:6]}'); handle(b, f'bob{uuid.uuid4().hex[:6]}', private=True); minor(kid)
    assert save(ha, [10, 20], cls=cls).status_code == 200 and save(ha, [12, 22], cls=cls).status_code == 200   # her best: 34
    save(hb, [15, 25], cls=cls); save(hc, [5, 5], cls=cls); save(hk, [30, 30], cls=cls)
    got = client.get(f'/api/v1/classes/{cls}/board', headers=hc).json()
    assert [row['reps'] for row in got['top']] == [40, 34, 10] and got['people'] == 3          # one row each, the child left out
    names = [row['name'] for row in got['top']]
    assert names[0] == 'A TrackCal member' and names[1].startswith('@ann') and names[2] == 'You'   # a private profile stays anonymous
    assert got['you'] == {'reps': 10, 'minutes': 10.0, 'place': 3, 'beat_percent': 0}
    assert got['step_avg'] == [round((10 + 12 + 15 + 5 + 30) / 5), round((20 + 22 + 25 + 5 + 30) / 5)]
    mine = client.get(f'/api/v1/classes/{cls}/board', headers=ha).json()['you']
    assert mine['place'] == 2 and mine['beat_percent'] == 50
    d, hd = account(); save(hd, [5, 5], cls=cls)                                                # a tie with C on reps and time
    tied = client.get(f'/api/v1/classes/{cls}/board', headers=hc).json()
    assert [(row['rank'], row['you']) for row in tied['top']][2:] == [(3, True), (3, False)] and tied['you']['place'] == 3
    child = client.get(f'/api/v1/classes/{cls}/board', headers=hk).json()
    assert child['top'] == [] and child['public'] is False and child['you']['reps'] == 60 and child['you']['place'] is None


def test_the_gateway_allows_only_board_and_results():
    from tests.client import app
    c = app.test_client()
    assert c.get('/api/classes/x/../admin').status_code == 404
    assert c.delete('/api/classes/core-10/results').status_code in (404, 405)
    assert c.get('/api/classes/core-10/board').status_code == 401                              # signed in only
