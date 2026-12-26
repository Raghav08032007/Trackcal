"""subscriptions.py — plans, entitlements, Razorpay checkout, plan switches, cancellation, refunds, billing history,
invoices and the details printed on them.

With the `billing` flag off, everything behaves as before Phase 5 (free plan only, nothing can be bought).
With it on: Premium (₹99/month or ₹799/year, 7-day first trial), Premium+ (₹199/month), Premium for life (₹2,999 once)
and the Coach plan, priced in INR, USD, EUR or GBP by country; see services/billing.py and services/invoices.py."""
import os
import re
from datetime import timedelta
from typing import Literal, Optional

from flask_app.params import Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

import models
from database import get_db
from services.i18n import tr
from routers.auth import get_current_active_user
from services import billing, invoices
from services.feature_flags import is_enabled


def daily_ai_limit():
    return int(os.getenv("DAILY_AI_LIMIT", "15")) if os.getenv("APP_ENV") == "production" else 5

PLANS = {
    "free": {"name": "Free", "price_usd": 0, "features": ["manual_logging", "basic_history", "saved_meals"]},
}
ALWAYS_FREE = ["Your blood reports, and monthly summaries of all your history", "Your data export, with everything", "Food logging, barcode lookup and the food catalog", "Camera rep counting", "Reminders and notifications", "XP, characters and achievements"]
NAMES = {"premium": "Premium", "plus": "Premium+", "coach": "Coach", "family": "Family"}


def iso(value):
    return value.isoformat() + "Z" if value else None


def rupees(paise):
    return f"₹{paise // 100:,}" if paise % 100 == 0 else f"₹{paise / 100:,.2f}"


def plan_json(key, spec):
    inr = spec["prices"]["INR"]
    label = rupees(inr) + {"monthly": " a month", "yearly": " a year", "lifetime": " once"}[spec["period"]]
    return {"name": NAMES[spec["tier"]], "tier": spec["tier"], "kind": spec["kind"], "period": spec["period"], "label": label, "amount_paise": inr, "prices": spec["prices"]}


def list_plans(db: Session = Depends(get_db)):
    """Return all available subscription plans."""
    if not is_enabled(db, "billing"):
        return {"plans": {"free": {**PLANS["free"], "ai_scans_per_day": daily_ai_limit()}}, "currency": "USD", "billing_enabled": False, "note": "TrackCal currently offers a free plan. Paid checkout is not connected; no unlimited AI usage is offered."}
    return {"plans": {"free": {**PLANS["free"], "ai_scans_per_day": billing.free_ai_limit()}, **{key: plan_json(key, spec) for key, spec in billing.PLANS.items()}},
            "currency": "INR", "currencies": list(billing.CURRENCIES), "billing_enabled": True,
            "premium_features": billing.FEATURES, "plus_features": billing.PLUS_FEATURES, "family_features": billing.FAMILY_FEATURES, "always_free": ALWAYS_FREE, "trial_days": billing.TRIAL_DAYS,
            "refund_days": billing.REFUND_DAYS, "no_ads": billing.NO_ADS,
            "note": "Cancel any time; Premium stays until the end of the period you paid for."}


def refundable(db, user, sub):
    """The payment the person can still take back themselves (once ever, within 7 days of paying), or None."""
    if not sub or sub.refund_used_at: return None
    since = billing.utcnow() - timedelta(days=billing.REFUND_DAYS)
    return (db.query(models.Payment).filter(models.Payment.user_id == str(user.id), models.Payment.kind.in_(("subscription", "lifetime")),
                                            models.Payment.status == "succeeded", models.Payment.refunded_minor == 0, models.Payment.created_at >= since)
            .order_by(models.Payment.created_at.desc()).first())


def subscription_status(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    sub = db.query(models.Subscription).filter(models.Subscription.user_id == user.id).first()
    if not is_enabled(db, "billing"):
        if not sub:
            return {"plan": "free", "status": "free", "features": PLANS["free"]["features"], "ai_scans_per_day": daily_ai_limit(), "billing_enabled": False}
        plan_info = PLANS.get(sub.plan_id, PLANS["free"])
        return {
            "plan": sub.plan_id, "status": sub.status.value, "features": plan_info.get("features", []), "ai_scans_per_day": daily_ai_limit(),
            "billing_enabled": False, "legacy_plan_requires_review": sub.plan_id != "free", "ai_scans_used_today": sub.ai_scans_used_today,
            "current_period_end": sub.current_period_end.isoformat() if sub.current_period_end else None,
            "trial_ends_at": sub.trial_ends_at.isoformat() if sub.trial_ends_at else None,
        }
    perks = billing.entitlements(db, user)
    refund = refundable(db, user, sub)
    return {"plan": "family_member" if perks["family_covered"] else sub.plan_id if sub and perks["premium"] else "free", "status": sub.status.value if sub else "free", "billing_enabled": True, **perks,
            "ai_scans_per_day": perks["ai_daily_limit"], "trial_ends_at": iso(sub.trial_ends_at) if sub else None,
            "current_period_end": iso(sub.current_period_end) if sub else None, "cancelled_at": iso(sub.cancelled_at) if sub else None,
            "scheduled_plan": sub.scheduled_plan_id if sub and perks["premium"] else None,
            "currency": sub.currency if sub and perks["premium"] and sub.currency else None,   # None: not fixed yet, the page offers a choice
            "refund": {"amount": refund.amount_cents, "currency": refund.currency, "until": iso(refund.created_at + timedelta(days=billing.REFUND_DAYS))} if refund else None,
            "trial_available": not (sub and sub.trial_ends_at), "checkout_configured": billing.gateway() is not None,
            "operator": user.role == models.UserRole.admin}   # shows the ₹1 payment check and refunds on the Premium page


def billing_history(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    sub = db.query(models.Subscription).filter(models.Subscription.user_id == user.id).first()
    query = db.query(models.Payment).filter((models.Payment.user_id == str(user.id)) | ((models.Payment.subscription_id == sub.id) if sub else False))
    payments = query.order_by(models.Payment.created_at.desc()).all()
    papers = {(i.payment_id, i.kind): i for i in db.query(models.Invoice).filter(models.Invoice.payment_id.in_([p.id for p in payments]))
              .order_by(models.Invoice.issued_at, models.Invoice.number).all()} if payments else {}   # the latest credit note when there are several
    return {"payments": [{"id": p.id, "amount_usd": p.amount_cents / 100, "amount": p.amount_cents / 100, "amount_minor": p.amount_cents, "currency": p.currency,
                          "status": p.status, "kind": p.kind, "plan": p.plan_id, "refunded": (p.refunded_minor or 0), "created_at": p.created_at.isoformat(),
                          "invoice_id": getattr(papers.get((p.id, "invoice")), "id", None), "credit_note_id": getattr(papers.get((p.id, "credit_note")), "id", None)}
                         for p in payments]}


class CancelRequest(BaseModel):
    reason: str = ""


def cancel_subscription(req: CancelRequest, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    sub = db.query(models.Subscription).filter(models.Subscription.user_id == user.id).first()
    if not sub or sub.plan_id == "free":
        raise HTTPException(400, "No active subscription to cancel")
    if getattr(sub, "lifetime", False): raise HTTPException(400, "Premium for life has nothing to cancel: it never renews.")
    if sub.plan_id not in billing.PLANS or not sub.external_subscription_id or not is_enabled(db, "billing"):  # legacy plans refuse first
        raise HTTPException(503, "Billing is not connected. No provider subscription has been cancelled or changed; contact the operator to review this legacy record.")
    sub = billing.subscription(db, user.id, lock=True)
    if sub.status.value in ("cancelled", "expired"): return subscription_status(user, db)
    gateway = billing.gateway()
    if gateway is None: raise HTTPException(503, "Payments aren't configured yet. Nothing was changed.")
    try: gateway.cancel(sub.external_subscription_id)
    except Exception: raise HTTPException(502, "Razorpay didn't confirm the cancellation. Nothing was changed; please try again.")
    sub.status, sub.cancelled_at, sub.scheduled_plan_id = models.SubscriptionStatus.cancelled, billing.utcnow(), None
    db.commit()
    return subscription_status(user, db)


class CheckoutRequest(BaseModel):
    plan: Literal["premium_monthly", "premium_annual", "plus_monthly", "plus_annual", "premium_lifetime", "coach_monthly", "coach_annual"]
    currency: Optional[Literal["INR", "USD", "EUR", "GBP"]] = None


def start_order(db, user, gateway, product, currency):
    amount, currency = billing.price(product, currency)
    try: order = gateway.create_order(amount, currency, f"{product}:{user.id}", {"user_id": str(user.id), "product": product})
    except Exception: raise HTTPException(502, "Razorpay is unavailable right now. You haven't been charged; please try again.")
    db.add(models.BillingOrder(id=order["id"], user_id=str(user.id), product=product, amount_minor=amount, currency=currency))
    db.commit()
    return {"order_id": order["id"], "amount": amount, "currency": currency, "key_id": gateway.key_id, "prefill": {"email": user.email}}


def checkout(data: CheckoutRequest, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    if not is_enabled(db, "billing"): raise HTTPException(404, "Premium isn't available yet.")
    if not user.email_verified and os.getenv("APP_ENV") == "production": raise HTTPException(403, "Verify your email before subscribing.")
    spec = billing.PLANS[data.plan]
    if user.is_minor: raise HTTPException(403, "Ask a parent: plans are bought by adults.")
    if billing.family_payer(db, user.id): raise HTTPException(409, "Your family's plan already gives you Premium.")
    coach_plan = spec["tier"] == "coach"
    if coach_plan and user.role not in (models.UserRole.professional, models.UserRole.admin): raise HTTPException(403, "The Coach plan is for verified coach accounts.")
    from services.abuse_limits import consume
    consume(db, "billing-checkout", str(user.id), 10, 3600)
    gateway = billing.gateway()
    if gateway is None: raise HTTPException(503, "Payments aren't configured yet. You haven't been charged.")
    db.query(models.User).filter_by(id=user.id).with_for_update().first()
    sub = billing.subscription(db, user.id, lock=True)
    currency = billing.currency_for(db, user, sub, data.currency)
    if spec["kind"] == "lifetime":
        if sub and sub.lifetime and billing.entitled(sub): raise HTTPException(409, "You already have Premium for life.")
        started = start_order(db, user, gateway, data.plan, currency)
        return {**started, "name": "TrackCal Premium", "description": "Premium for life, paid once"}
    amount, currency = billing.price(data.plan, currency)
    plan_id = billing.razorpay_plan_id(data.plan, currency)
    if not plan_id: raise HTTPException(503, "Payments aren't configured yet. You haven't been charged.")
    if sub and billing.entitled(sub):
        if sub.lifetime: raise HTTPException(409, "You already have Premium for life.")
        if coach_plan and billing.tier(sub.plan_id) != "coach": raise HTTPException(409, "Cancel Premium first: the Coach plan includes everything in Premium. You keep Premium until the end of the period you paid for.")
        if billing.tier(sub.plan_id) != spec["tier"] and sub.status.value != "cancelled": raise HTTPException(409, "You already have a plan. Switch it instead; the change starts at your next renewal.")
        raise HTTPException(409, "You already have Premium.")
    trial = not (sub and sub.trial_ends_at)  # one free trial per person
    now = billing.utcnow()
    try:
        created = gateway.create_subscription(plan_id, spec["total_count"], now + timedelta(days=billing.TRIAL_DAYS) if trial else None, {"user_id": str(user.id), "plan": data.plan})
    except Exception:
        raise HTTPException(502, "Razorpay is unavailable right now. You haven't been charged; please try again.")
    if not sub: sub = models.Subscription(user_id=user.id); db.add(sub)
    sub.plan_id, sub.platform, sub.external_subscription_id, sub.currency, sub.lifetime = data.plan, "razorpay", created["id"], currency, False
    sub.status, sub.cancelled_at, sub.current_period_start, sub.current_period_end, sub.scheduled_plan_id = models.SubscriptionStatus.free, None, None, None, None
    sub.trial_ends_at = sub.trial_ends_at if not trial else None  # set when the mandate is verified
    db.commit()
    name = {"coach": "TrackCal Coach", "plus": "TrackCal Premium+", "family": "TrackCal Family"}.get(spec["tier"], "TrackCal Premium")
    return {"subscription_id": created["id"], "key_id": gateway.key_id, "trial_days": billing.TRIAL_DAYS if trial else 0, "amount": amount, "currency": currency,
            "name": name, "description": plan_json(data.plan, spec)["label"] + (f" after a {billing.TRIAL_DAYS}-day free trial" if trial else ""),
            "prefill": {"email": user.email}}


class VerifyRequest(BaseModel):
    razorpay_payment_id: str = Field(min_length=6, max_length=64)
    razorpay_subscription_id: Optional[str] = Field(default=None, min_length=6, max_length=64)
    razorpay_order_id: Optional[str] = Field(default=None, min_length=6, max_length=64)
    razorpay_signature: str = Field(min_length=32, max_length=128)


def verify(data: VerifyRequest, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Called by the browser after Razorpay Checkout. Webhooks remain the source of truth for later changes."""
    if not is_enabled(db, "billing"): raise HTTPException(404, "Premium isn't available yet.")
    gateway = billing.gateway()
    if gateway is None: raise HTTPException(503, "Payments aren't configured yet.")
    if data.razorpay_order_id:
        order = db.query(models.BillingOrder).filter_by(id=data.razorpay_order_id, user_id=str(user.id)).with_for_update().first()
        if not order: raise HTTPException(404, "Subscription not found.")
        if not gateway.verify_order(order.id, data.razorpay_payment_id, data.razorpay_signature):
            raise HTTPException(400, "The payment confirmation didn't check out. You haven't been given Premium; contact support if you were charged.")
        if order.status != "paid":
            payment = {"id": data.razorpay_payment_id, "amount": order.amount_minor, "currency": order.currency}
            if order.product == "expert_session":
                from routers.experts import settle
                settle(db, order, payment)
            elif order.product == "premium_lifetime":
                running = billing.grant_lifetime(db, user.id, order, payment)
                if running:
                    try: gateway.cancel(running, now=True)        # never charged again; a webhook confirms it later
                    except Exception: pass
            else:
                order.status, order.paid_at = "paid", billing.utcnow()
                billing.record_payment(db, user.id, billing.subscription(db, user.id), payment, "check", order.product, order.id)
        db.commit()
        return subscription_status(user, db)
    sub = billing.subscription(db, user.id, lock=True)
    if not data.razorpay_subscription_id or not sub or sub.external_subscription_id != data.razorpay_subscription_id: raise HTTPException(404, "Subscription not found.")
    if not gateway.verify_checkout(data.razorpay_payment_id, data.razorpay_subscription_id, data.razorpay_signature):
        raise HTTPException(400, "The payment confirmation didn't check out. You haven't been given Premium; contact support if you were charged.")
    now = billing.utcnow()
    if sub.status.value == "free":  # first confirmation only; a repeat changes nothing
        trial = sub.trial_ends_at is None and not db.query(models.Payment).filter_by(subscription_id=sub.id).first()
        if trial: sub.status, sub.trial_ends_at = models.SubscriptionStatus.trialing, now + timedelta(days=billing.TRIAL_DAYS)
        else: sub.status, sub.current_period_start, sub.current_period_end = models.SubscriptionStatus.active, now, now + timedelta(days=billing.PLANS[sub.plan_id]["days"])
    db.commit()
    return subscription_status(user, db)


class SwitchRequest(BaseModel):
    plan: Literal["premium_monthly", "premium_annual", "plus_monthly", "plus_annual"]


def switch_plan(data: SwitchRequest, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Premium ⇄ Premium+ (or monthly ⇄ yearly) from the next renewal: the current period, already paid for, stays as it is."""
    if not is_enabled(db, "billing"): raise HTTPException(404, "Premium isn't available yet.")
    gateway = billing.gateway()
    if gateway is None: raise HTTPException(503, "Payments aren't configured yet. Nothing was changed.")
    sub = billing.subscription(db, user.id, lock=True)
    if not sub or not billing.entitled(sub) or sub.lifetime or billing.tier(sub.plan_id) == "coach" or sub.status.value != "active":
        raise HTTPException(409, "Plans can be switched while a paid subscription is running (after the free trial).")
    if data.plan == sub.plan_id and not sub.scheduled_plan_id: return subscription_status(user, db)
    plan_id = billing.razorpay_plan_id(data.plan, sub.currency or "INR")
    if not plan_id: raise HTTPException(503, "Payments aren't configured yet. Nothing was changed.")
    try: gateway.change_plan(sub.external_subscription_id, plan_id)
    except Exception: raise HTTPException(502, "Razorpay couldn't change this plan (plans paid by UPI can't be changed). Nothing was changed; you can cancel and choose the new plan when this one ends.")
    sub.scheduled_plan_id = None if data.plan == sub.plan_id else data.plan
    db.commit()
    return subscription_status(user, db)


def refund_payment(db, gateway, payment, amount, reason, end_access):
    if payment.provider != "razorpay" or not payment.external_payment_id: raise HTTPException(400, "This payment can't be refunded here.")
    left = payment.amount_cents - (payment.refunded_minor or 0)
    if left <= 0: raise HTTPException(409, "This payment has already been refunded.")
    amount = min(int(amount or left), left)
    try: refund = gateway.refund(payment.external_payment_id, amount, {"reason": reason[:200]})
    except Exception: raise HTTPException(502, "Razorpay didn't confirm the refund. Nothing was changed; please try again.")
    billing.record_refund(db, payment, refund.get("id"), amount, end_access=end_access)
    return amount


class RefundRequest(BaseModel):
    reason: str = Field(default="", max_length=200)


def refund(data: RefundRequest, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Changed your mind: within 7 days of a payment, once, the money back and the plan ends now."""
    if not is_enabled(db, "billing"): raise HTTPException(404, "Premium isn't available yet.")
    gateway = billing.gateway()
    if gateway is None: raise HTTPException(503, "Payments aren't configured yet. Nothing was changed.")
    sub = billing.subscription(db, user.id, lock=True)
    payment = refundable(db, user, sub)
    if not payment: raise HTTPException(409, tr("There's no payment to refund: refunds are for a payment in the last {n} days, once. Contact support for anything else.", n=billing.REFUND_DAYS))
    running = sub.external_subscription_id if sub.external_subscription_id and not sub.lifetime and sub.status.value in ("trialing", "active", "past_due") else None
    refund_payment(db, gateway, payment, None, data.reason or "cooling-off refund", end_access=True)
    sub.refund_used_at, sub.scheduled_plan_id = billing.utcnow(), None
    db.commit()
    if running:
        try: gateway.cancel(running, now=True)
        except Exception: pass      # the plan has ended here already; Razorpay's own cancel webhook follows
    return subscription_status(user, db)


class AdminRefundRequest(BaseModel):
    payment_id: str = Field(min_length=36, max_length=36)
    amount: Optional[int] = Field(default=None, gt=0)
    end_access: bool = False
    reason: str = Field(default="", max_length=200)


def admin_refund(data: AdminRefundRequest, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """The operator refunds any payment, in full or in part, and chooses whether the plan ends."""
    if user.role != models.UserRole.admin: raise HTTPException(403, "Only an administrator can do this.")
    gateway = billing.gateway()
    if gateway is None: raise HTTPException(503, "Payments aren't configured yet. Nothing was changed.")
    payment = db.query(models.Payment).filter_by(id=data.payment_id).with_for_update().first()
    if not payment: raise HTTPException(404, "Payment not found.")
    amount = refund_payment(db, gateway, payment, data.amount, data.reason or "operator refund", data.end_access)
    db.commit()
    return {"refunded": amount, "currency": payment.currency, "status": payment.status}


def payment_check(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """The operator's ₹1 live check: a real order through the whole path (checkout, verify, webhook, invoice). Grants
    nothing; refund it afterwards with admin/refund."""
    if user.role != models.UserRole.admin: raise HTTPException(403, "Only an administrator can do this.")
    if not is_enabled(db, "billing"): raise HTTPException(404, "Premium isn't available yet.")
    gateway = billing.gateway()
    if gateway is None: raise HTTPException(503, "Payments aren't configured yet. You haven't been charged.")
    return {**start_order(db, user, gateway, "payment_check", "INR"), "name": "TrackCal", "description": "Payment check (₹1)"}


def list_invoices(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    rows = db.query(models.Invoice).filter_by(user_id=str(user.id)).order_by(models.Invoice.issued_at.desc(), models.Invoice.number.desc()).limit(200).all()
    return {"invoices": [invoices.as_json(i) for i in rows]}


def get_invoice(invoice_id: str, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row = db.query(models.Invoice).filter_by(id=invoice_id, user_id=str(user.id)).first()
    if not row: raise HTTPException(404, "Invoice not found.")
    found = invoices.as_json(row)
    if row.original_id: found["original_number"] = db.get(models.Invoice, row.original_id).number
    return found


GST_STATES = {f"{n:02d}" for n in range(1, 39)} | {"97"}
GSTIN = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


class BillingDetails(BaseModel):
    legal_name: Optional[str] = Field(default=None, max_length=120)
    address: Optional[str] = Field(default=None, max_length=300)
    state_code: Optional[str] = Field(default=None, max_length=2)
    gstin: Optional[str] = Field(default=None, max_length=15)

    @field_validator("legal_name", "address", "state_code", "gstin")
    @classmethod
    def tidy(cls, value):
        return (value or "").strip() or None



def billing_details_json(row):
    return {"legal_name": row and row.legal_name, "address": row and row.address, "state_code": row and row.state_code, "gstin": row and row.gstin}


def get_billing_details(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    return billing_details_json(db.get(models.BillingProfile, str(user.id)))


def save_billing_details(data: BillingDetails, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """For invoices from now on (issued ones never change). A GSTIN sets the state to the one it belongs to."""
    gstin = data.gstin.upper() if data.gstin else None
    if data.state_code and data.state_code not in GST_STATES: raise HTTPException(422, "Choose a state from the list.")
    if gstin and not GSTIN.match(gstin): raise HTTPException(422, "A GSTIN is 15 characters, like 29ABCDE1234F1Z5.")
    data.gstin = gstin
    if data.gstin and data.state_code and data.gstin[:2] != data.state_code: raise HTTPException(422, "The GSTIN belongs to a different state. Check the state or the GSTIN.")
    row = db.get(models.BillingProfile, str(user.id)) or models.BillingProfile(user_id=str(user.id))
    row.legal_name, row.address, row.gstin = data.legal_name, data.address, data.gstin
    row.state_code = data.gstin[:2] if data.gstin else data.state_code
    db.merge(row); db.commit()
    return billing_details_json(db.get(models.BillingProfile, str(user.id)))
