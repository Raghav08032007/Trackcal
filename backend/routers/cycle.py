"""Cycle tracking (Phase 21). Everything a person logs is sealed per person (services/cycle.py); this file is the API.

  GET    /api/v1/cycle                      the page: forecast, phase, calendar days, history, mode, notices
                                            (only {locked: true} while a PIN is set and the X-Cycle-Unlock token is missing)
  POST   /api/v1/cycle/settings             {mode, cycle_length, period_length, contraception, due_date, birth_date, breastfeeding, goal}
  POST   /api/v1/cycle/days/<YYYY-MM-DD>    {flow, symptoms[], moods[], lh, pregnancy_test, temperature, note}   an empty day is removed
  POST   /api/v1/cycle/pin                  {pin, password}   set or change the PIN (the account password confirms it)
  POST   /api/v1/cycle/pin/remove           {password}        remove the PIN, keeping the data
  POST   /api/v1/cycle/unlock               {pin}             a token for 15 minutes; 5 wrong PINs lock it until the password is used
  POST   /api/v1/cycle/hidden               {hidden}          hide cycle tracking from Today, search and menus
  GET    /api/v1/cycle/shares               shares given (with what each shows) and received
  POST   /api/v1/cycle/shares               {shows[]}         a one-time code for a partner (adults only)
  POST   /api/v1/cycle/shares/accept        {code}            the partner accepts it with their own account
  DELETE /api/v1/cycle/shares/<id>          either side stops a share
  GET    /api/v1/cycle/partner/<id>         what the partner sees: only the parts chosen
  POST   /api/v1/cycle/erase                {confirm: "DELETE"}   every cycle record, PIN and share, at once (also how a
                                            forgotten PIN is reset by someone who signs in without a password)

The unlock token travels in the X-Cycle-Unlock header, never in a URL. The PIN guards the screen on a shared phone;
the sealing guards the database."""

import re
from datetime import date, timedelta
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException, Request
from routers.auth import _verify_password, get_current_active_user
from routers.coach_clients import display_name
from routers.personalization import local_now, prefs_for
from services import cycle
from services.abuse_limits import consume
from services.i18n import msg, tr
from timeutil import utcnow

DAY = re.compile(r'\d{4}-\d{2}-\d{2}')


class SettingsInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    mode: Optional[Literal['cycle', 'pregnancy', 'postpartum', 'perimenopause']] = None
    cycle_length: Optional[int] = Field(None, ge=15, le=90)
    period_length: Optional[int] = Field(None, ge=1, le=14)
    contraception: Optional[Literal['none', 'hormonal', 'iud_copper', 'barrier', 'other']] = None
    due_date: Optional[date] = None
    birth_date: Optional[date] = None
    breastfeeding: Optional[bool] = None
    goal: Optional[Literal['track', 'conceive', 'avoid']] = None


class DayInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    flow: Literal['none', 'spotting', 'light', 'medium', 'heavy'] = 'none'
    symptoms: list[str] = Field(default_factory=list, max_length=20)
    moods: list[str] = Field(default_factory=list, max_length=10)
    lh: Optional[Literal['positive', 'negative']] = None
    pregnancy_test: Optional[Literal['positive', 'negative']] = None
    temperature: Optional[float] = None
    note: Optional[str] = Field(None, max_length=500)


class PinInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    pin: str = Field(pattern=r'^\d{4,8}$')
    password: str = Field('', max_length=200)


class PasswordInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    password: str = Field(max_length=200)


class UnlockInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    pin: str = Field(pattern=r'^\d{4,8}$')


class HiddenInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    hidden: bool


class ShareInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    shows: list[Literal['period', 'fertile', 'phase', 'mood']] = Field(min_length=1, max_length=4)


class AcceptInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    code: str = Field(min_length=6, max_length=20)


class EraseInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    confirm: Literal['DELETE']


def today_for(db, user) -> date:
    return local_now(prefs_for(db.get(models.PersonalizationProfile, user.id))).date()


def profile(db, user) -> Optional[models.CycleProfile]:
    return db.get(models.CycleProfile, user.id)


def is_unlocked(row, user, request) -> bool:
    return not (row and row.pin_hash) or cycle.token_ok(user.id, row.pin_hash, request.headers.get('X-Cycle-Unlock'))


def require_unlocked(db, user, request):
    row = profile(db, user)
    if not is_unlocked(row, user, request): raise HTTPException(423, msg('Enter your cycle PIN first.'))
    return row


def password_ok(user, password: str) -> bool:
    return bool(user.hashed_password) and _verify_password(password, user.hashed_password)


def state(row) -> dict:
    return {'pin_set': bool(row and row.pin_hash), 'hidden': bool(row and row.hidden),
            'pin_locked': bool(row and row.pin_failures >= cycle.PIN_TRIES), 'has_password': None}


def page(request: Request, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    row = profile(db, user)
    flags = {**state(row), 'has_password': bool(user.hashed_password)}
    if not is_unlocked(row, user, request): return {'locked': True, **flags}
    return {'locked': False, **flags, **cycle.overview(db, user, today_for(db, user))}


def save_settings(data: SettingsInput, request: Request, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_unlocked(db, user, request)
    changes = {k: (v.isoformat() if isinstance(v, date) else v) for k, v in data.model_dump(exclude_unset=True).items()}
    today = today_for(db, user)
    if changes.get('due_date') and not today - timedelta(days=30) <= date.fromisoformat(changes['due_date']) <= today + timedelta(days=300):
        raise HTTPException(422, msg('Choose a due date within the next 42 weeks.'))
    if changes.get('birth_date') and not today - timedelta(days=730) <= date.fromisoformat(changes['birth_date']) <= today:
        raise HTTPException(422, msg('Choose the birth date within the last two years.'))
    return {'settings': cycle.save_settings(db, user, changes)}


def log_day(day: str, data: DayInput, request: Request, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_unlocked(db, user, request)
    if not DAY.fullmatch(day): raise HTTPException(404, 'Not found')
    try: when = date.fromisoformat(day)
    except ValueError: raise HTTPException(404, 'Not found')
    if cycle.settings(db, user) is None: cycle.save_settings(db, user, {})
    consume(db, 'cycle-log', user.id, 600, 3600)
    return {'day': day, 'entry': cycle.log_day(db, user, when, data.model_dump(), today_for(db, user))}


def set_pin(data: PinInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'cycle-pin', user.id, 10, 3600)
    if user.hashed_password and not password_ok(user, data.password): raise HTTPException(403, msg('That password is not right.'))
    row = profile(db, user)
    if row is None:
        cycle.save_settings(db, user, {}); row = profile(db, user)
    elif row.pin_hash and not user.hashed_password:
        raise HTTPException(403, msg('To change the PIN, remove it first by erasing your cycle data, or set a password for your account.'))
    row.pin_hash, row.pin_failures = cycle.hash_pin(data.pin), 0
    db.commit()
    return {'pin_set': True, 'token': cycle.unlock_token(user.id, row.pin_hash)}


def remove_pin(data: PasswordInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'cycle-pin', user.id, 10, 3600)
    if not password_ok(user, data.password): raise HTTPException(403, msg('That password is not right.'))
    row = profile(db, user)
    if row: row.pin_hash, row.pin_failures = None, 0
    db.commit()
    return {'pin_set': False}


def unlock(data: UnlockInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'cycle-unlock', user.id, 20, 3600)
    row = profile(db, user)
    if not (row and row.pin_hash): return {'token': None}
    if row.pin_failures >= cycle.PIN_TRIES:
        raise HTTPException(423, msg('Too many wrong PINs. Remove the PIN with your account password, or erase your cycle data.'))
    if not cycle.check_pin(data.pin, row.pin_hash):
        row.pin_failures += 1; db.commit()
        left = cycle.PIN_TRIES - row.pin_failures
        raise HTTPException(403, tr('That PIN is not right. Tries left: {n}', n=left))
    row.pin_failures = 0; db.commit()
    return {'token': cycle.unlock_token(user.id, row.pin_hash), 'minutes': cycle.PIN_MINUTES}


def set_hidden(data: HiddenInput, request: Request, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    row = require_unlocked(db, user, request)
    if row is None:
        cycle.save_settings(db, user, {}); row = profile(db, user)
    row.hidden = data.hidden; db.commit()
    return {'hidden': row.hidden}


def share_view(s: models.CycleShare, db, mine: bool) -> dict:
    other = s.partner_id if mine else s.owner_id
    return {'id': s.id, 'shows': s.shows, 'accepted': s.accepted_at is not None,
            'code_expires': s.code_expires.isoformat() + 'Z' if s.code_expires and not s.accepted_at else None,
            'name': display_name(db, other) if other else None}


def shares(request: Request, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    given = db.query(models.CycleShare).filter_by(owner_id=user.id).order_by(models.CycleShare.created_at).all()
    received = db.query(models.CycleShare).filter(models.CycleShare.partner_id == user.id).order_by(models.CycleShare.created_at).all()
    now = utcnow()
    given_out = [share_view(s, db, True) for s in given if s.accepted_at or (s.code_expires and s.code_expires > now)] \
        if is_unlocked(profile(db, user), user, request) else []
    return {'given': given_out, 'received': [share_view(s, db, False) for s in received]}


def create_share(data: ShareInput, request: Request, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    if user.is_minor: raise HTTPException(403, msg('Partner sharing is for adults.'))
    require_unlocked(db, user, request)
    if cycle.settings(db, user) is None: raise HTTPException(409, msg('Set up cycle tracking first.'))
    consume(db, 'cycle-share', user.id, 10, 86400)
    if db.query(models.CycleShare).filter_by(owner_id=user.id).count() >= 5: raise HTTPException(409, msg('You can share with up to 5 people.'))
    code = cycle.new_code()
    s = models.CycleShare(owner_id=user.id, code_hash=cycle.code_digest(code), code_expires=utcnow() + timedelta(days=cycle.CODE_DAYS),
                          shows=list(dict.fromkeys(data.shows)))
    db.add(s); db.commit()
    return {'id': s.id, 'code': code, 'days': cycle.CODE_DAYS, 'shows': s.shows}


def accept_share(data: AcceptInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'cycle-accept', user.id, 10, 3600)
    if user.is_minor: raise HTTPException(403, msg('Partner sharing is for adults.'))
    s = db.query(models.CycleShare).filter_by(code_hash=cycle.code_digest(data.code)).first()
    if not s or s.accepted_at or not s.code_expires or s.code_expires < utcnow():
        raise HTTPException(404, msg('That code is not valid or has expired.'))
    if s.owner_id == user.id: raise HTTPException(409, msg('This code is for your partner to enter.'))
    if db.query(models.CycleShare).filter_by(owner_id=s.owner_id, partner_id=user.id).first():
        raise HTTPException(409, msg('You already see this person’s cycle.'))
    s.partner_id, s.accepted_at, s.code_hash, s.code_expires = user.id, utcnow(), None, None
    db.commit()
    return share_view(s, db, False)


def stop_share(share_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    s = db.get(models.CycleShare, share_id)
    if not s or user.id not in (s.owner_id, s.partner_id): raise HTTPException(404, 'Not found')
    db.delete(s); db.commit()
    return {'stopped': True}


def partner(share_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    s = db.get(models.CycleShare, share_id)
    if not s or s.partner_id != user.id or not s.accepted_at: raise HTTPException(404, 'Not found')
    owner = db.get(models.User, s.owner_id)
    if not owner or not owner.is_active: raise HTTPException(404, 'Not found')
    today = today_for(db, owner)
    view = cycle.overview(db, owner, today)
    if not view.get('set_up') or view['settings']['mode'] not in ('cycle', 'perimenopause'):
        return {'name': display_name(db, owner.id), 'shows': s.shows, 'paused': True}
    entry = cycle.days(db, owner, today).get(today)
    return {'name': display_name(db, owner.id), 'shows': s.shows, 'paused': False, 'today': today.isoformat(),
            **cycle.partner_view(view, s.shows, entry)}


def erase(data: EraseInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'cycle-erase', user.id, 5, 3600)
    days = db.query(models.CycleDay).filter_by(user_id=user.id).delete()
    db.query(models.CycleShare).filter((models.CycleShare.owner_id == user.id)).delete()
    row = profile(db, user)
    if row: db.delete(row)
    db.commit()
    return {'erased': True, 'days': days}
