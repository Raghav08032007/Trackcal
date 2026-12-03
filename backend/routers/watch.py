"""The Wear OS watch (Phase 13): a tile with today's calories, starting a workout, and the reps and heart rate it measured.

Linking, like a TV: the watch can't type a long code, so it shows a short one and the person types that on the web.
  POST   /api/v1/watch/start                 (watch, no key)  {label} -> device_code (secret, kept on the watch) and user_code
  POST   /api/v1/watch/claim                 (watch, no key)  {device_code} -> pending, or the watch key once approved
  POST   /api/v1/watch/approve               (signed in)      {code} the short code shown on the watch
  GET    /api/v1/watch/status                (signed in)      linked watches and recent watch workouts
  DELETE /api/v1/watch/devices/<id>          (signed in)      unlink: the watch key stops working at once
The watch, with its watch key (Authorization: Bearer tcw_…), which can do nothing else:
  GET    /api/v1/watch/today                 today's calories eaten, target and left, burned, protein, steps, water
  POST   /api/v1/watch/workouts              a finished workout: kind, time, reps, heart rate; saved once per id

Only hashes of the device code and the watch key are kept. A short code lasts 10 minutes and links one watch."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException, Request
from routers.auth import get_current_active_user
from routers.personalization import latest_weight, local_now, prefs_for, targets as targets_view
from routers.today import week_inputs
from services import training_load as tl
from services.abuse_limits import consume
from services.i18n import msg, tr
from services.watch_calories import workout_kcal

KEY_PREFIX = 'tcw_'
PAIR_MINUTES, MAX_WATCHES, MAX_HR_POINTS = 10, 3, 360
# No vowels (no accidental words), and none of 0 O 1 I L: easy to read off a small screen and type.
ALPHABET = 'BCDFGHJKMNPQRSTVWXZ23456789'
NOT_LINKED = msg('This watch is not linked any more. Link it again from Me → Watch.')
KINDS = Literal['run', 'walk', 'ride', 'strength', 'hiit', 'yoga', 'other']
KIND_NAMES = {'run': msg('Run'), 'walk': msg('Walk'), 'ride': msg('Ride'), 'strength': msg('Strength'), 'hiit': msg('HIIT'),
              'yoga': msg('Yoga'), 'other': msg('Workout')}


def digest(text: str) -> str: return hashlib.sha256(text.encode()).hexdigest()
def utcnow(): return datetime.now(timezone.utc).replace(tzinfo=None)
def stamp(at): return at.isoformat() + 'Z' if at else None
def normal_code(code: str) -> str: return ''.join(ch for ch in (code or '').upper() if ch.isalnum())


# ── Linking ──────────────────────────────────────────────────────────────────────────────────────────────────────

class StartInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    label: str = Field('', max_length=80)


def start(data: StartInput, request: Request, db: Session = Depends(get_db)):
    consume(db, 'watch-start', request.client.host or 'unknown', 20, 3600)
    device_code = secrets.token_urlsafe(32)
    for _ in range(5):
        user_code = ''.join(secrets.choice(ALPHABET) for _ in range(8))
        if not db.query(models.WatchPairing).filter_by(user_code=user_code).first(): break
    db.add(models.WatchPairing(device_code_hash=digest(device_code), user_code=user_code, label=(data.label or '').strip()[:80],
                               expires_at=utcnow() + timedelta(minutes=PAIR_MINUTES)))
    db.commit()
    return {'device_code': device_code, 'user_code': f'{user_code[:4]}-{user_code[4:]}', 'expires_in': PAIR_MINUTES * 60, 'interval': 5}


class ClaimInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    device_code: str = Field(min_length=20, max_length=80)


def claim(data: ClaimInput, db: Session = Depends(get_db)):
    hashed = digest(data.device_code)
    consume(db, 'watch-claim', hashed, 200, 3600)                  # polled every 5 s for 10 minutes is 120
    row = db.get(models.WatchPairing, hashed)
    if not row or row.claimed_at or row.expires_at < utcnow():
        raise HTTPException(400, msg('That code has expired. Start linking again on the watch.'))
    if not row.approved_at:
        return {'status': 'pending'}
    row.claimed_at = utcnow()
    live = db.query(models.WatchDevice).filter(models.WatchDevice.user_id == row.user_id, models.WatchDevice.revoked_at.is_(None)).order_by(models.WatchDevice.created_at).all()
    for old in live[:max(0, len(live) - MAX_WATCHES + 1)]: old.revoked_at = utcnow()   # three watches at most: the oldest makes room
    key = KEY_PREFIX + secrets.token_urlsafe(32)
    device = models.WatchDevice(user_id=row.user_id, key_hash=digest(key), label=row.label)
    db.add(device); db.commit()
    return {'status': 'linked', 'key': key, 'device_id': device.id}


class ApproveInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    code: str = Field(min_length=8, max_length=12)


def approve(data: ApproveInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'watch-approve', str(user.id), 10, 3600)
    row = db.query(models.WatchPairing).filter_by(user_code=normal_code(data.code)).first()
    if not row or row.claimed_at or row.expires_at < utcnow() or (row.approved_at and row.user_id != user.id):
        raise HTTPException(400, msg('That code is not right or has expired. Check the code on your watch.'))
    row.user_id, row.approved_at = user.id, row.approved_at or utcnow()
    db.commit()
    return {'approved': True, 'label': row.label}


def status(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    watches = db.query(models.WatchDevice).filter(models.WatchDevice.user_id == user.id, models.WatchDevice.revoked_at.is_(None)).order_by(models.WatchDevice.created_at.desc()).all()
    recent = db.query(models.WatchWorkout).filter_by(user_id=user.id).order_by(models.WatchWorkout.started_at.desc()).limit(10).all()
    return {'watches': [{'id': w.id, 'label': w.label, 'linked_at': stamp(w.created_at), 'last_seen_at': stamp(w.last_seen_at)} for w in watches],
            'workouts': [workout_view(w) for w in recent]}


def workout_view(w):
    return {'id': w.id, 'kind': w.kind, 'name': tr(KIND_NAMES.get(w.kind, KIND_NAMES['other'])), 'started_at': stamp(w.started_at),
            'seconds': w.seconds, 'reps': w.reps, 'avg_hr': w.avg_hr, 'max_hr': w.max_hr, 'kcal': w.kcal, 'kcal_source': w.kcal_source, 'hr': w.hr}


def unlink(device_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    device = db.get(models.WatchDevice, device_id)
    if not device or device.user_id != user.id or device.revoked_at: raise HTTPException(404, 'Not found')
    device.revoked_at = utcnow(); db.commit()
    return {'unlinked': True}


def watch_device(request: Request, db: Session = Depends(get_db)):
    """The watch key from Authorization: Bearer tcw_…; never a sign-in token, and nothing else accepts it."""
    scheme, _, key = request.headers.get('Authorization', '').partition(' ')
    if scheme.lower() != 'bearer' or not key.startswith(KEY_PREFIX): raise HTTPException(401, NOT_LINKED)
    device = db.query(models.WatchDevice).filter_by(key_hash=digest(key)).first()
    user = db.get(models.User, device.user_id) if device and not device.revoked_at else None
    if not user or not user.is_active: raise HTTPException(401, NOT_LINKED)
    now = utcnow()
    if not device.last_seen_at or now - device.last_seen_at > timedelta(minutes=5):
        device.last_seen_at = now; db.commit()
    return device, user


# ── What the watch reads and saves ──────────────────────────────────────────────────────────────────────────────

def body_facts(db, user):
    """(weight kg, age in years, sex) for the calorie formulas; any of them may be None."""
    profile = db.query(models.UserProfile).filter_by(user_id=user.id).first()
    kg = latest_weight(db, user) or (profile.weight_kg if profile else None)
    age = None
    if user.date_of_birth:
        age = (utcnow() - user.date_of_birth).days / 365.25
    sex = profile.gender_identity.value if profile and profile.gender_identity else None
    return kg, age, sex


def burned_today(db, user, tz, day, kg):
    """Exercise calories today: what the watch worked out for its workouts, METs for other workouts and GPS activities."""
    start = datetime.combine(datetime.fromisoformat(day), datetime.min.time(), tzinfo=ZoneInfo(tz)).astimezone(timezone.utc).replace(tzinfo=None)
    measured = {w.id: w.kcal for w in db.query(models.WatchWorkout).filter(models.WatchWorkout.user_id == user.id, models.WatchWorkout.started_at >= start - timedelta(days=1)).all()}
    total = 0.0
    entries = db.query(models.WorkoutEntry).filter(models.WorkoutEntry.user_id == user.id, models.WorkoutEntry.is_deleted.is_(False), models.WorkoutEntry.day == day).all()
    for w in entries:
        total += measured[w.id] if w.id in measured else tl.entry_met(w.name)[0] * (kg or 70) * (w.minutes or 0) / 60
    activities = db.query(models.Activity).filter(models.Activity.user_id == user.id, models.Activity.is_deleted.is_(False),
                                                  models.Activity.started_at >= start, models.Activity.started_at < start + timedelta(days=1)).all()
    for a in activities:
        total += tl.activity_met(a.sport, a.distance_m, a.moving_s) * (kg or 70) * a.moving_s / 3600
    return round(total)


def today(auth=Depends(watch_device), db: Session = Depends(get_db)):
    device, user = auth
    consume(db, 'watch-today', device.id, 240, 3600)
    prefs = prefs_for(db.get(models.PersonalizationProfile, user.id))
    day = local_now(prefs).date()
    now = week_inputs(db, user, prefs, day)[-1]
    targets = targets_view(user, db)
    target = round(targets.get('calories') or 0) or None
    eaten = round(now['kcal'])
    kg, age, _ = body_facts(db, user)
    wellness = db.query(models.DailyWellness).filter_by(user_id=user.id, day=str(day)).first()
    return {'day': str(day), 'kcal_eaten': eaten, 'kcal_target': target, 'kcal_left': (target - eaten) if target else None,
            'kcal_burned': burned_today(db, user, prefs.timezone, str(day), kg), 'meals': now['meals'],
            'protein_g': round(now['protein']), 'protein_target_g': round(targets.get('protein') or 0) or None,
            'steps': wellness.steps if wellness else 0, 'active_min': now['active_min'],
            'water_ml': now['water_ml'], 'water_goal_ml': now['water_goal_ml'],
            'weight_kg': round(kg, 1) if kg else None,                 # the watch's live calorie estimate (MET x kg x hours)
            # For heart rate zones on the watch: Tanaka, Monahan & Seals 2001, 208 - 0.7 x age; the watch uses 190 when unknown.
            'max_hr': round(208 - 0.7 * age) if age and 13 <= age <= 100 else None, 'updated_at': stamp(utcnow())}


class WorkoutInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str = Field(pattern=r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
    kind: KINDS
    started_at: datetime
    seconds: int = Field(ge=60, le=6 * 3600)
    reps: int = Field(0, ge=0, le=5000)
    avg_hr: Optional[int] = Field(None, ge=30, le=230)
    max_hr: Optional[int] = Field(None, ge=30, le=240)
    kcal: Optional[float] = Field(None, ge=0, le=5000)             # the watch's own figure, if it has one
    hr: list[list[int]] = Field(default_factory=list, max_length=4000)

    @field_validator('hr')
    @classmethod
    def samples(cls, value):
        for point in value:
            if len(point) != 2 or not (0 <= point[0] <= 6 * 3600) or not (30 <= point[1] <= 240):
                raise ValueError('Each heart rate sample is [seconds, bpm].')
        return value


def thin(samples, limit=MAX_HR_POINTS):
    """At most `limit` samples, evenly spread, in time order; the highest stays in."""
    ordered = sorted(samples)
    if len(ordered) <= limit: return ordered
    step = len(ordered) / limit
    kept = [ordered[int(i * step)] for i in range(limit)]
    top = max(ordered, key=lambda p: p[1])
    if top not in kept: kept[min(range(limit), key=lambda i: abs(kept[i][0] - top[0]))] = top
    return sorted(kept)


def save_workout(data: WorkoutInput, auth=Depends(watch_device), db: Session = Depends(get_db)):
    device, user = auth
    consume(db, 'watch-workout', device.id, 60, 3600)
    existing = db.get(models.WatchWorkout, data.id)
    if existing:
        if existing.user_id != user.id: raise HTTPException(409, msg('That workout id is already used.'))
        return {'workout': workout_view(existing), 'saved': False}       # the watch retried: one copy
    if db.get(models.WorkoutEntry, data.id): raise HTTPException(409, msg('That workout id is already used.'))
    started = data.started_at.astimezone(timezone.utc).replace(tzinfo=None) if data.started_at.tzinfo else data.started_at
    if started > utcnow() + timedelta(minutes=5) or started < utcnow() - timedelta(days=7):
        raise HTTPException(422, msg('A watch workout must be from the last 7 days.'))
    samples = thin(data.hr)
    avg = data.avg_hr or (round(sum(p[1] for p in samples) / len(samples)) if samples else None)
    top = max([data.max_hr or 0] + [p[1] for p in samples]) or None
    kg, age, sex = body_facts(db, user)
    kcal, source = workout_kcal(data.kind, data.seconds, data.kcal, avg, kg, age, sex)
    prefs = prefs_for(db.get(models.PersonalizationProfile, user.id))
    day = started.replace(tzinfo=timezone.utc).astimezone(ZoneInfo(prefs.timezone)).date().isoformat()
    db.add(models.WorkoutEntry(id=data.id, user_id=user.id, day=day, name=tr(KIND_NAMES[data.kind]), minutes=max(1, round(data.seconds / 60)),
                               sets=0, reps=data.reps, source='Watch'))
    row = models.WatchWorkout(id=data.id, user_id=user.id, device_id=device.id, kind=data.kind, started_at=started, seconds=data.seconds,
                              reps=data.reps, avg_hr=avg, max_hr=top, kcal=kcal, kcal_source=source, hr=samples)
    db.add(row); db.commit()
    return {'workout': workout_view(row), 'saved': True}
