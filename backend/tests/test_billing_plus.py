"""Phase 15: Premium+, Premium for life, four currencies, switching plans, refunds (self-serve within 7 days, and the
operator's), GST invoices and credit notes with numbers in order, and the operator's ₹1 check. Razorpay's network calls
are faked; every signature (checkout, order, webhook) is checked for real with test secrets."""
import hashlib
import hmac
import json
import uuid
from datetime import timedelta

import pytest

import database, models
from services import billing, invoices
from tests.client import client
from tests.test_coaching import account
from tests.test_web_gateway import browser, post, signed_up

KEY_SECRET, WEBHOOK_SECRET = 'test-key-secret-0123456789', 'test-webhook-secret-0123456789'
S = '/api/v1/subscriptions'


class Gateway(billing.RazorpayGateway):
    def __init__(self):
        super().__init__('rzp_test_fake', KEY_SECRET)
        self.created, self.cancelled, self.changed, self.orders, self.refunds, self.fail_change = [], [], [], [], [], False

    def create_subscription(self, plan_id, total_count, start_at, notes):
        self.created.append(plan_id); return {'id': 'sub_' + uuid.uuid4().hex[:14]}

    def cancel(self, subscription_id, now=False):
        self.cancelled.append((subscription_id, now)); return {'id': subscription_id}

    def change_plan(self, subscription_id, plan_id):
        if self.fail_change: raise RuntimeError('UPI mandate')
        self.changed.append((subscription_id, plan_id)); return {'id': subscription_id}

    def create_order(self, amount, currency, receipt, notes):
        order = {'id': 'order_' + uuid.uuid4().hex[:14], 'amount': amount, 'currency': currency}; self.orders.append(order); return order

    def refund(self, payment_id, amount, notes):
        self.refunds.append((payment_id, amount)); return {'id': 'rfnd_' + uuid.uuid4().hex[:12], 'amount': amount}


PLAN_ENV = {'RAZORPAY_PLAN_MONTHLY': 'plan_pm', 'RAZORPAY_PLAN_ANNUAL': 'plan_pa', 'RAZORPAY_PLAN_PLUS_MONTHLY': 'plan_xm', 'RAZORPAY_PLAN_PLUS_ANNUAL': 'plan_xa',
            'RAZORPAY_PLAN_MONTHLY_USD': 'plan_pm_usd', 'RAZORPAY_PLAN_PLUS_MONTHLY_USD': 'plan_xm_usd', 'RAZORPAY_PLAN_PLUS_MONTHLY_EUR': 'plan_xm_eur'}
SELLER = {'BUSINESS_LEGAL_NAME': 'TrackCal Health Private Limited', 'BUSINESS_ADDRESS': '12 MG Road, Bengaluru 560001', 'BUSINESS_STATE_CODE': '29',
          'BUSINESS_GSTIN': '29ABCDE1234F1Z5', 'BUSINESS_LUT_ARN': 'AD290000000000X'}


@pytest.fixture
def gw(monkeypatch):
    monkeypatch.setenv('FEATURE_BILLING', 'true'); monkeypatch.setenv('RAZORPAY_WEBHOOK_SECRET', WEBHOOK_SECRET)
    for key, value in {**PLAN_ENV, **SELLER}.items(): monkeypatch.setenv(key, value)
    fake = Gateway(); monkeypatch.setattr(billing, 'gateway', lambda: fake)
    return fake


def sign(*parts): return hmac.new(KEY_SECRET.encode(), '|'.join(parts).encode(), hashlib.sha256).hexdigest()


def hook(event, payload, event_id=None):
    raw = json.dumps({'event': event, 'payload': payload}).encode()
    return client.post('/api/v1/billing/webhook', content=raw, headers={'Content-Type': 'application/json', 'X-Razorpay-Event-Id': event_id or 'evt_' + uuid.uuid4().hex,
                                                                         'X-Razorpay-Signature': hmac.new(WEBHOOK_SECRET.encode(), raw, hashlib.sha256).hexdigest()})


def subscribe(h, plan, currency=None, pay='pay_' + 'auth0001'):
    started = client.post(f'{S}/checkout', headers=h, json={'plan': plan, **({'currency': currency} if currency else {})})
    assert started.status_code == 200, started.text
    sub = started.json()['subscription_id']
    assert client.post(f'{S}/verify', headers=h, json={'razorpay_payment_id': pay, 'razorpay_subscription_id': sub, 'razorpay_signature': sign(pay, sub)}).status_code == 200
    return started.json(), sub


def charge(sub, amount, currency='INR', plan_id=None, days=30):
    now = int(billing.utcnow().timestamp())
    entity = {'id': sub, 'current_start': now, 'current_end': now + days * 86400, **({'plan_id': plan_id} if plan_id else {})}
    pay = {'id': 'pay_' + uuid.uuid4().hex[:14], 'amount': amount, 'currency': currency}
    assert hook('subscription.charged', {'subscription': {'entity': entity}, 'payment': {'entity': pay}}).status_code == 200
    return pay['id']


def buy_lifetime(h):
    started = client.post(f'{S}/checkout', headers=h, json={'plan': 'premium_lifetime'})
    assert started.status_code == 200, started.text
    order, pay = started.json()['order_id'], 'pay_' + uuid.uuid4().hex[:14]
    return order, pay, client.post(f'{S}/verify', headers=h, json={'razorpay_payment_id': pay, 'razorpay_order_id': order, 'razorpay_signature': sign(order, pay)})


def status(h): return client.get(f'{S}/status', headers=h).json()
def papers(h): return client.get(f'{S}/invoices', headers=h).json()['invoices']


def admin():
    user_id, h = account()
    with database.SessionLocal() as db: db.get(models.User, user_id).role = models.UserRole.admin; db.commit()
    return h


def test_the_plans_show_premium_plus_lifetime_four_currencies_and_the_no_ads_promise(gw):
    plans = client.get(f'{S}/plans').json()
    assert plans['plans']['plus_monthly']['name'] == 'Premium+' and plans['plans']['plus_monthly']['label'] == '₹199 a month'
    assert plans['plans']['premium_lifetime']['label'] == '₹2,999 once' and plans['plans']['premium_lifetime']['kind'] == 'lifetime'
    assert plans['plans']['premium_monthly']['prices'] == {'INR': 9900, 'USD': 299, 'EUR': 299, 'GBP': 249}
    assert plans['currencies'] == ['INR', 'USD', 'EUR', 'GBP'] and plans['refund_days'] == 7 and 'No ads in your diary' in plans['no_ads'] and 'Rewards page' in plans['no_ads']
    assert any('no daily limit' in f for f in plans['plus_features'])


def test_premium_plus_in_dollars_lifts_the_ai_limit_and_its_invoice_is_an_export(gw):
    _, h = account()
    started, sub = subscribe(h, 'plus_monthly', 'USD')
    assert gw.created[-1] == 'plan_xm_usd' and started['amount'] == 599 and started['currency'] == 'USD' and started['name'] == 'TrackCal Premium+'
    now = status(h)
    assert now['plus'] and now['premium'] and now['early_programs'] and now['ai_daily_limit'] == 1000 and now['currency'] == 'USD'
    charge(sub, 599, 'USD')
    [paper] = papers(h)
    assert paper['currency'] == 'USD' and paper['total'] == 599 and paper['tax_mode'] == 'export' and paper['igst'] == paper['cgst'] == 0
    assert paper['seller']['lut'] == 'AD290000000000X' and paper['description'] == 'TrackCal Premium+, monthly'
    assert client.post(f'{S}/checkout', headers=h, json={'plan': 'premium_monthly', 'currency': 'INR'}).status_code == 409   # already has a plan


def test_a_currency_without_a_razorpay_plan_is_refused_without_charging(gw):
    _, h = account()
    refused = client.post(f'{S}/checkout', headers=h, json={'plan': 'premium_annual', 'currency': 'GBP'})
    assert refused.status_code == 503 and gw.created == []


def test_lifetime_is_paid_once_with_a_gst_invoice_and_ends_a_running_subscription(gw):
    _, h = account()
    _, sub = subscribe(h, 'premium_monthly')
    started = client.post(f'{S}/checkout', headers=h, json={'plan': 'premium_lifetime'})
    assert started.status_code == 200 and started.json()['amount'] == 299900 and started.json()['currency'] == 'INR'
    order, pay = started.json()['order_id'], 'pay_life0001'
    forged = client.post(f'{S}/verify', headers=h, json={'razorpay_payment_id': pay, 'razorpay_order_id': order, 'razorpay_signature': sign(order, 'pay_other')})
    assert forged.status_code == 400 and status(h)['lifetime'] is False
    done = client.post(f'{S}/verify', headers=h, json={'razorpay_payment_id': pay, 'razorpay_order_id': order, 'razorpay_signature': sign(order, pay)})
    assert done.status_code == 200 and done.json()['lifetime'] and done.json()['premium'] and done.json()['plan'] == 'premium_lifetime'
    assert (sub, True) in gw.cancelled                                         # the monthly plan never charges again
    assert hook('order.paid', {'payment': {'entity': {'id': pay, 'order_id': order, 'amount': 299900, 'currency': 'INR'}}}).json()['status'] == 'order.paid'
    [paper] = papers(h)                                                         # the webhook did not make a second one
    assert paper['tax_mode'] == 'intra' and paper['total'] == 299900 and paper['taxable'] == 254153 and paper['cgst'] == 22873 and paper['sgst'] == 22874
    assert paper['taxable'] + paper['cgst'] + paper['sgst'] == 299900 and paper['buyer']['name'] == 'Test member'
    assert client.post(f'{S}/cancel', headers=h, json={}).status_code == 400
    assert client.post(f'{S}/checkout', headers=h, json={'plan': 'premium_lifetime'}).status_code == 409
    assert client.post(f'{S}/checkout', headers=h, json={'plan': 'plus_monthly'}).status_code == 409
    assert hook('subscription.halted', {'subscription': {'entity': {'id': sub}}}).json()['status'] == 'ignored'   # old plan's events can't end it
    assert status(h)['lifetime'] is True


def test_lifetime_is_granted_by_the_webhook_when_the_browser_never_came_back(gw):
    _, h = account()
    order = client.post(f'{S}/checkout', headers=h, json={'plan': 'premium_lifetime'}).json()['order_id']
    assert hook('payment.captured', {'payment': {'entity': {'id': 'pay_' + uuid.uuid4().hex[:12], 'order_id': order, 'amount': 299900, 'currency': 'INR'}}}).status_code == 200
    assert status(h)['lifetime'] is True and len(papers(h)) == 1


def test_invoice_numbers_run_in_order_and_the_buyers_state_picks_igst(gw):
    _, h = account()
    assert client.put(f'{S}/billing-details', headers=h, json={'gstin': '29abcde1234f1z5', 'state_code': '27'}).status_code == 422   # GSTIN of another state
    assert client.put(f'{S}/billing-details', headers=h, json={'gstin': 'NOT-A-GSTIN'}).status_code == 422
    assert client.put(f'{S}/billing-details', headers=h, json={'state_code': '99'}).status_code == 422
    saved = client.put(f'{S}/billing-details', headers=h, json={'legal_name': 'Rao Fitness LLP', 'gstin': '27aaaaa0000a1z5', 'address': 'Pune'}).json()
    assert saved == {'legal_name': 'Rao Fitness LLP', 'address': 'Pune', 'state_code': '27', 'gstin': '27AAAAA0000A1Z5'}
    _, sub = subscribe(h, 'premium_monthly')
    charge(sub, 9900); charge(sub, 9900)
    second, first = papers(h)
    a, b = int(first['number'].rsplit('/', 1)[1]), int(second['number'].rsplit('/', 1)[1])
    assert b == a + 1 and first['number'].startswith('TC/') and len(first['number']) <= 16
    assert first['number'].split('/')[1] == invoices.fiscal_year(billing.utcnow())
    assert first['tax_mode'] == 'inter' and first['igst'] == 9900 - 8390 and first['taxable'] == 8390 and first['buyer']['gstin'] == '27AAAAA0000A1Z5'
    other = account()[1]
    assert client.get(f"{S}/invoices/{first['id']}", headers=other).status_code == 404     # nobody else's
    assert client.get(f"{S}/invoices/{first['id']}", headers=h).json()['number'] == first['number']


def test_without_a_gstin_the_invoice_is_a_receipt_with_no_tax(gw, monkeypatch):
    monkeypatch.delenv('BUSINESS_GSTIN')
    _, h = account()
    _, sub = subscribe(h, 'premium_monthly'); charge(sub, 9900)
    [paper] = papers(h)
    assert paper['tax_mode'] == 'unregistered' and paper['taxable'] == 9900 and paper['cgst'] + paper['sgst'] + paper['igst'] == 0


def test_changed_your_mind_a_refund_within_7_days_once_ends_the_plan_with_a_credit_note(gw):
    _, h = account()
    _, sub = subscribe(h, 'plus_monthly')
    assert status(h)['refund'] is None                                         # nothing paid during the trial
    assert client.post(f'{S}/refund', headers=h, json={}).status_code == 409
    paid = charge(sub, 19900)
    offer = status(h)['refund']
    assert offer['amount'] == 19900 and offer['currency'] == 'INR'
    done = client.post(f'{S}/refund', headers=h, json={'reason': 'not for me'})
    assert done.status_code == 200 and done.json()['premium'] is False and done.json()['refund'] is None
    assert gw.refunds == [(paid, 19900)] and (sub, True) in gw.cancelled
    note, invoice = papers(h)
    assert note['kind'] == 'credit_note' and note['number'].startswith('TCN/') and note['total'] == 19900 and note['original_id'] == invoice['id']
    assert note['cgst'] + note['sgst'] == invoice['cgst'] + invoice['sgst']
    assert client.get(f"{S}/invoices/{note['id']}", headers=h).json()['original_number'] == invoice['number']
    history = client.get(f'{S}/history', headers=h).json()['payments']
    assert history[0]['status'] == 'refunded' and history[0]['credit_note_id'] == note['id']
    _, sub2 = subscribe(h, 'premium_monthly'); charge(sub2, 9900)               # once per person
    assert status(h)['refund'] is None and client.post(f'{S}/refund', headers=h, json={}).status_code == 409


def test_a_payment_older_than_7_days_is_not_refunded_by_the_person(gw):
    _, h = account()
    _, sub = subscribe(h, 'premium_monthly'); paid = charge(sub, 9900)
    with database.SessionLocal() as db:
        db.query(models.Payment).filter_by(external_payment_id=paid).one().created_at = billing.utcnow() - timedelta(days=8); db.commit()
    assert status(h)['refund'] is None and client.post(f'{S}/refund', headers=h, json={}).status_code == 409


def test_the_operator_refunds_part_of_a_payment_and_razorpays_echo_changes_nothing(gw):
    _, h = account()
    _, sub = subscribe(h, 'premium_monthly'); paid = charge(sub, 9900)
    payment_id = client.get(f'{S}/history', headers=h).json()['payments'][0]['id']
    assert client.post(f'{S}/admin/refund', headers=h, json={'payment_id': payment_id, 'amount': 5000}).status_code == 403
    boss = admin()
    done = client.post(f'{S}/admin/refund', headers=boss, json={'payment_id': payment_id, 'amount': 5000, 'reason': 'app was down'})
    assert done.status_code == 200 and done.json() == {'refunded': 5000, 'currency': 'INR', 'status': 'partially_refunded'}
    assert status(h)['premium'] is True                                        # the plan carries on
    with database.SessionLocal() as db: refund_id = db.query(models.Payment).filter_by(id=payment_id).one().refund_id
    hook('refund.processed', {'refund': {'entity': {'id': refund_id, 'payment_id': paid, 'amount': 5000}}})
    [row] = client.get(f'{S}/history', headers=h).json()['payments']
    assert row['refunded'] == 5000
    note = client.get(f"{S}/invoices/{row['credit_note_id']}", headers=h).json()
    assert note['total'] == 5000 and note['taxable'] + note['cgst'] + note['sgst'] == 5000


def test_each_partial_refund_gets_its_own_credit_note_and_late_echoes_count_once(gw):
    # Two refunds made in Razorpay's dashboard: created A, created B, then A's late "processed". A used to be counted
    # twice (the payment showed as fully refunded after ₹50 of ₹99) and B got no credit note.
    _, h = account()
    _, sub = subscribe(h, 'premium_monthly'); paid = charge(sub, 9900)
    for event, rid, amount in [('refund.created', 'rfnd_A', 3000), ('refund.created', 'rfnd_B', 2000),
                               ('refund.processed', 'rfnd_A', 3000), ('refund.processed', 'rfnd_B', 2000)]:
        hook(event, {'refund': {'entity': {'id': rid, 'payment_id': paid, 'amount': amount}}})
    [row] = client.get(f'{S}/history', headers=h).json()['payments']
    assert (row['refunded'], row['status']) == (5000, 'partially_refunded')
    notes = [client.get(f"{S}/invoices/{p['id']}", headers=h).json() for p in papers(h) if p['kind'] == 'credit_note']
    assert sorted(n['total'] for n in notes) == [2000, 3000] and all(n['taxable'] + n['cgst'] + n['sgst'] == n['total'] for n in notes)
    assert row['credit_note_id'] in {n['id'] for n in notes}
    # The operator refunds the rest through TrackCal: a third credit note, and together they equal the invoice.
    boss = admin()
    done = client.post(f'{S}/admin/refund', headers=boss, json={'payment_id': row['id'], 'reason': 'goodwill'}).json()
    assert done == {'refunded': 4900, 'currency': 'INR', 'status': 'refunded'}
    notes = [p for p in papers(h) if p['kind'] == 'credit_note']
    assert len(notes) == 3 and sum(client.get(f"{S}/invoices/{n['id']}", headers=h).json()['total'] for n in notes) == 9900
    with database.SessionLocal() as db:
        payment = db.query(models.Payment).filter_by(external_payment_id=paid).one()
        assert invoices.credit_note(db, payment, 100, 'rfnd_extra') is None          # nothing left to credit


def test_a_refund_made_in_razorpays_dashboard_arrives_by_webhook(gw):
    _, h = account()
    _, sub = subscribe(h, 'premium_monthly'); paid = charge(sub, 9900)
    assert hook('refund.processed', {'refund': {'entity': {'id': 'rfnd_dash01', 'payment_id': paid, 'amount': 9900}}}).json()['status'] == 'refund.processed'
    assert client.get(f'{S}/history', headers=h).json()['payments'][0]['status'] == 'refunded'
    assert [p['kind'] for p in papers(h)] == ['credit_note', 'invoice']


def test_switching_to_premium_plus_waits_for_the_next_renewal(gw):
    _, h = account()
    _, sub = subscribe(h, 'premium_monthly')
    assert client.post(f'{S}/switch', headers=h, json={'plan': 'plus_monthly'}).status_code == 409     # not during the trial
    charge(sub, 9900)
    switched = client.post(f'{S}/switch', headers=h, json={'plan': 'plus_monthly'})
    assert switched.status_code == 200 and switched.json()['scheduled_plan'] == 'plus_monthly' and switched.json()['plus'] is False
    assert gw.changed == [(sub, 'plan_xm')]
    charge(sub, 19900, plan_id='plan_xm')                                       # Razorpay renews on the new plan
    now = status(h)
    assert now['plan'] == 'plus_monthly' and now['plus'] and now['scheduled_plan'] is None
    gw.fail_change = True
    refused = client.post(f'{S}/switch', headers=h, json={'plan': 'premium_monthly'})
    assert refused.status_code == 502 and 'UPI' in refused.json()['detail'] and status(h)['scheduled_plan'] is None


def test_the_operators_one_rupee_check_goes_through_the_whole_path_and_grants_nothing(gw):
    _, h = account()
    assert client.post(f'{S}/admin/payment-check', headers=h).status_code == 403
    boss = admin()
    assert status(h)['operator'] is False and status(boss)['operator'] is True   # the Premium page shows the operator card only to an admin
    started = client.post(f'{S}/admin/payment-check', headers=boss).json()
    assert started['amount'] == 100 and started['currency'] == 'INR'
    order, pay = started['order_id'], 'pay_check001'
    assert client.post(f'{S}/verify', headers=boss, json={'razorpay_payment_id': pay, 'razorpay_order_id': order, 'razorpay_signature': sign(order, pay)}).json()['premium'] is False
    [paper] = papers(boss)
    assert paper['description'] == 'Payment check' and paper['total'] == 100
    payment_id = client.get(f'{S}/history', headers=boss).json()['payments'][0]['id']
    assert client.post(f'{S}/admin/refund', headers=boss, json={'payment_id': payment_id}).json()['status'] == 'refunded'


def test_the_browser_reaches_invoices_and_details_through_the_gateway(gw):
    person = browser(); signed_up(person)
    assert post(person, '/api/billing/billing-details', {'legal_name': 'Asha Rao', 'state_code': '29'}).get_json()['state_code'] == '29'
    assert person.get('/api/billing/billing-details').get_json()['legal_name'] == 'Asha Rao'
    assert post(person, '/api/billing/billing-details', {'legal_name': 'X'}, origin='https://evil.example').status_code == 403
    assert person.get('/api/billing/invoices').get_json() == {'invoices': []}
    assert person.get('/api/billing/invoices/not-an-id').status_code == 404
    assert person.get(f'/api/billing/invoices/{uuid.uuid4()}').status_code == 404
    # the operator's tools go through the gateway too; the API, not the gateway, refuses someone who isn't an admin
    assert post(person, '/api/billing/admin/payment-check', {}).status_code == 403
    assert post(person, '/api/billing/admin/refund', {'payment_id': str(uuid.uuid4())}).status_code == 403
    assert post(person, '/api/billing/admin/delete-everything', {}).status_code == 404
    assert post(person, '/api/billing/admin/payment-check', {}, origin='https://evil.example').status_code == 403


def test_erasing_a_closed_account_keeps_its_invoices_for_the_tax_records_without_the_person_id(gw, monkeypatch):
    from services import account_erasure
    monkeypatch.setenv('ACCOUNT_ERASURE_DAYS', '0')
    user_id, h = account()
    _, sub = subscribe(h, 'premium_monthly'); charge(sub, 9900)
    number = papers(h)[0]['number']
    assert client.delete('/api/v1/users/account', headers=h).status_code == 200
    with database.SessionLocal() as db:
        account_erasure.erase_account(db, user_id); db.commit()
        kept = db.query(models.Invoice).filter_by(number=number).one()
        assert kept.user_id is None and kept.buyer['name'] == 'Test member'
        assert db.query(models.Payment).filter_by(id=kept.payment_id).one().user_id is None
