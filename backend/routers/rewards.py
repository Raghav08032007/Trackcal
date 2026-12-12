"""Rewards and partners (Phase 24, flag `rewards`); the point rules are in services/partners.py.

  GET   /api/v1/rewards                              balance, today so far, how points work, history, offers and my codes
  POST  /api/v1/rewards/join                         {on: true|false}   turn rewards on or off
  POST  /api/v1/rewards/offers/<id>/redeem           spend points on a partner reward and get its code
  GET   /api/v1/rewards/admin                        (administrators) every offer with codes left and used
  POST  /api/v1/rewards/admin/offers                 (administrators) add an offer
  PUT   /api/v1/rewards/admin/offers/<id>            (administrators) edit or switch off an offer
  POST  /api/v1/rewards/admin/offers/<id>/codes      (administrators) add the partner's codes
  PUT   /api/v1/rewards/admin/challenges/<id>        (administrators) sponsor a challenge, or clear it with {name: null}

Partner offers are shown only here, to people who open this page, always labelled. They are the same for everyone: no
health data, location or history picks them, and partners are never told who redeemed a code or who opened a link.
"""
import secrets
from datetime import date, timedelta
from typing import Literal, Optional
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException
from routers.auth import get_current_active_user
from routers.experts import require_admin
from routers.personalization import local_now, prefs_for
from routers.challenges import sponsor_of
from services import partners
from services.abuse_limits import consume
from services.feature_flags import is_enabled
from timeutil import utcnow

LIMITS = {'step_block': partners.STEP_BLOCK, 'steps_max': partners.STEP_POINTS_MAX, 'workout': partners.WORKOUT_POINTS,
          'workouts_max': partners.WORKOUTS_PER_DAY, 'km_max': partners.KM_POINTS_MAX, 'day_max': partners.DAY_POINTS_MAX, 'top_up_days': partners.TOP_UP_DAYS}
CATEGORIES = ('gear', 'food', 'wellness', 'cause')


def require_flag(db):
    if not is_enabled(db, 'rewards'): raise HTTPException(404, 'Rewards are not available yet.')


def today_for(db, user_id):
    prefs = prefs_for(db.get(models.PersonalizationProfile, user_id))
    return local_now(prefs).date(), prefs.timezone or 'UTC'


def offer_view(db, o, mine=None):
    left = None
    if o.kind == 'reward' and not o.sample:
        left = db.query(models.OfferCode).filter(models.OfferCode.offer_id == o.id, models.OfferCode.user_id.is_(None)).count()
    return {'id': o.id, 'partner': o.partner, 'title': o.title, 'body': o.body, 'category': o.category, 'kind': o.kind, 'cost': o.cost,
            'url': o.url, 'regions': o.regions, 'sample': o.sample, 'ends_on': o.ends_on, 'left': left,
            **({'mine': mine} if mine is not None else {})}


def live_offers(db, today):
    rows = db.query(models.PartnerOffer).filter(models.PartnerOffer.active.is_(True)).order_by(models.PartnerOffer.created_at.desc()).limit(60).all()
    return [o for o in rows if not o.ends_on or o.ends_on >= today.isoformat()]


def overview(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    today, tz = today_for(db, user.id)
    # Locked while paying finished days, so two open tabs can never pay the same day twice.
    account = db.query(models.RewardsAccount).filter_by(user_id=user.id).with_for_update().first()
    if account:
        partners.settle(db, user.id, account.joined_at, tz, today); db.commit()
        now = partners.verified(db, {user.id: account.joined_at}, tz, today, today)[user.id].get(today, {'steps': 0, 'workouts': 0, 'km': 0, 'minutes': 0})
        points, parts = partners.day_points(now)
        today_view = {'points': points, 'parts': parts, 'steps': now['steps'], 'workouts': now['workouts'], 'km': now['km'], 'max': partners.DAY_POINTS_MAX}
    else:
        today_view = None
    history = db.query(models.PointsEntry).filter_by(user_id=user.id).order_by(models.PointsEntry.created_at.desc()).limit(31).all()
    # entries made in the same second (a day paid, then spent): a spend always follows what it spent, so it shows first
    history = sorted(history, key=lambda e: (e.created_at, e.points < 0), reverse=True)[:30]
    codes = db.query(models.OfferCode, models.PartnerOffer).join(models.PartnerOffer, models.PartnerOffer.id == models.OfferCode.offer_id) \
        .filter(models.OfferCode.user_id == user.id).order_by(models.OfferCode.redeemed_at.desc()).limit(30).all()
    offers = live_offers(db, today)
    return {'joined': bool(account), 'joined_at': account.joined_at.isoformat() + 'Z' if account else None,
            'balance': partners.balance(db, user.id), 'today': today_view, 'limits': LIMITS,
            'history': [{'kind': e.kind, 'key': e.key, 'points': e.points, 'detail': e.detail, 'at': e.created_at.isoformat() + 'Z'} for e in history],
            'rewards': [offer_view(db, o) for o in offers if o.kind == 'reward'], 'links': [offer_view(db, o) for o in offers if o.kind == 'link'],
            'codes': [{'code': c.code, 'points': c.points, 'at': c.redeemed_at.isoformat() + 'Z', 'partner': o.partner, 'title': o.title, 'sample': o.sample}
                      for c, o in codes]}


class JoinInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    on: bool = True


def join(data: JoinInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Turning rewards off stops earning; points already earned stay. Turning on again counts from that moment."""
    require_flag(db)
    account = db.get(models.RewardsAccount, user.id)
    if data.on and not account: db.add(models.RewardsAccount(user_id=user.id))
    if not data.on and account: db.delete(account)
    db.commit()
    return overview(user, db)


def redeem(offer_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); consume(db, 'rewards-redeem', str(user.id), 20, 3600)
    db.query(models.User).filter_by(id=user.id).with_for_update().one()     # two taps can never spend the same points twice
    if not db.get(models.RewardsAccount, user.id): raise HTTPException(409, 'Turn on rewards first.')
    o = db.get(models.PartnerOffer, str(offer_id))
    today, _ = today_for(db, user.id)
    if not o or not o.active or o.kind != 'reward' or (o.ends_on and o.ends_on < today.isoformat()): raise HTTPException(404, 'That offer has ended.')
    recent = db.query(models.OfferCode).filter(models.OfferCode.offer_id == o.id, models.OfferCode.user_id == user.id,
                                               models.OfferCode.redeemed_at >= utcnow() - timedelta(days=30)).first()
    if recent: raise HTTPException(409, 'You already have a code for this offer. You can get another after 30 days.')
    if partners.balance(db, user.id) < (o.cost or 0): raise HTTPException(409, 'You need more points for this reward.')
    if o.sample:
        code = models.OfferCode(offer_id=o.id, code='SAMPLE-' + ''.join(secrets.choice('ABCDEFGHJKMNPQRSTUVWXYZ23456789') for _ in range(8)))
        db.add(code)
    else:
        code = db.query(models.OfferCode).filter(models.OfferCode.offer_id == o.id, models.OfferCode.user_id.is_(None)).with_for_update(skip_locked=True).first()
        if not code: raise HTTPException(409, 'All the codes for this reward have gone. Try again later.')
    code.user_id, code.points, code.redeemed_at = user.id, o.cost or 0, utcnow()
    db.flush()
    db.add(models.PointsEntry(user_id=user.id, key=f'redeem:{code.id}', kind='redeem', points=-(o.cost or 0), detail={'offer': o.title, 'partner': o.partner}))
    db.commit()
    return {'code': code.code, 'partner': o.partner, 'title': o.title, 'sample': o.sample, 'balance': partners.balance(db, user.id)}


def award_challenge(db, user_id, challenge):
    """A sponsored challenge's bonus points, once, for someone with rewards on. Called when they finish it."""
    if not challenge.bonus_points or not db.get(models.RewardsAccount, user_id): return 0
    key = f'challenge:{challenge.id}'
    if db.query(models.PointsEntry).filter_by(user_id=user_id, key=key).first(): return 0
    db.add(models.PointsEntry(user_id=user_id, key=key, kind='challenge', points=challenge.bonus_points,
                              detail={'challenge': challenge.title, 'sponsor': challenge.sponsor_name}))
    return challenge.bonus_points


# ── Administrators: offers, codes and sponsored challenges ─────────────────────────────────────────────────

def safe_url(v):
    if v is None: return v
    v = v.strip(); parts = urlsplit(v)
    if parts.scheme != 'https' or not parts.hostname or parts.username or parts.password or len(v) > 300:
        raise ValueError('Use a full https:// address.')
    return v


class OfferInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    partner: str = Field(min_length=2, max_length=60)
    title: str = Field(min_length=3, max_length=120)
    body: str = Field(default='', max_length=500)
    category: Literal[CATEGORIES] = 'gear'  # type: ignore[valid-type]
    kind: Literal['reward', 'link'] = 'reward'
    cost: Optional[int] = Field(default=None, ge=10, le=100000)
    url: Optional[str] = None
    regions: str = Field(default='', max_length=120)
    sample: bool = True
    active: bool = True
    ends_on: Optional[date] = None

    @field_validator('url')
    @classmethod
    def link(cls, v): return safe_url(v)

    @field_validator('partner', 'title', 'body', 'regions')
    @classmethod
    def tidy(cls, v): return v.strip()


def check_offer(data):
    if data.kind == 'reward' and not data.cost: raise HTTPException(422, 'A reward needs a cost in points.')
    if data.kind == 'link' and not data.url: raise HTTPException(422, 'A partner link needs its https:// address.')


def admin_view(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); require_admin(user)
    rows = db.query(models.PartnerOffer).order_by(models.PartnerOffer.created_at.desc()).limit(200).all()
    out = []
    for o in rows:
        used = db.query(models.OfferCode).filter(models.OfferCode.offer_id == o.id, models.OfferCode.user_id.isnot(None)).count()
        out.append({**offer_view(db, o), 'active': o.active, 'used': used})
    sponsored = db.query(models.Challenge).filter(models.Challenge.sponsor_name.isnot(None)).order_by(models.Challenge.created_at.desc()).limit(50).all()
    return {'offers': out, 'sponsored': [{'id': c.id, 'title': c.title, 'sponsor': c.sponsor_name, 'prize': c.sponsor_prize, 'bonus_points': c.bonus_points,
                                          'starts_on': c.starts_on, 'ends_on': c.ends_on} for c in sponsored]}


def admin_create(data: OfferInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); require_admin(user); check_offer(data)
    o = models.PartnerOffer(**{**data.model_dump(), 'ends_on': str(data.ends_on) if data.ends_on else None, 'cost': data.cost if data.kind == 'reward' else None})
    db.add(o); db.commit()
    return {'offer': offer_view(db, o)}


def admin_update(offer_id: str, data: OfferInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); require_admin(user); check_offer(data)
    o = db.get(models.PartnerOffer, str(offer_id))
    if not o: raise HTTPException(404, 'Offer not found.')
    for k, v in data.model_dump().items(): setattr(o, k, str(v) if k == 'ends_on' and v else v)
    if o.kind != 'reward': o.cost = None
    db.commit()
    return {'offer': offer_view(db, o)}


class CodesInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    codes: list[str] = Field(min_length=1, max_length=2000)


def admin_codes(offer_id: str, data: CodesInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); require_admin(user)
    o = db.get(models.PartnerOffer, str(offer_id))
    if not o or o.kind != 'reward': raise HTTPException(404, 'Offer not found.')
    have = {c for (c,) in db.query(models.OfferCode.code).filter_by(offer_id=o.id).all()}
    fresh = []
    for raw in data.codes:
        c = raw.strip()
        if 3 <= len(c) <= 60 and c.isprintable() and c not in have: have.add(c); fresh.append(c)
    db.add_all(models.OfferCode(offer_id=o.id, code=c) for c in fresh); db.commit()
    return {'added': len(fresh), 'offer': offer_view(db, o)}


class SponsorInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: Optional[str] = Field(default=None, min_length=2, max_length=60)
    url: Optional[str] = None
    prize: Optional[str] = Field(default=None, max_length=160)
    bonus_points: int = Field(default=0, ge=0, le=partners.BONUS_MAX)

    @field_validator('url')
    @classmethod
    def link(cls, v): return safe_url(v)


def admin_sponsor(challenge_id: str, data: SponsorInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Sponsoring is only for public challenges (not inside a private club), and is always shown as sponsored."""
    require_flag(db); require_admin(user)
    c = db.get(models.Challenge, str(challenge_id))
    if not c: raise HTTPException(404, 'Challenge not found.')
    if data.name and c.community_id:
        community = db.get(models.Community, c.community_id)
        if community and community.visibility != 'public': raise HTTPException(409, 'Only public challenges can have a sponsor.')
    on = bool(data.name)
    c.sponsor_name = data.name.strip() if on else None
    c.sponsor_url = data.url if on else None
    c.sponsor_prize = ((data.prize or '').strip() or None) if on else None
    c.bonus_points = data.bonus_points if on else 0
    db.commit()
    return {'challenge': {'id': c.id, 'sponsor': sponsor_of(c)}}

