"""Phase 16: human coaches, dietitians and yoga teachers (flag experts). An operator approves each profile; members
book and pay through Razorpay (faked here, every signature checked for real); TrackCal keeps the commission; refunds
follow the cancellation rules; chat only between an expert and their members; reviews after a session; payouts."""
import hashlib
import hmac
import json
import uuid
from datetime import timedelta

import pytest

import database, models
from routers import experts
from services import billing
from tests.client import client
from tests.test_billing_plus import KEY_SECRET, Gateway, SELLER, WEBHOOK_SECRET, sign
from tests.test_coaching import account
from tests.test_web_gateway import browser, post, signed_up
from timeutil import utcnow

E = '/api/v1/experts'


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setenv('FEATURE_EXPERTS', 'true'); monkeypatch.setenv('FEATURE_BILLING', 'true'); monkeypatch.delenv('COACH_COMMISSION_PERCENT', raising=False)
    monkeypatch.setenv('RAZORPAY_WEBHOOK_SECRET', WEBHOOK_SECRET)
    for key, value in SELLER.items(): monkeypatch.setenv(key, value)


@pytest.fixture
def gw(monkeypatch):
    fake = Gateway(); monkeypatch.setattr(billing, 'gateway', lambda: fake)
    return fake


def admin():
    uid, h = account()
    with database.SessionLocal() as db:
        db.get(models.User, uid).role = models.UserRole.admin; db.commit()
    return uid, h


APPLICATION = {'name': 'Meera Iyer', 'kind': 'dietitian', 'headline': 'Indian food, diabetes and PCOS, made simple',
               'bio': 'Registered dietitian. I help people eat home food they enjoy while managing blood sugar and weight.',
               'specialties': ['diabetes', 'pcos'], 'languages': ['en', 'ta'], 'years': 8, 'credentials': 'MSc Food and Nutrition; Registered Dietitian',
               'registration': 'IDA-RD-12345', 'price': 49900, 'session_minutes': 45, 'meeting_link': 'https://meet.example.com/meera', 'payout_upi': 'meera@okbank'}


def expert(price=49900, boss=None, **changes):
    uid, h = account()
    r = client.put(f'{E}/me', headers=h, json={**APPLICATION, 'price': price, **changes}); assert r.status_code == 200, r.text
    _, boss = boss or admin()
    assert client.post(f'{E}/admin/applications/{uid}', headers=boss, json={'decision': 'approve'}).status_code == 200
    return uid, h


def publish(h, days=3, minutes=45):
    start = (utcnow() + timedelta(days=days)).replace(second=0, microsecond=0).isoformat() + '+00:00'
    r = client.post('/api/v1/coaching/slots', headers=h, json={'starts_at': start, 'minutes': minutes}); assert r.status_code == 201, r.text
    with database.SessionLocal() as db:      # past the day Premium members get first pick of new times
        db.get(models.CoachSlot, r.json()['id']).published_at = utcnow() - timedelta(days=2); db.commit()
    return r.json()['id']


def book(h, slot_id, **share):
    return client.post(f'{E}/bookings', headers=h, json={'slot_id': slot_id, 'share': share})


def pay(h, started, payment_id=None):
    payment_id = payment_id or 'pay_' + uuid.uuid4().hex[:14]
    order = started['order_id']
    r = client.post(f'{E}/bookings/verify', headers=h, json={'razorpay_order_id': order, 'razorpay_payment_id': payment_id, 'razorpay_signature': sign(order, payment_id)})
    assert r.status_code == 200, r.text
    return r.json()['booking'], payment_id


def booked(member_h, slot_id, **share):
    started = book(member_h, slot_id, **share); assert started.status_code == 201, started.text
    return pay(member_h, started.json())


def shift(slot_id, hours):
    """Move a slot in time (sessions are published in the future; tests need past ones)."""
    with database.SessionLocal() as db:
        s = db.get(models.CoachSlot, slot_id); s.starts_at += timedelta(hours=hours); s.ends_at += timedelta(hours=hours); db.commit()


def hook(event, payload):
    raw = json.dumps({'event': event, 'payload': payload}).encode()
    return client.post('/api/v1/billing/webhook', content=raw, headers={'Content-Type': 'application/json', 'X-Razorpay-Event-Id': 'evt_' + uuid.uuid4().hex,
                                                                         'X-Razorpay-Signature': hmac.new(WEBHOOK_SECRET.encode(), raw, hashlib.sha256).hexdigest()})


def mine(h):
    return {b['id']: b for b in client.get(f'{E}/bookings', headers=h).json()['bookings']}


# ── Profiles and the operator's check ───────────────────────────────────────────────────────────────────

def test_off_by_default(monkeypatch):
    monkeypatch.delenv('FEATURE_EXPERTS')
    assert client.get(E, headers=account()[1]).status_code == 404


def test_an_application_waits_for_the_operator_then_appears_with_its_badge():
    uid, h = account()
    assert client.put(f'{E}/me', headers=account(verified=False)[1], json=APPLICATION).status_code == 403
    r = client.put(f'{E}/me', headers=h, json=APPLICATION)
    assert r.status_code == 200 and r.json()['profile']['status'] == 'pending' and r.json()['can_publish'] is False
    assert uid not in [e['id'] for e in client.get(E, headers=h).json()['experts']]
    assert client.get(f'{E}/{uid}', headers=h).status_code == 404
    _, someone = account()
    assert client.get(f'{E}/admin/applications', headers=someone).status_code == 403
    _, boss = admin()
    queue = client.get(f'{E}/admin/applications', headers=boss).json()['applications']
    assert any(a['id'] == uid and a['registration'] == 'IDA-RD-12345' for a in queue)
    assert client.post(f'{E}/admin/applications/{uid}', headers=boss, json={'decision': 'reject'}).status_code == 422   # a reason is required
    assert client.post(f'{E}/admin/applications/{uid}', headers=boss, json={'decision': 'approve'}).json() == {'status': 'approved'}
    with database.SessionLocal() as db: assert db.get(models.User, uid).role == models.UserRole.professional
    listed = next(e for e in client.get(E, headers=someone).json()['experts'] if e['id'] == uid)
    assert listed['verified'] and listed['name'] == 'Meera Iyer' and listed['price'] == 49900 and 'email' not in str(listed) and 'payout' not in str(listed)
    page = client.get(f'{E}/{uid}', headers=someone).json()
    assert page['expert']['registration_checked'] is True and 'IDA-RD' not in str(page) and 'meet.example' not in str(page)   # the link is for booked members only
    assert client.get(f'{E}?kind=coach', headers=someone).json()['experts'] == [] or uid not in [e['id'] for e in client.get(f'{E}?kind=coach', headers=someone).json()['experts']]
    assert uid in [e['id'] for e in client.get(f'{E}?specialty=pcos&language=ta', headers=someone).json()['experts']]
    assert uid not in [e['id'] for e in client.get(f'{E}?language=fr', headers=someone).json()['experts']]


def test_changing_what_was_checked_sends_the_profile_back_for_review():
    uid, h = expert()
    assert client.put(f'{E}/me', headers=h, json={**APPLICATION, 'headline': 'A new headline for my page'}).json()['profile']['status'] == 'approved'
    assert client.put(f'{E}/me', headers=h, json={**APPLICATION, 'registration': 'IDA-RD-99999'}).json()['profile']['status'] == 'pending'


def test_profiles_are_checked():
    _, h = account()
    for wrong in ({'price': 5000}, {'price': 49950}, {'meeting_link': 'http://meet.example.com/x'}, {'meeting_link': 'javascript:alert(1)'},
                  {'specialties': ['magic']}, {'languages': []}, {'payout_upi': 'not a upi'}, {'kind': 'doctor'}, {'session_minutes': 50}):
        assert client.put(f'{E}/me', headers=h, json={**APPLICATION, **wrong}).status_code == 422, wrong


def test_a_paused_expert_takes_no_new_bookings():
    uid, h = expert()
    slot = publish(h)
    assert client.post(f'{E}/me/pause', headers=h, json={'paused': True}).json()['profile']['status'] == 'paused'
    assert uid not in [e['id'] for e in client.get(E, headers=h).json()['experts']]
    assert book(account()[1], slot).status_code == 409


# ── Booking and paying ───────────────────────────────────────────────────────────────────────────────

def test_a_paid_session_is_held_paid_confirmed_invoiced_and_shared_as_chosen(gw):
    coach_id, ch = expert()
    slot = publish(ch)
    member_id, mh = account()
    started = book(mh, slot, diary=True, weight=True)
    assert started.status_code == 201
    data = started.json()
    assert data['amount'] == 49900 and data['currency'] == 'INR' and data['booking']['status'] == 'pending_payment' and data['booking']['meeting_link'] is None
    assert book(account()[1], slot).status_code == 409                        # held while this member pays
    bad = client.post(f'{E}/bookings/verify', headers=mh, json={'razorpay_order_id': data['order_id'], 'razorpay_payment_id': 'pay_forged0001', 'razorpay_signature': '0' * 64})
    assert bad.status_code == 400
    assert client.post(f'{E}/bookings/verify', headers=account()[1], json={'razorpay_order_id': data['order_id'], 'razorpay_payment_id': 'pay_x00001',
                                                                            'razorpay_signature': sign(data['order_id'], 'pay_x00001')}).status_code == 404   # not their order
    booking, payment_id = pay(mh, data)
    assert booking['status'] == 'confirmed' and booking['paid'] and booking['meeting_link'] == 'https://meet.example.com/meera'
    with database.SessionLocal() as db:
        row = db.get(models.CoachBooking, booking['id'])
        assert row.commission_minor == 7485                                     # 15 % of ₹499
        payment = db.get(models.Payment, row.payment_id)
        assert payment.kind == 'session' and payment.amount_cents == 49900 and payment.user_id == member_id
        invoice = db.query(models.Invoice).filter_by(payment_id=payment.id).one()
        assert invoice.description == 'Session with a TrackCal expert' and invoice.tax_mode == 'intra' and invoice.total_minor == 49900
        link = db.query(models.CoachClient).filter_by(coach_id=coach_id, client_id=member_id, status='active').one()
        assert link.share == {'diary': True, 'workouts': False, 'weight': True}
    # the webhook arriving afterwards changes nothing
    assert hook('order.paid', {'payment': {'entity': {'id': payment_id, 'order_id': data['order_id'], 'amount': 49900, 'currency': 'INR'}}}).status_code == 200
    with database.SessionLocal() as db: assert db.query(models.Payment).filter_by(external_payment_id=payment_id).count() == 1
    hosting = mine(ch)[booking['id']]
    assert hosting['hosting'] and hosting['member']['name'] == 'Test member' and hosting['earning'] == 42415
    shared = client.get(f'{E}/clients', headers=ch).json()['clients']
    assert [c['client_id'] for c in shared] == [member_id] and 'diary' in shared[0] and 'workouts' not in shared[0]


def test_the_webhook_alone_confirms_a_session_when_the_browser_closed(gw):
    _, ch = expert(); slot = publish(ch); _, mh = account()
    data = book(mh, slot).json()
    assert hook('order.paid', {'payment': {'entity': {'id': 'pay_hook000001', 'order_id': data['order_id'], 'amount': 49900, 'currency': 'INR'}}}).status_code == 200
    assert mine(mh)[data['booking']['id']]['status'] == 'confirmed'


def test_a_free_expert_is_booked_at_once_without_razorpay(gw):
    coach_id, ch = expert(price=0)
    slot = publish(ch)
    r = book(account()[1], slot)
    assert r.status_code == 201 and r.json()['booking']['status'] == 'confirmed' and 'order_id' not in r.json() and gw.orders == []


def test_an_unpaid_hold_runs_out_and_a_late_payment_is_refunded_in_full(gw):
    _, ch = expert(); slot = publish(ch)
    _, slow = account(); _, quick = account()
    late = book(slow, slot).json()
    with database.SessionLocal() as db:
        db.get(models.CoachBooking, late['booking']['id']).hold_until = utcnow() - timedelta(minutes=1); db.commit()
    taken, _ = booked(quick, slot)
    assert taken['status'] == 'confirmed'
    booking, payment_id = pay(slow, late)
    assert booking['status'] == 'cancelled' and booking['cancelled_by'] == 'system' and booking['refunded'] == 49900
    assert gw.refunds == [(payment_id, 49900)]
    with database.SessionLocal() as db:
        payment = db.query(models.Payment).filter_by(external_payment_id=payment_id).one()
        assert db.query(models.Invoice).filter_by(payment_id=payment.id, kind='credit_note').one().total_minor == 49900


def test_without_payments_configured_nothing_is_held(monkeypatch):
    monkeypatch.setattr(billing, 'gateway', lambda: None)
    _, ch = expert(); slot = publish(ch)
    assert book(account()[1], slot).status_code == 503
    assert book(account()[1], slot).status_code == 503                         # the time was not held by the first try


def test_paid_sessions_cannot_go_round_the_old_booking_and_cancel_paths(gw):
    _, ch = expert(); slot = publish(ch); _, mh = account()
    assert client.post('/api/v1/coaching/bookings', headers=mh, json={'slot_id': slot}).status_code == 409
    booking, _ = booked(mh, slot)
    assert client.delete(f'/api/v1/coaching/bookings/{booking["id"]}', headers=mh).status_code == 409
    assert client.patch(f'/api/v1/coaching/bookings/{booking["id"]}', headers=mh, json={'slot_id': publish(ch, 4)}).status_code == 409


# ── Cancelling, moving ───────────────────────────────────────────────────────────────────────────────

def test_cancelling_in_time_refunds_and_frees_the_time(gw):
    _, ch = expert(); slot = publish(ch); _, mh = account()
    booking, payment_id = booked(mh, slot)
    assert mine(mh)[booking['id']]['refund_if_cancelled'] is True
    r = client.post(f'{E}/bookings/{booking["id"]}/cancel', headers=mh)
    assert r.json() == {'status': 'cancelled', 'refunded': 49900} and gw.refunds == [(payment_id, 49900)]
    assert booked(account()[1], slot)[0]['status'] == 'confirmed'
    assert client.post(f'{E}/bookings/{booking["id"]}/cancel', headers=mh).status_code == 409


def test_cancelling_late_keeps_the_payment_and_the_expert_is_paid(gw):
    _, ch = expert(); slot = publish(ch); _, mh = account()
    booking, _ = booked(mh, slot)
    shift(slot, -(3 * 24 - 2))                                                  # now two hours away
    assert mine(mh)[booking['id']]['refund_if_cancelled'] is False and mine(mh)[booking['id']]['can_move'] is False
    assert client.post(f'{E}/bookings/{booking["id"]}/cancel', headers=mh).json() == {'status': 'cancelled', 'refunded': 0}
    assert gw.refunds == []
    assert mine(ch)[booking['id']]['status'] == 'cancelled_late' and mine(ch)[booking['id']]['earning'] == 42415


def test_when_the_expert_cancels_the_member_always_gets_the_money_back(gw):
    _, ch = expert(); slot = publish(ch); _, mh = account()
    booking, payment_id = booked(mh, slot)
    shift(slot, -(3 * 24 - 2))
    assert client.post(f'{E}/bookings/{booking["id"]}/cancel', headers=ch).json()['refunded'] == 49900
    assert mine(mh)[booking['id']]['cancelled_by'] == 'expert'
    with database.SessionLocal() as db: assert db.get(models.CoachSlot, slot).active is False
    assert client.post(f'{E}/bookings/{booking["id"]}/cancel', headers=account()[1]).status_code == 404


def test_a_session_moves_to_another_time_with_the_same_expert_only(gw):
    _, ch = expert(); first = publish(ch); later = publish(ch, 5)
    _, other_h = expert(boss=admin()); elsewhere = publish(other_h)
    _, mh = account()
    booking, _ = booked(mh, first)
    assert client.post(f'{E}/bookings/{booking["id"]}/move', headers=mh, json={'slot_id': elsewhere}).status_code == 409
    moved = client.post(f'{E}/bookings/{booking["id"]}/move', headers=mh, json={'slot_id': later})
    assert moved.status_code == 200 and moved.json()['booking']['slot_id'] == later and moved.json()['booking']['price'] == 49900
    assert booked(account()[1], first)[0]['status'] == 'confirmed'               # the old time is free again


# ── Chat ─────────────────────────────────────────────────────────────────────────────────────────────

def test_chat_opens_with_a_session_and_stays_between_the_two(gw):
    coach_id, ch = expert(); slot = publish(ch)
    member_id, mh = account(); _, stranger = account()
    path = f'{E}/threads/{coach_id}/{member_id}'
    assert client.post(path, headers=mh, json={'body': 'Hello!'}).status_code == 404       # no session yet
    booked(mh, slot)
    assert client.post(path, headers=mh, json={'body': '  Hello! I eat mostly rice and dal.  '}).status_code == 201
    assert client.post(path, headers=mh, json={'body': '   '}).status_code == 422
    assert client.post(path, headers=mh, json={'body': 'x' * 2001}).status_code == 422
    assert client.post(path, headers=stranger, json={'body': 'hi'}).status_code == 404
    assert client.get(path, headers=stranger).status_code == 404
    inbox = client.get(f'{E}/threads', headers=ch).json()['threads']
    assert inbox[0]['client_id'] == member_id and inbox[0]['unread'] == 1 and inbox[0]['role'] == 'member' and inbox[0]['last']['body'] == 'Hello! I eat mostly rice and dal.'
    thread = client.get(path, headers=ch).json()
    assert thread['name'] == 'Test member' and thread['messages'][0]['mine'] is False
    assert client.get(f'{E}/threads', headers=ch).json()['threads'][0]['unread'] == 0
    assert client.post(path, headers=ch, json={'body': 'Lovely. Bring a 3-day food diary.'}).status_code == 201
    seen = client.get(path, headers=mh).json()
    assert [m['mine'] for m in seen['messages']] == [True, False] and seen['messages'][0]['read'] is True and seen['role'] == 'expert'


# ── After the session: reviews, reports, payouts ─────────────────────────────────────────────────────

def test_a_member_rates_a_session_once_after_it_ends_and_the_operator_can_hide_abuse(gw):
    coach_id, ch = expert(); slot = publish(ch); _, mh = account()
    booking, _ = booked(mh, slot)
    assert client.post(f'{E}/bookings/{booking["id"]}/review', headers=mh, json={'rating': 5}).status_code == 409
    shift(slot, -(3 * 24 + 1))
    assert mine(mh)[booking['id']]['can_review'] is True
    assert client.post(f'{E}/bookings/{booking["id"]}/review', headers=ch, json={'rating': 5}).status_code == 409    # not the expert
    assert client.post(f'{E}/bookings/{booking["id"]}/review', headers=mh, json={'rating': 6}).status_code == 422
    assert client.post(f'{E}/bookings/{booking["id"]}/review', headers=mh, json={'rating': 4, 'text': 'Practical advice.'}).status_code == 201
    assert client.post(f'{E}/bookings/{booking["id"]}/review', headers=mh, json={'rating': 1}).status_code == 409
    page = client.get(f'{E}/{coach_id}', headers=mh).json()
    assert page['expert']['rating'] == 4.0 and page['expert']['reviews'] == 1 and page['expert']['sessions'] == 1
    assert page['reviews'][0]['text'] == 'Practical advice.' and page['reviews'][0]['by'] == 'Test'
    _, boss = admin()
    assert client.post(f'{E}/admin/reviews/{page["reviews"][0]["id"]}/hide', headers=boss).status_code == 200
    assert client.get(f'{E}/{coach_id}', headers=mh).json()['reviews'] == []


def test_a_reported_session_waits_for_the_operator_who_can_refund_it(gw):
    _, ch = expert(); slot = publish(ch); _, mh = account()
    booking, payment_id = booked(mh, slot)
    assert client.post(f'{E}/bookings/{booking["id"]}/report', headers=mh, json={'reason': 'The expert never joined'}).status_code == 409   # not started
    shift(slot, -(3 * 24 + 1))
    assert client.post(f'{E}/bookings/{booking["id"]}/report', headers=mh, json={'reason': 'The expert never joined the call.'}).json()['booking']['disputed'] is True
    assert client.post(f'{E}/bookings/{booking["id"]}/report', headers=mh, json={'reason': 'Again, please'}).status_code == 409
    shift(slot, -48)
    assert {s['id']: s['state'] for s in client.get(f'{E}/earnings', headers=ch).json()['sessions']}[booking['id']] == 'disputed'
    _, boss = admin()
    assert booking['id'] not in str(client.get(f'{E}/admin/payouts', headers=boss).json())
    assert any(d['id'] == booking['id'] for d in client.get(f'{E}/admin/disputes', headers=boss).json()['disputes'])
    assert client.post(f'{E}/admin/disputes/{booking["id"]}', headers=boss, json={'decision': 'refund'}).json() == {'outcome': 'refunded', 'refunded': 49900}
    assert gw.refunds == [(payment_id, 49900)]
    assert {s['id']: s['state'] for s in client.get(f'{E}/earnings', headers=ch).json()['sessions']}[booking['id']] == 'refunded'


def test_earnings_become_due_after_the_report_window_and_the_operator_records_the_payout(gw, monkeypatch):
    monkeypatch.setenv('COACH_COMMISSION_PERCENT', '20')
    coach_id, ch = expert(); _, mh = account()
    one, two = publish(ch), publish(ch, 4)
    booked(mh, one); booked(mh, two)
    shift(one, -(3 * 24 + 1))                                                   # ended, still inside the 48-hour window
    totals = client.get(f'{E}/earnings', headers=ch).json()['totals']
    assert totals == {'upcoming': 39920, 'held': 39920, 'due': 0, 'paid_out': 0}   # ₹499 less 20 %
    shift(one, -48)
    earned = client.get(f'{E}/earnings', headers=ch).json()
    assert earned['totals']['due'] == 39920 and earned['commission_percent'] == 20
    _, boss = admin()
    assert client.get(f'{E}/admin/payouts', headers=ch).status_code == 403
    due = next(d for d in client.get(f'{E}/admin/payouts', headers=boss).json()['due'] if d['coach_id'] == coach_id)
    assert due == {'coach_id': coach_id, 'name': 'Meera Iyer', 'amount': 39920, 'sessions': 1, 'upi': 'meera@okbank'}
    r = client.post(f'{E}/admin/payouts', headers=boss, json={'coach_id': coach_id, 'reference': 'UPI 412345678901'})
    assert r.status_code == 201 and r.json()['payout']['amount'] == 39920
    assert client.post(f'{E}/admin/payouts', headers=boss, json={'coach_id': coach_id, 'reference': 'UPI again'}).status_code == 409
    after = client.get(f'{E}/earnings', headers=ch).json()
    assert after['totals']['paid_out'] == 39920 and after['payouts'][0]['reference'] == 'UPI 412345678901'


def test_experts_data_is_in_the_account_export(gw):
    coach_id, ch = expert(); slot = publish(ch); member_id, mh = account()
    booked(mh, slot)
    assert client.post(f'{E}/threads/{coach_id}/{member_id}', headers=mh, json={'body': 'See you Monday'}).status_code == 201
    records = client.get('/api/v1/users/export', headers=mh).json()['account_records']
    assert records['messages_with_your_experts'][0]['body'] == 'See you Monday' and records['messages_with_your_clients'] == []
    theirs = client.get('/api/v1/users/export', headers=ch).json()['account_records']
    assert theirs['expert_profile'][0]['headline'] == APPLICATION['headline'] and theirs['messages_with_your_clients'][0]['body'] == 'See you Monday'


def test_the_browser_reaches_experts_through_the_gateway_only_on_listed_paths(gw):
    person = browser(); signed_up(person)
    assert person.get('/api/experts').status_code == 200
    assert person.get('/api/experts?kind=dietitian&evil=1').status_code == 200
    assert person.get('/api/experts/me').get_json()['profile'] is None
    assert person.get('/api/experts/admin/applications').status_code == 403
    assert person.get('/api/experts/../users/export').status_code == 404
    assert post(person, '/api/experts/bookings', {'slot_id': str(uuid.uuid4())}, origin='https://evil.example').status_code == 403
    assert post(person, '/api/experts/bookings/not-an-id/cancel', {}).status_code == 404
    assert post(person, '/api/experts/admin/delete-everything', {}).status_code == 404
