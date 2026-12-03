"""Health Connect sync (Phase 11): the TrackCal Android app reads steps, sleep, resting heart rate, weight, workouts and blood
glucose from Health Connect on the phone and sends them here; it reads back meals and workouts to write into Health Connect.

Linking, signed in on the web app inside the Android app:
  POST   /api/v1/health-sync/link            a one-time code (10 minutes) the web app hands to the phone app
  GET    /api/v1/health-sync/status          linked phones, when each last synced and what it brought in
  DELETE /api/v1/health-sync/devices/<id>    unlink a phone: its sync key stops working at once
The phone app, with no account password or sign-in token:
  POST   /api/v1/health-sync/pair            {code, label} -> a sync key, shown once; only its hash is kept
  POST   /api/v1/health-sync/import          (sync key) days, weights, workouts and glucose readings
  GET    /api/v1/health-sync/export?since=   (sync key) meals and workouts logged in TrackCal, to write into Health Connect

Rules: a value from the phone fills a day's field only when the person hasn't typed one themselves; a hand edit always wins
(services/wellness_days marks which fields came from the phone). Weights, workouts and readings keep the phone record's own id,
so a repeated sync stores one copy, and a workout the person deleted in TrackCal is never brought back."""
import hashlib
import re
import secrets
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException, Request
from routers.auth import get_current_active_user
from routers.personalization import local_now, prefs_for
from services import wellness_days as days_rules
from services.abuse_limits import consume
from services.i18n import msg

KEY_PREFIX = 'tcs_'
LINK_MINUTES, MAX_DEVICES, BACK_DAYS = 10, 5, 30
NAMESPACE = uuid.UUID('0f5b6c2e-8a51-4f0e-9d0b-3c7a2b1e6d11')
HHMM = re.compile(r'^([01]\d|2[0-3]):[0-5]\d$')
NOT_LINKED = msg('This phone is not linked any more. Link it again from Me → Health Connect.')


def digest(text: str) -> str: return hashlib.sha256(text.encode()).hexdigest()
def utcnow(): return datetime.now(timezone.utc).replace(tzinfo=None)
def stable_id(user_id, kind, record_id): return str(uuid.uuid5(NAMESPACE, f'{user_id}:{kind}:{record_id}'))
def naive_utc(at: datetime): return at.astimezone(timezone.utc).replace(tzinfo=None) if at.tzinfo else at


# ── Linking ──────────────────────────────────────────────────────────────────────────────────────────────────────

def link(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'health-link', str(user.id), 10, 3600)
    code = secrets.token_urlsafe(24)
    db.add(models.SyncLinkCode(code_hash=digest(code), user_id=user.id, expires_at=utcnow() + timedelta(minutes=LINK_MINUTES))); db.commit()
    return {'code': code, 'expires_in': LINK_MINUTES * 60,
            # Opens the TrackCal app's Health Connect screen; Chrome on Android follows intent: links from a tap.
            'app_link': f'intent://health-sync?code={code}#Intent;scheme=trackcal;package=app.trackcal;end'}


class PairInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    code: str = Field(min_length=20, max_length=80)
    label: str = Field('', max_length=80)


def pair(data: PairInput, request: Request, db: Session = Depends(get_db)):
    consume(db, 'health-pair', request.client.host or 'unknown', 20, 3600)
    row = db.get(models.SyncLinkCode, digest(data.code))
    if not row or row.used_at or row.expires_at < utcnow(): raise HTTPException(400, msg('That link has expired. Start again from Me → Health Connect.'))
    row.used_at = utcnow()
    live = db.query(models.SyncDevice).filter(models.SyncDevice.user_id == row.user_id, models.SyncDevice.revoked_at.is_(None)).order_by(models.SyncDevice.created_at).all()
    for old in live[:max(0, len(live) - MAX_DEVICES + 1)]: old.revoked_at = utcnow()   # five phones at most: the oldest makes room
    key = KEY_PREFIX + secrets.token_urlsafe(32)
    device = models.SyncDevice(user_id=row.user_id, key_hash=digest(key), label=(data.label or '').strip()[:80])
    db.add(device); db.commit()
    return {'key': key, 'device_id': device.id}


def status(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    devices = db.query(models.SyncDevice).filter(models.SyncDevice.user_id == user.id, models.SyncDevice.revoked_at.is_(None)).order_by(models.SyncDevice.created_at.desc()).all()
    glucose = db.query(models.GlucoseReading).filter(models.GlucoseReading.user_id == user.id).count()
    return {'devices': [{'id': d.id, 'label': d.label, 'linked_at': d.created_at.isoformat() + 'Z',
                         'last_sync_at': d.last_sync_at.isoformat() + 'Z' if d.last_sync_at else None, 'last_counts': d.last_counts or {}} for d in devices],
            'glucose_readings': glucose}


def unlink(device_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    device = db.get(models.SyncDevice, device_id)
    if not device or device.user_id != user.id or device.revoked_at: raise HTTPException(404, 'Not found')
    device.revoked_at = utcnow(); db.commit()
    return {'unlinked': True}


def sync_device(request: Request, db: Session = Depends(get_db)):
    """The phone app's sync key, from Authorization: Bearer tcs_…; never a sign-in token, and nothing else accepts it."""
    scheme, _, key = request.headers.get('Authorization', '').partition(' ')
    if scheme.lower() != 'bearer' or not key.startswith(KEY_PREFIX): raise HTTPException(401, NOT_LINKED)
    device = db.query(models.SyncDevice).filter_by(key_hash=digest(key)).first()
    user = db.get(models.User, device.user_id) if device and not device.revoked_at else None
    if not user or not user.is_active: raise HTTPException(401, NOT_LINKED)
    return device, user


# ── Import ───────────────────────────────────────────────────────────────────────────────────────────────────────

class SleepIn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    bed_time: str = Field(pattern=HHMM.pattern)
    wake_time: str = Field(pattern=HHMM.pattern)
    hours: float = Field(ge=0, le=24)
    awakenings: Optional[int] = Field(None, ge=0, le=50)


class DayIn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    day: str = Field(pattern=days_rules.DAY.pattern)
    steps: Optional[int] = Field(None, ge=0, le=150000)
    active_minutes: Optional[int] = Field(None, ge=0, le=1440)
    resting_hr: Optional[int] = Field(None, ge=25, le=200)
    sleep: Optional[SleepIn] = None


class WeightIn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str = Field(min_length=1, max_length=120)
    at: datetime
    kg: float = Field(ge=20, le=400)


class WorkoutIn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str = Field(min_length=1, max_length=120)
    day: str = Field(pattern=days_rules.DAY.pattern)
    name: str = Field(min_length=1, max_length=120)
    minutes: int = Field(ge=1, le=1440)


class GlucoseIn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str = Field(min_length=1, max_length=120)
    at: datetime
    mg_dl: float = Field(ge=10, le=1000)
    relation: Literal['fasting', 'before_meal', 'after_meal', 'general', ''] = ''


class ImportInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    days: list[DayIn] = Field(default_factory=list, max_length=BACK_DAYS + 2)
    weights: list[WeightIn] = Field(default_factory=list, max_length=300)
    workouts: list[WorkoutIn] = Field(default_factory=list, max_length=300)
    glucose: list[GlucoseIn] = Field(default_factory=list, max_length=3000)


def fill(row, field, value):
    """A phone value goes in only where the person hasn't typed their own (blank, or last filled by the phone too)."""
    mine = set(row.device_fields or [])
    current = getattr(row, field)
    if current not in (None, 0, '') and field not in mine: return False
    if current == value: return False
    setattr(row, field, value); row.device_fields = sorted(mine | {field}); return True


def import_data(data: ImportInput, auth=Depends(sync_device), db: Session = Depends(get_db)):
    device, user = auth
    consume(db, 'health-import', device.id, 60, 3600)
    tz = prefs_for(db.get(models.PersonalizationProfile, user.id)).timezone
    today = local_now(prefs_for(db.get(models.PersonalizationProfile, user.id))).date()
    oldest = today - timedelta(days=BACK_DAYS)
    counts = {'days': 0, 'weights': 0, 'workouts': 0, 'glucose': 0}
    for item in data.days:
        try: days_rules.check_day(item.day, tz)
        except ValueError: continue
        if date.fromisoformat(item.day) < oldest: continue
        row = days_rules.row_for(db, user.id, item.day); changed = False
        for field in ('steps', 'active_minutes', 'resting_hr'):
            value = getattr(item, field)
            if value is not None: changed |= fill(row, field, value)
        if item.sleep:
            for field, value in (('bed_time', item.sleep.bed_time), ('wake_time', item.sleep.wake_time), ('sleep_hours', round(item.sleep.hours, 2)), ('awakenings', item.sleep.awakenings)):
                if value is not None: changed |= fill(row, field, value)
        counts['days'] += changed
    for w in data.weights:
        wid = stable_id(user.id, 'weight', w.id)
        if db.get(models.WellnessMeasurement, wid): continue
        db.add(models.WellnessMeasurement(id=wid, user_id=user.id, kind='weight', value=round(w.kg, 2), unit='kg', canonical_value=round(w.kg, 2), recorded_at=naive_utc(w.at)))
        counts['weights'] += 1
    for w in data.workouts:
        if date.fromisoformat(w.day) < oldest: continue
        wid = stable_id(user.id, 'workout', w.id)
        if db.get(models.WorkoutEntry, wid): continue                  # stored before, or deleted by the person: left as it is
        db.add(models.WorkoutEntry(id=wid, user_id=user.id, day=w.day, name=w.name.strip()[:120], minutes=w.minutes, source='Health Connect'))
        counts['workouts'] += 1
    for g in data.glucose:
        gid = stable_id(user.id, 'glucose', g.id)
        if db.get(models.GlucoseReading, gid): continue
        db.add(models.GlucoseReading(id=gid, user_id=user.id, at=naive_utc(g.at), mg_dl=round(g.mg_dl, 1), relation=g.relation))
        counts['glucose'] += 1
    device.last_sync_at = utcnow(); device.last_counts = counts
    db.commit()
    return {'imported': counts}


# ── Export: what TrackCal writes back into Health Connect ───────────────────────────────────────────────────────

def export_data(since: str = '', auth=Depends(sync_device), db: Session = Depends(get_db)):
    device, user = auth
    today = local_now(prefs_for(db.get(models.PersonalizationProfile, user.id))).date()
    try: start = max(date.fromisoformat(since), today - timedelta(days=BACK_DAYS)) if since else today - timedelta(days=7)
    except ValueError: raise HTTPException(422, msg('Use a date like 2026-11-08.'))
    from_at = datetime.combine(start, datetime.min.time()) - timedelta(days=1)   # a day's margin for time zones; the phone keeps ids
    meals = db.query(models.MealLog).filter(models.MealLog.user_id == user.id, models.MealLog.is_deleted.is_(False), models.MealLog.logged_at >= from_at).order_by(models.MealLog.logged_at).limit(1000).all()
    workouts = db.query(models.WorkoutEntry).filter(models.WorkoutEntry.user_id == user.id, models.WorkoutEntry.is_deleted.is_(False),
                                                    models.WorkoutEntry.source != 'Health Connect', models.WorkoutEntry.day >= start.isoformat()).limit(500).all()
    return {'meals': [{'id': m.id, 'at': m.logged_at.isoformat() + 'Z', 'meal': (m.meal_type.value if m.meal_type else 'other'),
                       'kcal': round(m.total_calories or 0, 1), 'protein_g': round(m.total_protein_g or 0, 1),
                       'carbs_g': round(m.total_carbs_g or 0, 1), 'fat_g': round(m.total_fat_g or 0, 1)} for m in meals],
            'workouts': [{'id': w.id, 'day': w.day, 'name': w.name, 'minutes': w.minutes} for w in workouts if w.minutes > 0]}
