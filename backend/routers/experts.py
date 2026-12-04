"""Human coaches, dietitians and yoga teachers (Phase 16, flag `experts`).

An expert applies with a public profile; an operator checks the credentials and approves it, which makes the account a
professional one (so it can publish times with /coaching/slots). Members browse approved experts, book a time and pay
through Razorpay Checkout. TrackCal keeps COACH_COMMISSION_PERCENT (15 by default) and the expert earns the rest; the
operator sends earnings and records each payout here.

Money rules (shown to members before they pay):
  - while paying, the time is held for HOLD_MINUTES; if the payment lands after someone else took it, it is refunded;
  - the member cancels CANCEL_HOURS or more before: full refund. Later: no refund, the expert is paid;
  - the expert cancels: always a full refund;
  - "the expert didn't come": the member reports it within DISPUTE_HOURS of the end; the operator refunds or dismisses;
  - earnings are due DISPUTE_HOURS after a session ends, unless it was refunded or is disputed.
Chat: an expert and a member can message each other once they have a session (or the member shares progress with them).
Progress sharing reuses the consent links of routers/coach_clients.py: the member chooses what, and can stop at any time.
"""
import os
import re
from datetime import timedelta
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException, Query
from routers.auth import get_current_active_user
from routers.coach_clients import MAX_COACHES, Share, display_name, summary
from services import billing
from services.abuse_limits import consume
from services.feature_flags import is_enabled
from services.i18n import tr
from timeutil import utcnow

KINDS = ('coach', 'dietitian', 'yoga')
SPECIALTIES = ('weight_loss', 'muscle', 'diabetes', 'pcos', 'heart', 'pregnancy', 'seniors', 'sports', 'running', 'vegetarian', 'gut', 'stress')
LANGUAGES = ('en', 'hi', 'bn', 'mr', 'te', 'ta', 'kn', 'ml', 'gu', 'pa', 'ur', 'es', 'pt', 'id', 'ar', 'fr', 'de')
MIN_PRICE, MAX_PRICE = 9900, 999900          # ₹99 to ₹9,999 a session, or free
HOLD_MINUTES, CANCEL_HOURS, DISPUTE_HOURS = 15, 24, 48
PAYABLE = ('confirmed', 'cancelled_late')     # sessions the expert is paid for
UPI = re.compile(r'^[A-Za-z0-9.\-_]{2,64}@[A-Za-z]{2,32}$')
LINK = re.compile(r'^https://[A-Za-z0-9.\-]+(:\d+)?(/[^\s<>"]*)?$')


def commission_percent():
    try: value = int(os.getenv('COACH_COMMISSION_PERCENT', '15'))
    except ValueError: value = 15
    return max(0, min(50, value))


def require_flag(db):
    if not is_enabled(db, 'experts'): raise HTTPException(404, 'Experts are not available yet.')


def require_admin(user):
    if user.role != models.UserRole.admin: raise HTTPException(403, 'Only an administrator can do this.')


def iso(value):
    return value.isoformat() + 'Z' if value else None


# ── Profiles ───────────────────────────────────────────────────────────────────────────────────────────

class Application(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    kind: Literal['coach', 'dietitian', 'yoga']
    headline: str = Field(min_length=10, max_length=120)
    bio: str = Field(min_length=40, max_length=2000)
    specialties: List[str] = Field(default_factory=list, max_length=6)
    languages: List[str] = Field(min_length=1, max_length=6)
    years: int = Field(default=0, ge=0, le=60)
    credentials: str = Field(min_length=5, max_length=300)
    registration: Optional[str] = Field(default=None, max_length=80)
    price: int = Field(default=0, ge=0, le=MAX_PRICE)              # paise
    session_minutes: Literal[30, 45, 60] = 45
    meeting_link: Optional[str] = Field(default=None, max_length=300)
    payout_upi: Optional[str] = Field(default=None, max_length=80)

    @field_validator('name', 'headline', 'bio', 'credentials', 'registration', 'meeting_link', 'payout_upi')
    @classmethod
    def trimmed(cls, value):
        return value.strip() or None if isinstance(value, str) else value

    @field_validator('specialties')
    @classmethod
    def known_specialties(cls, value):
        if any(item not in SPECIALTIES for item in value): raise ValueError('Choose specialties from the list.')
        return list(dict.fromkeys(value))

    @field_validator('languages')
    @classmethod
    def known_languages(cls, value):
        if any(item not in LANGUAGES for item in value): raise ValueError('Choose languages from the list.')
        return list(dict.fromkeys(value))

    @field_validator('price')
    @classmethod
    def sensible_price(cls, value):
        if value and value < MIN_PRICE: raise ValueError('A paid session costs at least ₹99.')
        if value % 100: raise ValueError('Use whole rupees.')
        return value

    @field_validator('meeting_link')
    @classmethod
    def safe_link(cls, value):
        if value and not LINK.match(value): raise ValueError('Use a video call link that starts with https://')
        return value

    @field_validator('payout_upi')
    @classmethod
    def upi(cls, value):
        if value and not UPI.match(value): raise ValueError('Enter a UPI ID like name@bank.')
        return value


def ratings(db, coach_ids):
    rows = (db.query(models.ExpertReview.coach_id, func.avg(models.ExpertReview.rating), func.count(models.ExpertReview.id))
            .filter(models.ExpertReview.coach_id.in_(coach_ids), models.ExpertReview.hidden.is_(False)).group_by(models.ExpertReview.coach_id).all()) if coach_ids else []
    return {coach: (round(float(avg), 1), count) for coach, avg, count in rows}


def sessions_held(db, coach_ids):
    rows = (db.query(models.CoachSlot.coach_id, func.count(models.CoachBooking.id)).join(models.CoachSlot, models.CoachBooking.slot_id == models.CoachSlot.id)
            .filter(models.CoachSlot.coach_id.in_(coach_ids), models.CoachBooking.status == 'confirmed', models.CoachSlot.ends_at <= utcnow())
            .group_by(models.CoachSlot.coach_id).all()) if coach_ids else []
    return dict(rows)


def free_slots(db, coach_id, limit=200):
    return (db.query(models.CoachSlot).filter(models.CoachSlot.coach_id == coach_id, models.CoachSlot.active.is_(True), models.CoachSlot.starts_at > utcnow(),
                                              models.CoachSlot.reserved_booking_id.is_(None)).order_by(models.CoachSlot.starts_at).limit(limit).all())


def card(db, profile, rating=None, held=0, next_slot=None):
    avg, count = rating or (None, 0)
    return {'id': profile.user_id, 'name': display_name(db, profile.user_id), 'kind': profile.kind, 'headline': profile.headline,
            'specialties': profile.specialties or [], 'languages': profile.languages or [], 'years': profile.years, 'price': profile.price_minor,
            'currency': 'INR', 'session_minutes': profile.session_minutes, 'rating': avg, 'reviews': count, 'sessions': held,
            'next_slot': iso(next_slot.starts_at) if next_slot else None, 'verified': profile.status == 'approved'}


def approved(db, coach_id):
    profile = db.get(models.ExpertProfile, coach_id)
    user = db.get(models.User, coach_id)
    if not profile or profile.status != 'approved' or not user or not user.is_active or user.deleted_at: return None
    return profile


def browse(kind: Optional[str] = None, specialty: Optional[str] = None, language: Optional[str] = None,
           user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); release_expired(db)
    query = (db.query(models.ExpertProfile).join(models.User, models.User.id == models.ExpertProfile.user_id)
             .filter(models.ExpertProfile.status == 'approved', models.User.is_active.is_(True), models.User.deleted_at.is_(None)))
    if kind in KINDS: query = query.filter(models.ExpertProfile.kind == kind)
    rows = query.limit(300).all()
    if specialty in SPECIALTIES: rows = [r for r in rows if specialty in (r.specialties or [])]
    if language in LANGUAGES: rows = [r for r in rows if language in (r.languages or [])]
    ids = [r.user_id for r in rows]
    stars, held = ratings(db, ids), sessions_held(db, ids)
    nexts = dict(db.query(models.CoachSlot.coach_id, func.min(models.CoachSlot.starts_at)).filter(
        models.CoachSlot.coach_id.in_(ids), models.CoachSlot.active.is_(True), models.CoachSlot.starts_at > utcnow(),
        models.CoachSlot.reserved_booking_id.is_(None)).group_by(models.CoachSlot.coach_id).all()) if ids else {}
    cards = [{**card(db, r, stars.get(r.user_id), held.get(r.user_id, 0)), 'next_slot': iso(nexts.get(r.user_id))} for r in rows]
    cards.sort(key=lambda c: (c['next_slot'] is None, -(c['rating'] or 0), c['next_slot'] or ''))
    return {'experts': cards, 'commission_percent': commission_percent()}


def profile(expert_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); release_expired(db)
    row = approved(db, expert_id)
    if not row: raise HTTPException(404, 'This expert is not taking bookings.')
    from routers.coaching import slot_data
    reviews = (db.query(models.ExpertReview).filter_by(coach_id=expert_id, hidden=False).order_by(models.ExpertReview.created_at.desc()).limit(20).all())
    return {'expert': {**card(db, row, ratings(db, [expert_id]).get(expert_id), sessions_held(db, [expert_id]).get(expert_id, 0)),
                       'bio': row.bio, 'credentials': row.credentials, 'registration_checked': bool(row.registration), 'since': iso(row.reviewed_at)},
            'slots': [slot_data(s, db) for s in free_slots(db, expert_id) if s.starts_at <= utcnow() + timedelta(days=60)],
            'reviews': [{'id': r.id, 'rating': r.rating, 'text': r.text, 'at': iso(r.created_at), 'by': first_name(db, r.client_id)} for r in reviews],
            'can_chat': can_chat(db, expert_id, user.id), 'cancel_hours': CANCEL_HOURS, 'hold_minutes': HOLD_MINUTES}


def first_name(db, user_id):
    name = display_name(db, user_id)
    return name.split()[0] if name and name != 'TrackCal member' else None


def mine(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    row = db.get(models.ExpertProfile, user.id)
    out = None
    if row:
        out = {'name': display_name(db, user.id), 'kind': row.kind, 'headline': row.headline, 'bio': row.bio, 'specialties': row.specialties or [],
               'languages': row.languages or [], 'years': row.years, 'credentials': row.credentials, 'registration': row.registration,
               'price': row.price_minor, 'session_minutes': row.session_minutes, 'meeting_link': row.meeting_link, 'payout_upi': row.payout_upi,
               'status': row.status, 'review_note': row.review_note, 'applied_at': iso(row.applied_at)}
    return {'profile': out, 'can_apply': bool(user.email_verified), 'commission_percent': commission_percent(),
            'can_publish': user.role in (models.UserRole.professional, models.UserRole.admin) and bool(user.email_verified) and bool(row and row.status == 'approved')}


def apply(data: Application, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Apply, or change your profile. A change to what the operator checked (kind, qualifications, registration) is
    checked again; everything else changes at once."""
    require_flag(db)
    if not user.email_verified: raise HTTPException(403, 'Verify your email before applying.')
    consume(db, 'expert-apply', str(user.id), 20, 3600)
    now = utcnow()
    row = db.query(models.ExpertProfile).filter_by(user_id=user.id).with_for_update().first()
    checked = row and (row.kind, row.credentials, row.registration) != (data.kind, data.credentials, data.registration)
    if not row:
        row = models.ExpertProfile(user_id=user.id, status='pending', applied_at=now); db.add(row)
    elif row.status == 'rejected' or (checked and row.status in ('approved', 'paused')):
        row.status, row.applied_at, row.review_note = 'pending', now, None
    row.kind, row.headline, row.bio, row.specialties, row.languages = data.kind, data.headline, data.bio, data.specialties, data.languages
    row.years, row.credentials, row.registration, row.price_minor = data.years, data.credentials, data.registration, data.price
    row.session_minutes, row.meeting_link, row.payout_upi, row.updated_at = data.session_minutes, data.meeting_link, data.payout_upi, now
    person = db.query(models.UserProfile).filter_by(user_id=user.id).first()
    if not person: person = models.UserProfile(user_id=user.id); db.add(person)
    person.display_name = data.name
    db.commit()
    return mine(user, db)


class Pause(BaseModel):
    paused: bool


def pause(data: Pause, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Stop taking new bookings for a while (sessions already booked stay)."""
    require_flag(db)
    row = db.query(models.ExpertProfile).filter_by(user_id=user.id).with_for_update().first()
    if not row or row.status not in ('approved', 'paused'): raise HTTPException(409, 'Only an approved profile can be paused.')
    row.status = 'paused' if data.paused else 'approved'
    db.commit()
    return mine(user, db)


# ── Booking and paying ───────────────────────────────────────────────────────────────────────────────

class BookInput(BaseModel):
    slot_id: str = Field(min_length=36, max_length=36)
    share: Share = Field(default_factory=Share)


def release_expired(db, now=None):
    """Bookings left unpaid past their hold give their time back."""
    now = now or utcnow()
    rows = (db.query(models.CoachBooking).filter(models.CoachBooking.status == 'pending_payment', models.CoachBooking.hold_until < now)
            .with_for_update(skip_locked=True).all())
    for booking in rows:
        booking.status = 'expired'
        slot = db.get(models.CoachSlot, booking.slot_id)
        if slot and slot.reserved_booking_id == booking.id: slot.reserved_booking_id = None
    if rows: db.commit()


def start_sharing(db, booking, coach_id, now=None):
    """The member chose, when booking, to share progress with this expert: a consent link like an invite code makes."""
    share = Share(**(booking.share or {}))
    if not any(share.model_dump().values()): return False
    link = db.query(models.CoachClient).filter_by(coach_id=coach_id, client_id=booking.user_id, status='active').first()
    if link: link.share = {k: v or bool((link.share or {}).get(k)) for k, v in share.model_dump().items()}; return True
    if db.query(models.CoachClient).filter_by(client_id=booking.user_id, status='active').count() >= MAX_COACHES: return False
    db.add(models.CoachClient(coach_id=coach_id, client_id=booking.user_id, status='active', share=share.model_dump(), accepted_at=now or utcnow()))
    return True


def confirm(db, booking, slot, now=None):
    booking.status, booking.hold_until = 'confirmed', None
    booking.commission_minor = round(booking.price_minor * commission_percent() / 100) if booking.price_minor else 0
    slot.reserved_booking_id = booking.id
    start_sharing(db, booking, slot.coach_id, now)
    notify(db, slot.coach_id, 'expert_session', booking.id)
    notify(db, booking.user_id, 'expert_session', booking.id)


def notify(db, user_id, kind, code):
    try:
        from services.notifications import _enqueue_now
        with db.begin_nested(): _enqueue_now(db, user_id, kind, code)
    except Exception: pass     # a reminder never blocks a booking


def book(data: BookInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    if not user.email_verified: raise HTTPException(403, 'Verify your email before booking.')
    consume(db, 'expert-book', str(user.id), 20, 3600)
    release_expired(db)
    from routers.coaching import priority_until, slot_data, validate_slot
    db.query(models.User).filter_by(id=user.id).with_for_update().first()
    slot = db.query(models.CoachSlot).filter_by(id=data.slot_id).with_for_update().first()
    validate_slot(slot, user, db)
    expert = approved(db, slot.coach_id)
    if not expert: raise HTTPException(409, 'This expert is not taking bookings.')
    until = priority_until(slot, db)
    if until and not billing.entitlements(db, user)['priority_booking']:
        raise HTTPException(403, tr('Premium members can book this new slot first. It opens to everyone at {time}.', time=iso(until)))
    now = utcnow()
    booking = models.CoachBooking(slot_id=slot.id, user_id=user.id, share=data.share.model_dump(), price_minor=expert.price_minor,
                                  currency='INR' if expert.price_minor else None, created_at=now)
    db.add(booking); db.flush()
    if not expert.price_minor:
        confirm(db, booking, slot, now); db.commit()
        return {'booking': booking_json(db, booking, slot, user.id)}
    if not is_enabled(db, 'billing'): raise HTTPException(503, "Payments aren't available yet. You haven't been charged.")
    gateway = billing.gateway()
    if gateway is None: raise HTTPException(503, "Payments aren't configured yet. You haven't been charged.")
    booking.status, booking.hold_until, slot.reserved_booking_id = 'pending_payment', now + timedelta(minutes=HOLD_MINUTES), booking.id
    try: order = gateway.create_order(expert.price_minor, 'INR', f'session:{booking.id}', {'user_id': str(user.id), 'booking_id': booking.id})
    except Exception:
        db.rollback(); raise HTTPException(502, "Razorpay is unavailable right now. You haven't been charged; please try again.")
    booking.order_id = order['id']
    db.add(models.BillingOrder(id=order['id'], user_id=str(user.id), product='expert_session', amount_minor=expert.price_minor, currency='INR', created_at=now))
    db.commit()
    name = display_name(db, slot.coach_id)
    return {'booking': booking_json(db, booking, slot, user.id), 'order_id': order['id'], 'amount': expert.price_minor, 'currency': 'INR',
            'key_id': gateway.key_id, 'name': 'TrackCal', 'description': tr('Session with {name}', name=name), 'prefill': {'email': user.email},
            'hold_minutes': HOLD_MINUTES}


def settle(db, order, payment_entity, now=None):
    """The member paid (from checkout or the webhook, whichever comes first). Confirms the session, or refunds in full
    if the time was given to someone else after the hold ran out."""
    now = now or utcnow()
    booking = db.query(models.CoachBooking).filter_by(order_id=order.id).with_for_update().first()
    order.status, order.paid_at = 'paid', now
    payment = billing.record_payment(db, order.user_id, None, payment_entity, 'session', 'expert_session', order.id, now)
    if not booking: return payment
    booking.payment_id = payment.id
    slot = db.query(models.CoachSlot).filter_by(id=booking.slot_id).with_for_update().first()
    if booking.status == 'confirmed': return payment
    free = slot and slot.active and slot.starts_at > now and slot.reserved_booking_id in (None, booking.id)
    if booking.status in ('pending_payment', 'expired') and free:
        confirm(db, booking, slot, now)
    else:
        if slot and slot.reserved_booking_id == booking.id: slot.reserved_booking_id = None
        booking.status, booking.cancelled_by, booking.cancelled_at = 'cancelled', booking.cancelled_by or 'system', booking.cancelled_at or now
        refund_booking(db, booking, payment, 'session time no longer available', strict=False)
    return payment


def refund_booking(db, booking, payment=None, reason='', strict=True):
    """Everything left on the session's payment, back to the member. strict: fail loudly (a person is waiting)."""
    payment = payment or (db.query(models.Payment).filter_by(id=booking.payment_id).with_for_update().first() if booking.payment_id else None)
    if not payment: return 0
    left = payment.amount_cents - (payment.refunded_minor or 0)
    if left <= 0: return 0
    gateway = billing.gateway()
    try:
        if gateway is None: raise RuntimeError('no gateway')
        refund = gateway.refund(payment.external_payment_id, left, {'reason': reason[:200], 'booking_id': booking.id})
    except Exception:
        if strict: raise HTTPException(502, "Razorpay didn't confirm the refund. Nothing was changed; please try again.")
        booking.disputed_at, booking.dispute_reason = booking.disputed_at or utcnow(), 'Automatic refund failed: refund this payment by hand.'
        return 0
    billing.record_refund(db, payment, refund.get('id'), left)
    return left


class VerifyInput(BaseModel):
    razorpay_order_id: str = Field(min_length=6, max_length=64)
    razorpay_payment_id: str = Field(min_length=6, max_length=64)
    razorpay_signature: str = Field(min_length=32, max_length=128)


def verify(data: VerifyInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    gateway = billing.gateway()
    if gateway is None: raise HTTPException(503, "Payments aren't configured yet.")
    order = db.query(models.BillingOrder).filter_by(id=data.razorpay_order_id, user_id=str(user.id), product='expert_session').with_for_update().first()
    if not order: raise HTTPException(404, 'Session not found.')
    if not gateway.verify_order(order.id, data.razorpay_payment_id, data.razorpay_signature):
        raise HTTPException(400, "The payment confirmation didn't check out. Your session isn't booked yet; contact support if you were charged.")
    if order.status != 'paid': settle(db, order, {'id': data.razorpay_payment_id, 'amount': order.amount_minor, 'currency': order.currency})
    db.commit()
    booking = db.query(models.CoachBooking).filter_by(order_id=order.id).first()
    return {'booking': booking_json(db, booking, db.get(models.CoachSlot, booking.slot_id), user.id)}


def booking_json(db, booking, slot, viewer):
    now = utcnow()
    hosting = slot.coach_id == viewer
    expert = db.get(models.ExpertProfile, slot.coach_id)
    paid = bool(booking.payment_id)
    upcoming = slot.starts_at > now
    confirmed = booking.status == 'confirmed'
    reviewed = db.query(models.ExpertReview.id).filter_by(booking_id=booking.id).first() is not None
    out = {'id': booking.id, 'slot_id': slot.id, 'starts_at': iso(slot.starts_at), 'ends_at': iso(slot.ends_at), 'status': booking.status,
           'hosting': hosting, 'expert': {'id': slot.coach_id, 'name': display_name(db, slot.coach_id), 'kind': expert.kind if expert else 'coach'},
           'member': {'id': booking.user_id, 'name': display_name(db, booking.user_id)} if hosting else None,
           'price': booking.price_minor, 'currency': booking.currency or 'INR', 'paid': paid, 'hold_until': iso(booking.hold_until),
           'meeting_link': expert.meeting_link if expert and confirmed else None, 'share': booking.share or {},
           'refunded': 0, 'disputed': bool(booking.disputed_at and not booking.dispute_outcome), 'dispute_outcome': booking.dispute_outcome,
           'cancelled_by': booking.cancelled_by, 'reviewed': reviewed}
    if paid:
        payment = db.get(models.Payment, booking.payment_id)
        out['refunded'] = payment.refunded_minor or 0 if payment else 0
        if hosting: out['earning'] = booking.price_minor - booking.commission_minor if booking.status in PAYABLE else 0
    out['can_cancel'] = confirmed and upcoming
    out['refund_if_cancelled'] = paid and confirmed and upcoming and (hosting or slot.starts_at - now >= timedelta(hours=CANCEL_HOURS))
    out['can_move'] = confirmed and not hosting and upcoming and slot.starts_at - now >= timedelta(hours=CANCEL_HOURS)
    ended = slot.ends_at <= now
    out['can_review'] = confirmed and not hosting and ended and not reviewed
    out['can_report'] = (confirmed and paid and not hosting and slot.starts_at <= now and now <= slot.ends_at + timedelta(hours=DISPUTE_HOURS)
                         and not booking.disputed_at)
    return out


def my_bookings(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); release_expired(db)
    rows = (db.query(models.CoachBooking, models.CoachSlot).join(models.CoachSlot, models.CoachBooking.slot_id == models.CoachSlot.id)
            .filter((models.CoachBooking.user_id == user.id) | (models.CoachSlot.coach_id == user.id), models.CoachBooking.status != 'expired')
            .order_by(models.CoachSlot.starts_at.desc()).limit(200).all())
    return {'bookings': [booking_json(db, b, s, user.id) for b, s in rows], 'cancel_hours': CANCEL_HOURS, 'dispute_hours': DISPUTE_HOURS}


def locked(db, booking_id, user):
    booking = db.query(models.CoachBooking).filter_by(id=booking_id).with_for_update().first()
    slot = db.query(models.CoachSlot).filter_by(id=booking.slot_id).with_for_update().first() if booking else None
    if not booking or user.id not in (booking.user_id, slot.coach_id): raise HTTPException(404, 'Session not found.')
    return booking, slot


def cancel(booking_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    booking, slot = locked(db, booking_id, user)
    now, by_expert = utcnow(), slot.coach_id == user.id
    if booking.status == 'pending_payment' and not by_expert:      # gave up while paying: the time goes back now
        booking.status, booking.cancelled_by, booking.cancelled_at = 'cancelled', 'member', now
        if slot.reserved_booking_id == booking.id: slot.reserved_booking_id = None
        db.commit(); return {'status': 'cancelled', 'refunded': 0}
    if booking.status != 'confirmed': raise HTTPException(409, 'This session is already cancelled.')
    if slot.starts_at <= now: raise HTTPException(409, "Sessions that have started can't be cancelled. Report a problem instead.")
    refunded = 0
    if booking.payment_id and (by_expert or slot.starts_at - now >= timedelta(hours=CANCEL_HOURS)):
        refunded = refund_booking(db, booking, reason='cancelled by the expert' if by_expert else 'cancelled in time')
    late = bool(booking.payment_id) and not refunded and not by_expert     # too late for a refund: the expert is still paid
    booking.status, booking.cancelled_by, booking.cancelled_at = 'cancelled_late' if late else 'cancelled', 'expert' if by_expert else 'member', now
    if refunded: booking.commission_minor = 0
    if slot.reserved_booking_id == booking.id: slot.reserved_booking_id = None
    if by_expert: slot.active = False          # the expert can't make that time: nobody else should book it
    notify(db, booking.user_id if by_expert else slot.coach_id, 'expert_session', f'{booking.id}:cancelled')
    db.commit()
    return {'status': 'cancelled', 'refunded': refunded}


class MoveInput(BaseModel):
    slot_id: str = Field(min_length=36, max_length=36)


def move(booking_id: str, data: MoveInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """The member moves to another time with the same expert, up to CANCEL_HOURS before; the price stays."""
    require_flag(db)
    from routers.coaching import validate_slot
    booking, old = locked(db, booking_id, user)
    if booking.user_id != user.id or booking.status != 'confirmed': raise HTTPException(404, 'Session not found.')
    if old.starts_at - utcnow() < timedelta(hours=CANCEL_HOURS): raise HTTPException(409, tr('Sessions can be moved up to {n} hours before they start.', n=CANCEL_HOURS))
    slot = db.query(models.CoachSlot).filter_by(id=data.slot_id).with_for_update().first()
    if not slot or slot.coach_id != old.coach_id: raise HTTPException(409, 'Choose another time with the same expert.')
    validate_slot(slot, user, db, booking.id)
    old.reserved_booking_id, slot.reserved_booking_id, booking.slot_id = None, booking.id, slot.id
    notify(db, slot.coach_id, 'expert_session', f'{booking.id}:{slot.id}')
    db.commit()
    return {'booking': booking_json(db, booking, slot, user.id)}


class ReviewInput(BaseModel):
    rating: int = Field(ge=1, le=5)
    text: Optional[str] = Field(default=None, max_length=600)


def review(booking_id: str, data: ReviewInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    booking, slot = locked(db, booking_id, user)
    if booking.user_id != user.id or booking.status != 'confirmed' or slot.ends_at > utcnow(): raise HTTPException(409, 'You can rate a session after it ends.')
    if db.query(models.ExpertReview.id).filter_by(booking_id=booking.id).first(): raise HTTPException(409, 'You have already rated this session.')
    db.add(models.ExpertReview(booking_id=booking.id, coach_id=slot.coach_id, client_id=user.id, rating=data.rating, text=(data.text or '').strip() or None))
    db.commit()
    return {'booking': booking_json(db, booking, slot, user.id)}


class ReportInput(BaseModel):
    reason: str = Field(min_length=5, max_length=300)


def report(booking_id: str, data: ReportInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """The expert didn't come, or the session didn't happen: the operator looks at it and decides about a refund."""
    require_flag(db)
    booking, slot = locked(db, booking_id, user)
    now = utcnow()
    if booking.user_id != user.id or booking.status != 'confirmed' or not booking.payment_id: raise HTTPException(404, 'Session not found.')
    if not slot.starts_at <= now <= slot.ends_at + timedelta(hours=DISPUTE_HOURS): raise HTTPException(409, tr('Problems can be reported from the start of a session until {n} hours after it ends.', n=DISPUTE_HOURS))
    if booking.disputed_at: raise HTTPException(409, 'You have already reported this session.')
    booking.disputed_at, booking.dispute_reason = now, data.reason.strip()
    db.commit()
    return {'booking': booking_json(db, booking, slot, user.id)}


# ── Chat ───────────────────────────────────────────────────────────────────────────────────────────────

def can_chat(db, coach_id, client_id):
    if coach_id == client_id: return False
    booked = (db.query(models.CoachBooking.id).join(models.CoachSlot, models.CoachBooking.slot_id == models.CoachSlot.id)
              .filter(models.CoachSlot.coach_id == coach_id, models.CoachBooking.user_id == client_id, models.CoachBooking.status == 'confirmed').first())
    return bool(booked or db.query(models.CoachClient.id).filter_by(coach_id=coach_id, client_id=client_id, status='active').first())


def threads(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    pairs = set()
    for coach_id, client_id in (db.query(models.CoachSlot.coach_id, models.CoachBooking.user_id).join(models.CoachSlot, models.CoachBooking.slot_id == models.CoachSlot.id)
                                .filter(models.CoachBooking.status == 'confirmed', (models.CoachBooking.user_id == user.id) | (models.CoachSlot.coach_id == user.id)).distinct()):
        pairs.add((coach_id, client_id))
    for coach_id, client_id in db.query(models.CoachClient.coach_id, models.CoachClient.client_id).filter(
            models.CoachClient.status == 'active', (models.CoachClient.coach_id == user.id) | (models.CoachClient.client_id == user.id)):
        pairs.add((coach_id, client_id))
    out = []
    for coach_id, client_id in pairs:
        other = client_id if coach_id == user.id else coach_id
        last = (db.query(models.ExpertMessage).filter_by(coach_id=coach_id, client_id=client_id).order_by(models.ExpertMessage.created_at.desc()).first())
        unread = db.query(func.count(models.ExpertMessage.id)).filter(models.ExpertMessage.coach_id == coach_id, models.ExpertMessage.client_id == client_id,
                                                                      models.ExpertMessage.sender_id != user.id, models.ExpertMessage.read_at.is_(None)).scalar()
        out.append({'coach_id': coach_id, 'client_id': client_id, 'name': display_name(db, other), 'role': 'member' if coach_id == user.id else 'expert',
                    'last': {'body': last.body[:120], 'at': iso(last.created_at), 'mine': last.sender_id == user.id} if last else None, 'unread': unread})
    out.sort(key=lambda t: (t['last'] or {}).get('at') or '', reverse=True)
    return {'threads': out}


def pair(db, coach_id, client_id, user):
    if user.id not in (coach_id, client_id) or not can_chat(db, coach_id, client_id): raise HTTPException(404, 'Conversation not found.')


def message_json(row, viewer):
    return {'id': row.id, 'body': row.body, 'at': iso(row.created_at), 'mine': row.sender_id == viewer, 'read': bool(row.read_at)}


def messages(coach_id: str, client_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); pair(db, coach_id, client_id, user)
    rows = (db.query(models.ExpertMessage).filter_by(coach_id=coach_id, client_id=client_id).order_by(models.ExpertMessage.created_at.desc()).limit(200).all())
    now = utcnow()
    for row in rows:
        if row.sender_id != user.id and not row.read_at: row.read_at = now
    db.commit()
    other = client_id if coach_id == user.id else coach_id
    return {'messages': [message_json(r, user.id) for r in reversed(rows)], 'name': display_name(db, other), 'role': 'member' if coach_id == user.id else 'expert'}


class MessageInput(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


def send(coach_id: str, client_id: str, data: MessageInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); pair(db, coach_id, client_id, user)
    text = data.body.strip()
    if not text: raise HTTPException(422, 'Write a message first.')
    consume(db, 'expert-message', str(user.id), 60, 3600)
    row = models.ExpertMessage(coach_id=coach_id, client_id=client_id, sender_id=user.id, body=text, created_at=utcnow())
    db.add(row)
    other = client_id if coach_id == user.id else coach_id
    notify(db, other, 'expert_message', f'{coach_id}:{client_id}:{int(row.created_at.timestamp()) // 900}')   # at most one every 15 minutes
    db.commit()
    return {'message': message_json(row, user.id)}


# ── The expert's studio ───────────────────────────────────────────────────────────────────────────────

def earning_state(booking, slot, now):
    if booking.payout_id: return 'paid_out'
    if booking.status not in PAYABLE: return 'refunded' if booking.payment_id else 'cancelled'
    if booking.disputed_at and not booking.dispute_outcome: return 'disputed'
    if slot.ends_at > now: return 'upcoming'
    if now < slot.ends_at + timedelta(hours=DISPUTE_HOURS): return 'held'
    return 'due'


def paid_sessions(db, coach_id):
    return (db.query(models.CoachBooking, models.CoachSlot).join(models.CoachSlot, models.CoachBooking.slot_id == models.CoachSlot.id)
            .filter(models.CoachSlot.coach_id == coach_id, models.CoachBooking.payment_id.isnot(None)).order_by(models.CoachSlot.starts_at.desc()).all())


def earnings(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    now, rows, totals = utcnow(), [], {'upcoming': 0, 'held': 0, 'due': 0, 'paid_out': 0}
    for booking, slot in paid_sessions(db, user.id):
        state = earning_state(booking, slot, now)
        earning = booking.price_minor - booking.commission_minor if state in ('upcoming', 'held', 'due', 'paid_out', 'disputed') else 0
        if state in totals: totals[state] += earning
        rows.append({'id': booking.id, 'starts_at': iso(slot.starts_at), 'member': display_name(db, booking.user_id), 'price': booking.price_minor,
                     'commission': booking.commission_minor if earning else 0, 'earning': earning, 'state': state})
    payouts = db.query(models.ExpertPayout).filter_by(coach_id=user.id).order_by(models.ExpertPayout.created_at.desc()).limit(50).all()
    return {'sessions': rows[:200], 'totals': totals, 'currency': 'INR', 'commission_percent': commission_percent(), 'dispute_hours': DISPUTE_HOURS,
            'payouts': [{'id': p.id, 'amount': p.amount_minor, 'reference': p.reference, 'sessions': p.sessions, 'at': iso(p.created_at)} for p in payouts]}


def clients(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """What members chose to share with this expert, as daily summaries (never meals, photos or notes)."""
    require_flag(db)
    links = db.query(models.CoachClient).filter_by(coach_id=user.id, status='active').order_by(models.CoachClient.accepted_at).all()
    return {'clients': [{**summary(db, link, 7), 'client_id': link.client_id} for link in links]}


# ── The operator ───────────────────────────────────────────────────────────────────────────────────────

def applications(status: str = Query('pending'), user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); require_admin(user)
    rows = (db.query(models.ExpertProfile).filter_by(status=status if status in ('pending', 'approved', 'rejected', 'paused') else 'pending')
            .order_by(models.ExpertProfile.applied_at).limit(200).all())
    out = []
    for row in rows:
        person = db.get(models.User, row.user_id)
        out.append({'id': row.user_id, 'name': display_name(db, row.user_id), 'email': person.email if person else None, 'kind': row.kind,
                    'headline': row.headline, 'bio': row.bio, 'credentials': row.credentials, 'registration': row.registration, 'years': row.years,
                    'specialties': row.specialties or [], 'languages': row.languages or [], 'price': row.price_minor, 'status': row.status,
                    'review_note': row.review_note, 'applied_at': iso(row.applied_at)})
    return {'applications': out}


class Decision(BaseModel):
    decision: Literal['approve', 'reject', 'pause']
    note: Optional[str] = Field(default=None, max_length=300)


def decide(expert_id: str, data: Decision, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); require_admin(user)
    row = db.query(models.ExpertProfile).filter_by(user_id=expert_id).with_for_update().first()
    person = db.query(models.User).filter_by(id=expert_id).with_for_update().first()
    if not row or not person: raise HTTPException(404, 'Application not found.')
    note = (data.note or '').strip() or None
    if data.decision == 'reject' and not note: raise HTTPException(422, 'Say why, so the applicant can fix it.')
    row.status = {'approve': 'approved', 'reject': 'rejected', 'pause': 'paused'}[data.decision]
    row.review_note, row.reviewed_at, row.reviewed_by = note, utcnow(), user.id
    if data.decision == 'approve' and person.role in (models.UserRole.user, models.UserRole.premium): person.role = models.UserRole.professional
    if data.decision == 'reject' and person.role == models.UserRole.professional: person.role = models.UserRole.user
    db.commit()
    return {'status': row.status}


def payouts_due(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); require_admin(user)
    now, due = utcnow(), {}
    rows = (db.query(models.CoachBooking, models.CoachSlot).join(models.CoachSlot, models.CoachBooking.slot_id == models.CoachSlot.id)
            .filter(models.CoachBooking.payment_id.isnot(None), models.CoachBooking.payout_id.is_(None), models.CoachBooking.status.in_(PAYABLE)).all())
    for booking, slot in rows:
        if earning_state(booking, slot, now) != 'due': continue
        entry = due.setdefault(slot.coach_id, {'coach_id': slot.coach_id, 'name': display_name(db, slot.coach_id), 'amount': 0, 'sessions': 0,
                                               'upi': (db.get(models.ExpertProfile, slot.coach_id) or models.ExpertProfile()).payout_upi})
        entry['amount'] += booking.price_minor - booking.commission_minor; entry['sessions'] += 1
    return {'due': sorted(due.values(), key=lambda e: -e['amount']), 'currency': 'INR'}


class PayoutInput(BaseModel):
    coach_id: str = Field(min_length=36, max_length=36)
    reference: str = Field(min_length=4, max_length=80)


def record_payout(data: PayoutInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """The operator sent an expert their due earnings (by bank or UPI): every due session is marked as paid out."""
    require_flag(db); require_admin(user)
    now = utcnow()
    db.query(models.User).filter_by(id=data.coach_id).with_for_update().first()
    rows = [(b, s) for b, s in (db.query(models.CoachBooking, models.CoachSlot).join(models.CoachSlot, models.CoachBooking.slot_id == models.CoachSlot.id)
                                .filter(models.CoachSlot.coach_id == data.coach_id, models.CoachBooking.payment_id.isnot(None),
                                        models.CoachBooking.payout_id.is_(None), models.CoachBooking.status.in_(PAYABLE)).with_for_update().all())
            if earning_state(b, s, now) == 'due']
    if not rows: raise HTTPException(409, 'Nothing is due to this expert.')
    payout = models.ExpertPayout(coach_id=data.coach_id, amount_minor=sum(b.price_minor - b.commission_minor for b, _ in rows), currency='INR',
                                 reference=data.reference.strip(), sessions=len(rows), created_at=now, created_by=user.id)
    db.add(payout); db.flush()
    for booking, _ in rows: booking.payout_id = payout.id
    db.commit()
    return {'payout': {'id': payout.id, 'amount': payout.amount_minor, 'sessions': payout.sessions}}


def disputes(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); require_admin(user)
    rows = (db.query(models.CoachBooking, models.CoachSlot).join(models.CoachSlot, models.CoachBooking.slot_id == models.CoachSlot.id)
            .filter(models.CoachBooking.disputed_at.isnot(None), models.CoachBooking.dispute_outcome.is_(None)).order_by(models.CoachBooking.disputed_at).limit(100).all())
    return {'disputes': [{'id': b.id, 'starts_at': iso(s.starts_at), 'expert': display_name(db, s.coach_id), 'member': display_name(db, b.user_id),
                          'price': b.price_minor, 'reason': b.dispute_reason, 'at': iso(b.disputed_at)} for b, s in rows]}


class DisputeDecision(BaseModel):
    decision: Literal['refund', 'dismiss']


def settle_dispute(booking_id: str, data: DisputeDecision, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); require_admin(user)
    booking = db.query(models.CoachBooking).filter_by(id=booking_id).with_for_update().first()
    if not booking or not booking.disputed_at or booking.dispute_outcome: raise HTTPException(404, 'Report not found.')
    refunded = 0
    if data.decision == 'refund':
        if booking.payout_id: raise HTTPException(409, 'This session was already paid out to the expert.')
        refunded = refund_booking(db, booking, reason='problem reported by the member')
        booking.status, booking.cancelled_by, booking.cancelled_at, booking.commission_minor = 'cancelled', 'system', utcnow(), 0
    booking.dispute_outcome = 'refunded' if data.decision == 'refund' else 'dismissed'
    db.commit()
    return {'outcome': booking.dispute_outcome, 'refunded': refunded}


def hide_review(review_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); require_admin(user)
    row = db.get(models.ExpertReview, review_id)
    if not row: raise HTTPException(404, 'Review not found.')
    row.hidden = True; db.commit()
    return {'hidden': True}
