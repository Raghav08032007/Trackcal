"""Premium, Premium+ and the lifetime plan through Razorpay (Phases 5 and 15, behind the `billing` flag).

The server is the only authority on what someone can use: `entitlements()` reads the subscription row, and every
gate (AI daily limit, priority coach booking, Premium accessories, early programs) asks it. The browser never decides.

Lifecycle (Razorpay Subscriptions; the lifetime plan is a one-time Razorpay Order):
  checkout  → we create a Razorpay subscription (start_at = now + 7 days for a first trial) or order, and the browser
              opens Razorpay Checkout to authorise the mandate or pay.
  verify    → the browser sends back the payment id and signature; we check the HMAC with our secret.
  webhooks  → subscription events keep the row current; payments and refunds are recorded once each, with an invoice
              or credit note. Each event id is stored once (billing_events), so retries and duplicates change nothing.
  switch    → Premium ⇄ Premium+ at the next renewal (Razorpay changes the plan at the cycle end; no proration).
  cancel    → at the end of the paid period (or trial); access continues until then.
  refund    → once per person, within 7 days of a payment: the money back and the plan ends now. The operator can
              refund any payment (services/billing.refund_payment).
Prices include GST (services/invoices.py). Four currencies (INR, USD, EUR, GBP), chosen on the Premium page and fixed once a plan starts; non-INR
payments are card-only (Razorpay). Wellness rule: logging, barcode, camera counting and reminders
are never paywalled, and TrackCal shows no ads to anyone.
"""
import hmac
import hashlib
import os
from datetime import datetime, timedelta, timezone

import models
from services.feature_flags import is_enabled

TRIAL_DAYS, GRACE_DAYS, PRIORITY_HOURS, REFUND_DAYS = 7, 3, 24, 7
CURRENCIES = ('INR', 'USD', 'EUR', 'GBP')
# Amounts in the currency's smallest unit (paise, cents, pence). INR prices are the owner's; Premium+ yearly and every
# USD/EUR/GBP price are placeholders for the owner to confirm (docs/BILLING.md). Each subscription price needs its own
# Razorpay plan: the env name for INR, the env name + _USD/_EUR/_GBP for the others.
PLANS = {
    'premium_monthly': {'tier': 'premium', 'kind': 'subscription', 'period': 'monthly', 'days': 30, 'total_count': 120, 'env': 'RAZORPAY_PLAN_MONTHLY',
                        'prices': {'INR': 9900, 'USD': 299, 'EUR': 299, 'GBP': 249}},
    'premium_annual': {'tier': 'premium', 'kind': 'subscription', 'period': 'yearly', 'days': 365, 'total_count': 10, 'env': 'RAZORPAY_PLAN_ANNUAL',
                       'prices': {'INR': 79900, 'USD': 2499, 'EUR': 2499, 'GBP': 2199}},
    'plus_monthly': {'tier': 'plus', 'kind': 'subscription', 'period': 'monthly', 'days': 30, 'total_count': 120, 'env': 'RAZORPAY_PLAN_PLUS_MONTHLY',
                     'prices': {'INR': 19900, 'USD': 599, 'EUR': 549, 'GBP': 499}},
    'plus_annual': {'tier': 'plus', 'kind': 'subscription', 'period': 'yearly', 'days': 365, 'total_count': 10, 'env': 'RAZORPAY_PLAN_PLUS_ANNUAL',
                    'prices': {'INR': 159900, 'USD': 4799, 'EUR': 4499, 'GBP': 3999}},
    # Family (Phase 17): Premium for everyone in the payer's family, up to FAMILY_SIZE people. Prices are placeholders.
    'family_monthly': {'tier': 'family', 'kind': 'subscription', 'period': 'monthly', 'days': 30, 'total_count': 120, 'env': 'RAZORPAY_PLAN_FAMILY_MONTHLY',
                       'prices': {'INR': 29900, 'USD': 699, 'EUR': 649, 'GBP': 599}},
    'family_annual': {'tier': 'family', 'kind': 'subscription', 'period': 'yearly', 'days': 365, 'total_count': 10, 'env': 'RAZORPAY_PLAN_FAMILY_ANNUAL',
                      'prices': {'INR': 249900, 'USD': 5999, 'EUR': 5499, 'GBP': 4999}},
    'premium_lifetime': {'tier': 'premium', 'kind': 'lifetime', 'period': 'lifetime', 'prices': {'INR': 299900, 'USD': 8999, 'EUR': 8499, 'GBP': 7499}},
    # Coach: everything in Premium, plus room for COACH_CLIENTS clients on the trainer dashboard (routers/coach_clients.py).
    'coach_monthly': {'tier': 'coach', 'kind': 'subscription', 'period': 'monthly', 'days': 30, 'total_count': 120, 'env': 'RAZORPAY_PLAN_COACH_MONTHLY', 'prices': {'INR': 49900}},
    'coach_annual': {'tier': 'coach', 'kind': 'subscription', 'period': 'yearly', 'days': 365, 'total_count': 10, 'env': 'RAZORPAY_PLAN_COACH_ANNUAL', 'prices': {'INR': 499900}},
}
# One-time products that are not plans: the operator's ₹1 live check (grants nothing; refund it afterwards).
ONE_OFF = {'payment_check': {'prices': {'INR': 100}}}
FREE_COACH_CLIENTS, COACH_CLIENTS = 3, 50
PREMIUM_ACCESSORIES = ('star', 'heart', 'sparkle')
FEATURES = ['Your full history in detail, however old (free keeps the last 7 days in detail plus monthly summaries)', 'More AI estimates (100 a day instead of 15)', 'Book new coach slots 24 hours before everyone else', 'Premium companion accessories']
PLUS_FEATURES = ['Everything in Premium', 'The AI coach, chat and estimates with no daily limit (fair use: 1,000 a day)', 'Unlimited AI grocery lists and meal plans', 'New programs two weeks before everyone else']
FAMILY_FEATURES = ['Premium for everyone in your family, up to 5 people', 'Child profiles with calorie numbers hidden and adult areas closed', 'A shared shopping list and a week of family meals', 'Each adult chooses what to share with the others']
NO_ADS = 'No ads in your diary, Today or feed, on any plan, free or paid. Partner offers stay on the Rewards page, only if you open it, and never use your health data. We never sell your data.'


def tier(plan_id):
    return (PLANS.get(plan_id) or {}).get('tier', 'premium')


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def free_ai_limit():
    return int(os.getenv('DAILY_AI_LIMIT', '15'))


def currency_for(db, user, row=None, wanted=None):
    """A paid plan keeps the currency it started in; otherwise the one the person chose on the Premium page (the page
    suggests one from the device's time zone), else rupees, TrackCal's home market."""
    row = row if row is not None else subscription(db, user.id)
    if row and row.currency and row.plan_id in PLANS and row.status and row.status.value != 'free': return row.currency
    return wanted if wanted in CURRENCIES else 'INR'


def price(product, currency):
    """(amount, currency) for a plan or one-off; plans only sold in rupees (Coach) stay in rupees."""
    prices = (PLANS.get(product) or ONE_OFF.get(product) or {}).get('prices', {})
    return (prices[currency], currency) if currency in prices else (prices['INR'], 'INR')


def razorpay_plan_id(plan, currency):
    env = PLANS[plan]['env']
    return os.getenv(env if currency == 'INR' else f'{env}_{currency}', '')


def plan_for_razorpay_id(razorpay_id):
    """Ours for a Razorpay plan id (after a scheduled switch takes effect)."""
    if not razorpay_id: return None
    for plan, spec in PLANS.items():
        if spec['kind'] != 'subscription': continue
        for currency in spec['prices']:
            if razorpay_plan_id(plan, currency) == razorpay_id: return plan
    return None


def subscription(db, user_id, lock=False):
    query = db.query(models.Subscription).filter_by(user_id=str(user_id))
    return (query.with_for_update() if lock else query).first()


def entitled(row, now=None):
    """Premium while trialing, paid up (plus a short grace if a renewal is retrying), cancelled but still inside the
    period already paid for, or for life."""
    if not row or row.plan_id not in PLANS: return False
    now, status = now or utcnow(), row.status.value if row.status else 'free'
    if row.lifetime: return status == 'active'
    end = row.current_period_end or row.trial_ends_at
    if status == 'trialing': return bool(row.trial_ends_at and now < row.trial_ends_at)
    if status in ('active', 'past_due'): return bool(end and now < end + timedelta(days=GRACE_DAYS))
    if status == 'cancelled': return bool(end and now < end)
    return False


def family_payer(db, user_id, now=None):
    """Someone else in this person's family whose Family plan is running (they then have Premium too), or None."""
    from services import family
    for member_id in family.member_ids(db, user_id):
        if member_id == str(user_id): continue
        row = subscription(db, member_id)
        if row and tier(row.plan_id) == 'family' and entitled(row, now): return member_id
    return None


def entitlements(db, user, now=None):
    on = is_enabled(db, 'billing')
    row = subscription(db, user.id)
    premium = on and entitled(row, now)
    covered_by = family_payer(db, user.id, now) if on and not premium else None
    premium = premium or bool(covered_by)
    plus = premium and not covered_by and tier(row.plan_id) == 'plus'
    coach = premium and not covered_by and tier(row.plan_id) == 'coach'
    # Without billing there is no way to pay, so coaches are not limited; with billing, the Coach plan unlocks the full list.
    clients = COACH_CLIENTS if (not on or coach) else FREE_COACH_CLIENTS
    limit = int(os.getenv('PLUS_DAILY_AI_LIMIT', '1000')) if plus else int(os.getenv('PREMIUM_DAILY_AI_LIMIT', '100')) if premium else free_ai_limit()
    return {'premium': premium, 'plus': plus, 'lifetime': bool(premium and not covered_by and row.lifetime), 'family_covered': bool(covered_by), 'coach': coach, 'coach_clients': clients, 'ai_daily_limit': limit,
            'priority_booking': premium, 'early_programs': plus, 'premium_accessories': list(PREMIUM_ACCESSORIES) if premium else []}


def ai_daily_limit(db, user):
    return entitlements(db, user)['ai_daily_limit']


def apply_entity(row, entity, now=None):
    """Copy Razorpay's subscription state onto our row (unix timestamps → naive UTC)."""
    stamp = lambda key: datetime.fromtimestamp(entity[key], timezone.utc).replace(tzinfo=None) if entity.get(key) else None
    if stamp('current_start'): row.current_period_start = stamp('current_start')
    if stamp('current_end'): row.current_period_end = stamp('current_end')
    switched = plan_for_razorpay_id(entity.get('plan_id'))
    if switched and not row.lifetime:
        row.plan_id = switched
        if row.scheduled_plan_id == switched: row.scheduled_plan_id = None


STATUS_FOR_EVENT = {'subscription.activated': 'active', 'subscription.charged': 'active', 'subscription.resumed': 'active',
                    'subscription.pending': 'past_due', 'subscription.halted': 'expired', 'subscription.completed': 'expired',
                    'subscription.cancelled': 'cancelled', 'subscription.paused': 'expired'}


def record_payment(db, user_id, sub_row, payment_entity, kind, plan_id, order_id=None, now=None):
    """A captured payment, stored once by Razorpay's id, with its invoice. Returns the Payment (new or existing)."""
    from services import invoices
    existing = db.query(models.Payment).filter_by(external_payment_id=payment_entity['id']).first()
    if existing: return existing
    payment = models.Payment(subscription_id=sub_row.id if sub_row else None, user_id=str(user_id), plan_id=plan_id, kind=kind,
                             amount_cents=int(payment_entity.get('amount') or 0), currency=(payment_entity.get('currency') or 'INR')[:3],
                             status='succeeded', provider='razorpay', external_payment_id=payment_entity['id'], external_order_id=order_id,
                             created_at=now or utcnow())
    db.add(payment); db.flush()
    invoices.issue(db, payment)
    return payment


def grant_lifetime(db, user_id, order, payment_entity, now=None):
    """The lifetime plan is paid: Premium for life. A running subscription is stopped at Razorpay so it never charges again."""
    now = now or utcnow()
    row = subscription(db, user_id, lock=True)
    if not row: row = models.Subscription(user_id=str(user_id)); db.add(row); db.flush()
    running = row.external_subscription_id if row.status and row.status.value in ('trialing', 'active', 'past_due') and not row.lifetime else None
    row.plan_id, row.lifetime, row.status, row.currency = 'premium_lifetime', True, models.SubscriptionStatus.active, order.currency
    row.current_period_start, row.current_period_end, row.scheduled_plan_id, row.cancelled_at = now, None, None, None
    order.status, order.paid_at = 'paid', now
    record_payment(db, user_id, row, payment_entity, 'lifetime', 'premium_lifetime', order.id, now)
    return running


def record_refund(db, payment, refund_id, amount, now=None, end_access=False):
    """Money returned on a payment: stored once per refund id (Razorpay sends refund.created and refund.processed for each,
    perhaps after a later refund), with a credit note for each refund; the plan ends now if asked."""
    from services import invoices
    now = now or utcnow()
    if refund_id and (payment.refund_id == refund_id or db.query(models.Invoice).filter_by(
            payment_id=payment.id, kind='credit_note', refund_key=refund_id[:64]).first()): return False
    payment.refunded_minor = min(payment.amount_cents, (payment.refunded_minor or 0) + int(amount))
    payment.refund_id, payment.refunded_at = refund_id, now
    payment.status = 'refunded' if payment.refunded_minor >= payment.amount_cents else 'partially_refunded'
    invoices.credit_note(db, payment, int(amount), refund_id)
    if end_access and payment.subscription_id:
        row = db.query(models.Subscription).filter_by(id=payment.subscription_id).with_for_update().first()
        if row: row.status, row.lifetime, row.current_period_end, row.cancelled_at = models.SubscriptionStatus.expired, False, now, row.cancelled_at or now
    return True


def handle_event(db, event_id, body, now=None):
    """Apply one verified webhook. Returns what happened (for logs and tests). Idempotent per event id."""
    now = now or utcnow()
    if db.query(models.BillingEvent).filter_by(provider_event_id=event_id).first(): return 'duplicate'
    kind = body.get('event', '')
    db.add(models.BillingEvent(provider_event_id=event_id, event=kind[:60], received_at=now))
    payload = body.get('payload') or {}
    payment_entity = (payload.get('payment') or {}).get('entity') or {}
    if kind in ('order.paid', 'payment.captured') and payment_entity.get('order_id'):    # the lifetime plan, or the ₹1 check
        order = db.query(models.BillingOrder).filter_by(id=payment_entity['order_id']).with_for_update().first()
        if not order or order.status == 'paid': db.commit(); return 'ignored' if not order else kind
        if order.product == 'premium_lifetime': grant_lifetime(db, order.user_id, order, payment_entity, now)
        elif order.product == 'expert_session':
            from routers.experts import settle
            settle(db, order, payment_entity, now)
        else:
            order.status, order.paid_at = 'paid', now
            record_payment(db, order.user_id, subscription(db, order.user_id), payment_entity, 'check', order.product, order.id, now)
        db.commit(); return kind
    if kind in ('refund.processed', 'refund.created'):
        refund = (payload.get('refund') or {}).get('entity') or {}
        payment = db.query(models.Payment).filter_by(external_payment_id=refund.get('payment_id')).with_for_update().first() if refund.get('payment_id') else None
        if not payment: db.commit(); return 'ignored'
        record_refund(db, payment, refund.get('id'), int(refund.get('amount') or 0), now)
        db.commit(); return kind
    entity = (payload.get('subscription') or {}).get('entity') or {}
    row = db.query(models.Subscription).filter_by(external_subscription_id=entity.get('id')).with_for_update().first() if entity.get('id') else None
    if not row or row.lifetime: db.commit(); return 'ignored'
    if kind == 'subscription.authenticated':
        if row.trial_ends_at and now < row.trial_ends_at: row.status = models.SubscriptionStatus.trialing
    elif kind == 'subscription.updated': apply_entity(row, entity)
    elif kind in STATUS_FOR_EVENT:
        row.status = models.SubscriptionStatus(STATUS_FOR_EVENT[kind]); apply_entity(row, entity)
        if kind == 'subscription.cancelled' and not row.cancelled_at: row.cancelled_at = now
    if kind == 'subscription.charged' and payment_entity.get('id'):
        record_payment(db, row.user_id, row, payment_entity, 'subscription', row.plan_id, now=now)
    db.commit()
    return kind or 'unknown'


def verify_webhook(body: bytes, signature: str) -> bool:
    secret = os.getenv('RAZORPAY_WEBHOOK_SECRET', '')
    if not secret or not signature: return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


class RazorpayGateway:
    """The only code that talks to Razorpay. Tests replace the network calls; signature checks always run for real."""
    def __init__(self, key_id, key_secret):
        import razorpay
        self.key_id, self.key_secret = key_id, key_secret
        self.client = razorpay.Client(auth=(key_id, key_secret))

    def create_subscription(self, plan_id, total_count, start_at, notes):
        data = {'plan_id': plan_id, 'total_count': total_count, 'customer_notify': 1, 'notes': notes}
        if start_at: data['start_at'] = int(start_at.replace(tzinfo=timezone.utc).timestamp())
        return self.client.subscription.create(data)

    def cancel(self, subscription_id, now=False):
        return self.client.subscription.cancel(subscription_id, {'cancel_at_cycle_end': 0 if now else 1})

    def change_plan(self, subscription_id, plan_id):
        """At the next renewal, so nobody pays twice for the same days."""
        return self.client.subscription.edit(subscription_id, {'plan_id': plan_id, 'schedule_change_at': 'cycle_end'})

    def create_order(self, amount, currency, receipt, notes):
        return self.client.order.create({'amount': amount, 'currency': currency, 'receipt': receipt[:40], 'notes': notes, 'payment_capture': 1})

    def refund(self, payment_id, amount, notes):
        return self.client.payment.refund(payment_id, {'amount': amount, 'speed': 'normal', 'notes': notes})

    def verify_checkout(self, payment_id, subscription_id, signature) -> bool:
        expected = hmac.new(self.key_secret.encode(), f'{payment_id}|{subscription_id}'.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature or '')

    def verify_order(self, order_id, payment_id, signature) -> bool:
        expected = hmac.new(self.key_secret.encode(), f'{order_id}|{payment_id}'.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature or '')


class SimulatedGateway(RazorpayGateway):
    """Browser journeys only (APP_ENV=testing and RAZORPAY_SIMULATED=1): no network, real signature checks."""
    orders: dict = {}

    def __init__(self, key_secret):
        self.key_id, self.key_secret, self.client = 'rzp_test_simulated', key_secret, None

    def create_subscription(self, plan_id, total_count, start_at, notes):
        import uuid
        return {'id': 'sub_sim' + uuid.uuid4().hex[:11], 'status': 'created'}

    def cancel(self, subscription_id, now=False):
        return {'id': subscription_id, 'status': 'cancelled'}

    def change_plan(self, subscription_id, plan_id):
        return {'id': subscription_id, 'has_scheduled_changes': True}

    def create_order(self, amount, currency, receipt, notes):
        import uuid
        order = {'id': 'order_sim' + uuid.uuid4().hex[:9], 'amount': amount, 'currency': currency, 'status': 'created'}
        SimulatedGateway.orders[order['id']] = order
        return order

    def refund(self, payment_id, amount, notes):
        import uuid
        return {'id': 'rfnd_sim' + uuid.uuid4().hex[:8], 'payment_id': payment_id, 'amount': amount, 'status': 'processed'}


def gateway():
    key_id, key_secret = os.getenv('RAZORPAY_KEY_ID', ''), os.getenv('RAZORPAY_KEY_SECRET', '')
    if os.getenv('RAZORPAY_SIMULATED') == '1':
        if os.getenv('APP_ENV') != 'testing' or not key_secret: raise RuntimeError('RAZORPAY_SIMULATED is only for APP_ENV=testing with a test secret.')
        return SimulatedGateway(key_secret)
    if not key_id or not key_secret: return None
    if os.getenv('APP_ENV') != 'production' and not key_id.startswith('rzp_test_'):
        raise RuntimeError('Only Razorpay Test Mode keys (rzp_test_…) are allowed outside production.')
    return RazorpayGateway(key_id, key_secret)
