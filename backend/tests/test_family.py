"""Phase 17: families of up to five (flag family). Adults join by invite; a parent makes child profiles, opens them on
their own device or gives the child's device a one-time code; children never reach the adult areas; a shared shopping
list and a week of meals; what each adult chooses to show the others; the Family plan gives everyone Premium."""
import uuid
from datetime import timedelta

import pytest

import database, models
from services import account_mail, family as fam
from tests.client import client
from tests.test_coaching import account
from tests.test_web_gateway import browser, post, signed_up
from timeutil import utcnow

F = '/api/v1/family'
YEAR = utcnow().year


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setenv('FEATURE_FAMILY', 'true')
    with database.SessionLocal() as db:   # the per-address limits (code tries) would otherwise count across runs
        db.query(models.RateBucket).delete(synchronize_session=False); db.commit()


def named(uid, name):
    with database.SessionLocal() as db:
        profile = db.query(models.UserProfile).filter_by(user_id=uid).first()
        if profile: profile.display_name = name
        else: db.add(models.UserProfile(user_id=uid, display_name=name))
        db.commit()


def family(name='The Rao family'):
    uid, h = account(); named(uid, 'Priya')
    r = client.post(F, headers=h, json={'name': name}); assert r.status_code == 201, r.text
    return uid, h


def invite(h):
    r = client.post(f'{F}/invites', headers=h); assert r.status_code == 201, r.text
    return r.json()['code']


def adult(owner_h, name='Ravi'):
    uid, h = account(); named(uid, name)
    r = client.post(f'{F}/join', headers=h, json={'code': invite(owner_h)}); assert r.status_code == 200, r.text
    return uid, h


def child(h, name='Anika', age=9):
    r = client.post(f'{F}/children', headers=h, json={'name': name, 'birth_year': YEAR - age, 'consent': True}); assert r.status_code == 201, r.text
    cid = r.json()['id']
    tokens = client.post(f'{F}/children/{cid}/session', headers=h).json()
    return cid, {'Authorization': 'Bearer ' + tokens['access_token']}


def overview(h):
    return client.get(F, headers=h).json()


def person(data, uid):
    return next(m for m in data['members'] if m['id'] == uid)


# ── The family and who is in it ─────────────────────────────────────────────────────────────────────────

def test_off_by_default(monkeypatch):
    monkeypatch.delenv('FEATURE_FAMILY')
    assert client.get(F, headers=account()[1]).status_code == 404


def test_starting_a_family_needs_a_verified_adult_and_only_one_family_each():
    uid, h = account()
    assert overview(h)['family'] is None and overview(h)['can_create']
    assert client.post(F, headers=account(verified=False)[1], json={'name': 'Us'}).status_code == 403
    assert client.post(F, headers=h, json={'name': '   '}).status_code == 422
    assert client.post(F, headers=h, json={'name': 'The Rao family'}).status_code == 201
    assert client.post(F, headers=h, json={'name': 'Again'}).status_code == 409
    data = overview(h)
    assert data['family']['name'] == 'The Rao family' and data['family']['owner'] and data['me']['role'] == 'owner' and data['family']['max'] == 5


def test_adults_join_by_a_one_time_invite_until_five():
    owner, h = family()
    code = invite(h)
    other, oh = account(); named(other, 'Ravi')
    preview = client.get(f'{F}/invites/{code}', headers=oh).json()
    assert preview['family'] == 'The Rao family' and preview['from'] == 'Priya' and preview['size'] == 1 and not preview['in_a_family']
    assert client.post(f'{F}/join', headers=oh, json={'code': code.lower()}).status_code == 200
    assert client.post(f'{F}/join', headers=account()[1], json={'code': code}).status_code == 404       # used once
    assert [m['name'] for m in overview(h)['members']] == ['Priya', 'Ravi']
    for name in ('Meena', 'Kiran', 'Dev'): adult(h, name)
    assert overview(h)['family']['size'] == 5 and not overview(h)['can_invite']
    assert client.post(f'{F}/invites', headers=h).status_code == 409
    assert client.post(f'{F}/children', headers=h, json={'name': 'Late', 'birth_year': YEAR - 8, 'consent': True}).status_code == 409


def test_an_old_invite_cannot_fill_a_family_past_five():
    owner, h = family(); spare = invite(h)
    for name in ('A', 'B', 'C', 'D'): adult(h, name)
    assert client.post(f'{F}/join', headers=account()[1], json={'code': spare}).status_code == 409


def test_an_expired_invite_is_refused():
    owner, h = family(); code = invite(h)
    with database.SessionLocal() as db:
        db.query(models.FamilyInvite).filter_by(code_hash=fam.digest(code)).update({'expires_at': utcnow() - timedelta(minutes=1)}); db.commit()
    assert client.post(f'{F}/join', headers=account()[1], json={'code': code}).status_code == 404


def test_the_owner_renames_and_removes_adults_others_cannot():
    owner, h = family(); ravi, rh = adult(h)
    assert client.put(F, headers=rh, json={'name': 'Mine now'}).status_code == 403
    assert client.delete(f'{F}/members/{owner}', headers=rh).status_code == 403
    assert client.put(F, headers=h, json={'name': 'Raos'}).json()['family']['name'] == 'Raos'
    assert client.delete(f'{F}/members/{ravi}', headers=h).status_code == 200
    assert overview(rh)['family'] is None


# ── Child profiles ──────────────────────────────────────────────────────────────────────────────────────

def test_a_parent_makes_a_child_profile_with_consent_and_an_age_from_3_to_17():
    owner, h = family()
    bad = lambda **b: client.post(f'{F}/children', headers=h, json={'name': 'Anika', 'birth_year': YEAR - 9, 'consent': True, **b}).status_code
    assert bad(consent=False) == 422 and bad(birth_year=YEAR - 1) == 422 and bad(birth_year=YEAR - 30) == 422
    cid, ch = child(h)
    with database.SessionLocal() as db:
        user = db.get(models.User, cid); member = db.get(models.FamilyMember, cid)
        assert user.is_minor and user.hashed_password is None and user.email.endswith('@' + fam.CHILD_DOMAIN)
        assert member.role == 'child' and member.managed_by == owner and member.consent_at is not None
    me = client.get('/api/v1/auth/me', headers=ch).json()
    assert me['is_minor'] is True
    data = overview(ch)
    assert data['me']['child'] and not data['can_invite'] and not data['can_add_child']
    parent_view = person(overview(h), cid)
    assert parent_view['child'] and parent_view['manage'] and parent_view['age'] == 9
    assert set(parent_view['week']) == {'days_with_meals', 'active_minutes', 'water_average_ml', 'sleep'}    # habits, never calories or weight


def test_children_never_reach_the_adult_areas_or_buy_anything(monkeypatch):
    monkeypatch.setenv('FEATURE_EXPERTS', 'true'); monkeypatch.setenv('FEATURE_BILLING', 'true'); monkeypatch.setenv('FEATURE_SOCIAL_FEED', 'true')
    owner, h = family(); cid, ch = child(h)
    for path in ('/api/v1/experts', '/api/v1/social/me', '/api/v1/communities', '/api/v1/events', '/api/v1/challenges', '/api/v1/coach-clients'):
        r = client.get(path, headers=ch)
        assert r.status_code == 403 and 'for adults' in r.text, (path, r.status_code)
    assert client.get('/api/v1/experts', headers=h).status_code == 200           # adults are not affected
    assert client.post('/api/v1/subscriptions/checkout', headers=ch, json={'plan': 'premium_monthly'}).status_code == 403
    for path, body in ((F, {'name': 'x'}), (f'{F}/invites', None), (f'{F}/children', {'name': 'x', 'birth_year': YEAR - 5, 'consent': True}),
                       (f'{F}/meals', {'day': utcnow().date().isoformat(), 'slot': 'dinner', 'title': 'Dal'}), (f'{F}/leave', None)):
        r = client.post(path, headers=ch, json=body)
        assert r.status_code in (403, 409), (path, r.status_code)
    assert client.delete('/api/v1/users/account', headers=ch).status_code == 403   # only a parent removes a child profile
    assert client.post('/api/v1/auth/google/link', headers=ch, json={'credential': 'x' * 40}).status_code == 403   # no sign-in of their own


def test_only_the_childs_parent_or_the_owner_opens_or_removes_a_child_profile():
    owner, h = family(); ravi, rh = adult(h)
    cid, _ = child(rh, 'Kabir', 7)                                  # Ravi's child
    meena, mh = adult(h, 'Meena')
    assert client.post(f'{F}/children/{cid}/session', headers=mh).status_code == 404
    assert 'week' not in person(overview(mh), cid)
    assert client.post(f'{F}/children/{cid}/session', headers=h).status_code == 200    # the owner can
    assert client.delete(f'{F}/members/{cid}', headers=mh).status_code == 403
    assert client.delete(f'{F}/members/{cid}', headers=rh).status_code == 200
    with database.SessionLocal() as db:
        assert not db.get(models.User, cid).is_active and db.get(models.FamilyMember, cid) is None


def test_a_one_time_code_opens_the_childs_profile_on_their_own_device():
    owner, h = family(); cid, _ = child(h, 'Anika')
    code = client.post(f'{F}/children/{cid}/code', headers=h).json()['code']
    assert len(code) == 6 and code.isdigit()
    assert client.post(f'{F}/code', json={'name': 'Someone', 'code': code}).status_code == 400
    r = client.post(f'{F}/code', json={'name': ' anika ', 'code': code}); assert r.status_code == 200, r.text
    assert client.get('/api/v1/auth/me', headers={'Authorization': 'Bearer ' + r.json()['access_token']}).json()['id'] == cid
    assert client.post(f'{F}/code', json={'name': 'Anika', 'code': code}).status_code == 400          # once
    late = client.post(f'{F}/children/{cid}/code', headers=h).json()['code']
    with database.SessionLocal() as db:
        db.query(models.FamilyCode).filter_by(child_id=cid).update({'expires_at': utcnow() - timedelta(seconds=1)}); db.commit()
    assert client.post(f'{F}/code', json={'name': 'Anika', 'code': late}).status_code == 400


def test_child_profiles_never_get_email(monkeypatch):
    sent = []
    monkeypatch.setattr(account_mail, 'outbox', lambda: sent.append(1) or None)
    from email.message import EmailMessage
    message = EmailMessage(); message['To'] = f'x@{fam.CHILD_DOMAIN}'; message.set_content('hi')
    account_mail.send(message)
    assert sent == []


# ── Sharing between adults ──────────────────────────────────────────────────────────────────────────────

def test_adults_see_only_what_each_chose_to_share():
    owner, h = family(); ravi, rh = adult(h); meena, mh = adult(h, 'Meena')
    assert 'shared' not in person(overview(rh), owner)
    r = client.put(f'{F}/shares/{ravi}', headers=h, json={'diary': True, 'sleep': True}); assert r.status_code == 200
    assert person(r.json(), ravi)['i_share'] == {'diary': True, 'workouts': False, 'weight': False, 'sleep': True}
    seen = person(overview(rh), owner)['shared']
    assert 'diary' in seen and 'sleep' in seen and 'workouts' not in seen and 'weight' not in seen
    assert 'shared' not in person(overview(mh), owner)                      # Meena was not chosen
    cid, _ = child(h)
    assert client.put(f'{F}/shares/{cid}', headers=h, json={'diary': True}).status_code == 404
    assert client.put(f'{F}/shares/{ravi}', headers=h, json={}).status_code == 200
    assert 'shared' not in person(overview(rh), owner)


# ── The shopping list ───────────────────────────────────────────────────────────────────────────────────

def test_the_shopping_list_is_shared_merges_repeats_and_children_can_help():
    owner, h = family(); ravi, rh = adult(h); cid, ch = child(h)
    assert client.post(f'{F}/list', headers=h, json={'name': 'Toor dal', 'amount': '1 kg'}).status_code == 201
    client.post(f'{F}/list', headers=rh, json={'name': 'toor  DAL', 'amount': '2 kg'})                       # same item: one line
    r = client.post(f'{F}/list/bulk', headers=rh, json={'items': [{'name': 'Milk', 'amount': '2 l'}, {'name': 'Bananas'}, {'name': ' '}]})
    assert r.json()['added'] == 2
    items = {i['name']: i for i in client.get(f'{F}/list', headers=ch).json()['items']}
    assert set(items) == {'Toor dal', 'Milk', 'Bananas'} and items['Toor dal']['amount'] == '2 kg' and items['Milk']['added_by'] == 'Ravi'
    ticked = client.put(f'{F}/list/{items["Milk"]["id"]}', headers=ch, json={'checked': True}).json()['items']
    assert next(i for i in ticked if i['name'] == 'Milk')['checked_by'] == 'Anika'
    assert client.post(f'{F}/list', headers=ch, json={'name': 'Ice cream'}).status_code == 201
    assert client.delete(f'{F}/list/{items["Bananas"]["id"]}', headers=ch).status_code == 403              # not theirs
    assert client.post(f'{F}/list/clear', headers=ch).status_code == 403
    left = client.post(f'{F}/list/clear', headers=h).json()['items']
    assert {i['name'] for i in left} == {'Toor dal', 'Bananas', 'Ice cream'} and overview(h)['list_open'] == 3
    other_owner, oh = family('Others')
    assert client.put(f'{F}/list/{items["Bananas"]["id"]}', headers=oh, json={'checked': True}).status_code == 404


# ── The week of meals ───────────────────────────────────────────────────────────────────────────────────

def test_a_week_of_meals_with_a_cook_and_its_shopping():
    owner, h = family(); ravi, rh = adult(h)
    monday = utcnow().date() - timedelta(days=utcnow().date().weekday())
    day = (monday + timedelta(days=2)).isoformat()
    meal = {'day': day, 'slot': 'dinner', 'title': 'Rajma chawal', 'cook_id': ravi,
            'ingredients': [{'name': 'Rajma', 'amount': '250 g'}, {'name': 'Rice', 'amount': '500 g'}]}
    r = client.post(f'{F}/meals', headers=h, json=meal); assert r.status_code == 201, r.text
    week = r.json()
    assert week['start'] == monday.isoformat() and len(week['days']) == 7 and week['slots'] == ['breakfast', 'lunch', 'dinner', 'snack']
    dish = week['meals'][0]
    assert dish['cook']['name'] == 'Ravi' and dish['added_by'] == 'Priya' and len(dish['ingredients']) == 2
    with database.SessionLocal() as db:
        assert db.query(models.ScheduledNotification).filter_by(user_id=ravi, type='family').count() <= 1   # pushed only when Ravi turned push on
    assert client.post(f'{F}/meals', headers=h, json={**meal, 'cook_id': account()[0]}).status_code == 422   # cooks come from the family
    assert client.post(f'{F}/meals', headers=h, json={**meal, 'slot': 'brunch'}).status_code == 422
    assert client.post(f'{F}/meals/{dish["id"]}/to-list', headers=rh).json()['added'] == 2
    assert {i['name'] for i in client.get(f'{F}/list', headers=h).json()['items']} == {'Rajma', 'Rice'}
    moved = client.put(f'{F}/meals/{dish["id"]}', headers=rh, json={**meal, 'slot': 'lunch', 'cook_id': owner}).json()['meals'][0]
    assert moved['slot'] == 'lunch' and moved['cook']['name'] == 'Priya'
    assert client.get(f'{F}/meals?start={(monday + timedelta(days=7)).isoformat()}', headers=h).json()['meals'] == []
    assert client.delete(f'{F}/meals/{dish["id"]}', headers=h).json()['meals'] == []


# ── Leaving, closing accounts, the export ───────────────────────────────────────────────────────────────

def test_when_the_owner_leaves_the_longest_standing_adult_runs_the_family():
    owner, h = family(); ravi, rh = adult(h); cid, _ = child(h)
    assert client.post(f'{F}/leave', headers=h).status_code == 200
    data = overview(rh)
    assert data['family']['owner'] and person(data, cid)['manage']
    with database.SessionLocal() as db:
        assert db.get(models.FamilyMember, cid).managed_by == ravi


def test_when_the_last_adult_closes_their_account_the_childrens_profiles_close_too():
    owner, h = family(); cid, _ = child(h)
    assert client.delete('/api/v1/users/account', headers=h).status_code == 200
    with database.SessionLocal() as db:
        assert not db.get(models.User, cid).is_active and db.query(models.Family).filter_by(owner_id=owner).count() == 0


def test_family_records_are_in_the_export_and_erasure_leaves_nothing():
    owner, h = family(); ravi, rh = adult(h)
    client.post(f'{F}/list', headers=rh, json={'name': 'Ghee'}); client.put(f'{F}/shares/{owner}', headers=rh, json={'weight': True})
    records = client.get('/api/v1/users/export', headers=rh).json()['account_records']
    assert records['family_membership'][0]['role'] == 'adult' and records['family_list_items_you_added'][0]['name'] == 'Ghee'
    assert records['what_you_share_in_your_family'][0]['share']['weight'] is True
    assert client.get('/api/v1/users/export', headers=h).json()['account_records']['families_you_run'][0]['name'] == 'The Rao family'
    assert client.delete('/api/v1/users/account', headers=rh).status_code == 200
    from services.account_erasure import erase_account
    with database.SessionLocal() as db:
        erase_account(db, ravi); db.commit()
        assert db.query(models.FamilyListItem).filter_by(name='Ghee').one().added_by is None     # the family keeps the item


# ── The Family plan ─────────────────────────────────────────────────────────────────────────────────────

def test_the_family_plan_gives_everyone_premium(monkeypatch):
    monkeypatch.setenv('FEATURE_BILLING', 'true')
    owner, h = family(); ravi, rh = adult(h); cid, ch = child(h)
    assert client.get('/api/v1/subscriptions/status', headers=rh).json()['premium'] is False
    with database.SessionLocal() as db:
        row = db.query(models.Subscription).filter_by(user_id=owner).first() or models.Subscription(user_id=owner)
        row.plan_id, row.status, row.currency, row.current_period_end = 'family_monthly', models.SubscriptionStatus.active, 'INR', utcnow() + timedelta(days=20)
        db.add(row); db.commit()
    for headers in (rh, ch):
        status = client.get('/api/v1/subscriptions/status', headers=headers).json()
        assert status['premium'] and status['family_covered'] and status['plan'] == 'family_member' and not status['plus']
    payer = client.get('/api/v1/subscriptions/status', headers=h).json()
    assert payer['premium'] and not payer['family_covered'] and payer['plan'] == 'family_monthly'
    assert overview(rh)['plan'] == {'covered': True, 'paid_by': 'Priya', 'you_pay': False}
    assert client.post('/api/v1/subscriptions/checkout', headers=rh, json={'plan': 'premium_monthly'}).status_code == 409
    plans = client.get('/api/v1/subscriptions/plans').json()
    assert plans['plans']['family_monthly']['name'] == 'Family' and len(plans['family_features']) == 4
    client.delete(f'{F}/members/{ravi}', headers=h)
    assert client.get('/api/v1/subscriptions/status', headers=rh).json()['premium'] is False      # out of the family, out of the plan


# ── The browser ─────────────────────────────────────────────────────────────────────────────────────────

def test_a_parent_opens_a_childs_profile_in_the_browser_and_comes_back():
    parent = browser(); email, _ = signed_up(parent)
    with database.SessionLocal() as db:
        db.query(models.User).filter_by(email=email).update({'email_verified': True}); db.commit()
    assert post(parent, '/api/family', {'name': 'Home'}).status_code == 201
    assert post(parent, '/api/family', {'name': 'Home'}, origin='https://evil.example').status_code == 403
    r = post(parent, '/api/family/children', {'name': 'Zoya', 'birth_year': YEAR - 10, 'consent': True}); assert r.status_code == 201
    cid = r.get_json()['id']
    assert parent.get('/api/family/session').get_json() == {'parent': False}
    assert post(parent, f'/api/family/children/{cid}/open', {}).get_json()['name'] == 'Zoya'
    assert parent.get('/api/account/session').get_json()['id'] == cid
    assert parent.get('/api/family/session').get_json() == {'parent': True}
    assert parent.get('/api/experts').status_code in (403, 404)
    assert post(parent, '/api/family/back', {}).status_code == 200
    assert parent.get('/api/account/session').get_json()['email'] == email
    assert post(parent, '/api/family/back', {}).status_code == 409
    assert parent.get('/api/family/../users/export').status_code == 404
    assert parent.delete('/api/family/everything', headers={'Origin': 'http://localhost'}).status_code == 404


def test_a_child_signs_in_on_their_own_device_with_the_code():
    owner, h = family(); cid, _ = child(h, 'Anika')
    code = client.post(f'{F}/children/{cid}/code', headers=h).json()['code']
    device = browser()
    assert post(device, '/api/family/code', {'name': 'Anika', 'code': '000000' if code != '000000' else '111111'}).status_code == 400
    assert post(device, '/api/family/code', {'name': 'Anika', 'code': code}).status_code == 200
    assert device.get('/api/account/session').get_json()['id'] == cid
    assert device.get('/api/family').get_json()['me']['child'] is True
