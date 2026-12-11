"""Glucose and meals (Phase 19): which foods spike you.

  GET    /api/v1/glucose/summary?days=14&range=standard|diabetes   readings, each meal's response, foods, time in range, safety
  POST   /api/v1/glucose/readings          {at: "YYYY-MM-DDTHH:MM" local, mg_dl | mmol_l, relation}   a reading typed in
  DELETE /api/v1/glucose/readings/<id>     only readings typed in (the others come back from their source)
  POST   /api/v1/glucose/import            {name, text}   a LibreView, Dexcom Clarity or other CSV export (5 MB at most)
  DELETE /api/v1/glucose/sources/<source>  remove every reading from one import source (libreview, dexcom, csv, manual)
  POST   /api/v1/glucose/meals/<id>/time   {time: "HH:MM"}   when the meal was eaten, on the day it is logged

Readings from Health Connect arrive through routers/health_sync.py. The calculations are in services/glucose.py."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException
from routers.auth import get_current_active_user
from routers.health_sync import HHMM, stable_id
from routers.personalization import local_now, prefs_for
from services import cgm_import, glucose
from services.abuse_limits import consume
from services.i18n import msg

SOURCES = {'manual': 'Typed in', 'libreview': 'LibreView', 'dexcom': 'Dexcom Clarity', 'csv': 'CSV file'}
KEEP_DAYS, MAX_DAYS = 400, 30


def zone_of(db, user) -> str:
    return prefs_for(db.get(models.PersonalizationProfile, user.id)).timezone


def to_utc(local: datetime, zone: str) -> datetime:
    return local.replace(tzinfo=ZoneInfo(zone)).astimezone(timezone.utc).replace(tzinfo=None)


def to_local(at: datetime, zone: str) -> str:
    return at.replace(tzinfo=timezone.utc).astimezone(ZoneInfo(zone)).strftime('%Y-%m-%dT%H:%M')


def meals_between(db, user, start: datetime, end: datetime) -> list[glucose.Meal]:
    logs = (db.query(models.MealLog).filter(models.MealLog.user_id == user.id, models.MealLog.is_deleted.is_(False),
                                            models.MealLog.logged_at >= start, models.MealLog.logged_at <= end)
            .order_by(models.MealLog.logged_at).limit(600).all())
    out = []
    for m in logs:
        names = tuple(i.display_name for i in sorted(m.items, key=lambda i: i.order_index or 0))
        if not names: continue
        carbs = None if any(i.carbs_g is None for i in m.items) else round(sum(i.carbs_g for i in m.items), 1)
        label = names[0] if len(names) == 1 else ', '.join(names[:3]) + (f' +{len(names) - 3}' if len(names) > 3 else '')
        out.append(glucose.Meal(id=m.id, at=m.logged_at, name=label[:120], foods=names, carbs=carbs))
    return out


def summary(days: int = 14, range: str = 'standard', user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    days = max(1, min(int(days), MAX_DAYS))
    kind = range if range in glucose.RANGES else 'standard'
    zone = zone_of(db, user)
    end = datetime.now(timezone.utc).replace(tzinfo=None)
    start = end - timedelta(days=days)
    rows = (db.query(models.GlucoseReading).filter(models.GlucoseReading.user_id == user.id, models.GlucoseReading.at >= start - timedelta(hours=1))
            .order_by(models.GlucoseReading.at).limit(20000).all())
    readings = [glucose.Reading(r.at, r.mg_dl) for r in rows]
    meals = meals_between(db, user, start, end)
    result = glucose.analyse(readings, meals, kind)
    sources: dict[str, int] = {}
    for r in rows: sources[r.source] = sources.get(r.source, 0) + 1
    typed = [r for r in rows if r.source == SOURCES['manual']][-20:]
    for m in result['meals']:
        m['at'] = to_local(m['at'], zone)
        m['suggest'] = to_local(m['suggest'], zone)[11:] if m['suggest'] else None
    for u in result['unlogged']: u['at'] = to_local(u['at'], zone)
    return {**result, 'days': days, 'timezone': zone,
            'readings': [[to_local(r.at, zone), round(r.mg_dl)] for r in glucose.clean(readings) if r.at >= start],
            'sources': [{'source': s, 'readings': n} for s, n in sorted(sources.items())],
            'typed': [{'id': r.id, 'at': to_local(r.at, zone), 'mg_dl': round(r.mg_dl), 'relation': r.relation} for r in reversed(typed)],
            'total': db.query(models.GlucoseReading).filter(models.GlucoseReading.user_id == user.id).count()}


class ReadingInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    at: datetime
    mg_dl: Optional[float] = Field(default=None, ge=20, le=600)
    mmol_l: Optional[float] = Field(default=None, ge=1.1, le=33.3)
    relation: Literal['fasting', 'before_meal', 'after_meal', 'general'] = 'general'

    @model_validator(mode='after')
    def one_value(self):
        if (self.mg_dl is None) == (self.mmol_l is None): raise ValueError(msg('Enter the reading in mg/dL or in mmol/L.'))
        return self


def add_reading(data: ReadingInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'glucose-add', user.id, 120, 3600)
    zone = zone_of(db, user)
    at = to_utc(data.at.replace(tzinfo=None), zone) if data.at.tzinfo is None else data.at.astimezone(timezone.utc).replace(tzinfo=None)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if at > now + timedelta(minutes=5) or at < now - timedelta(days=KEEP_DAYS):
        raise HTTPException(422, msg('Use a time from the past year, not in the future.'))
    mg = data.mg_dl if data.mg_dl is not None else round(data.mmol_l * cgm_import.MMOL, 1)
    row = models.GlucoseReading(id=str(uuid.uuid4()), user_id=user.id, at=at, mg_dl=round(mg, 1), relation=data.relation, source=SOURCES['manual'])
    db.add(row); db.commit()
    return {'id': row.id, 'at': to_local(at, zone), 'mg_dl': round(row.mg_dl), 'relation': row.relation}


def delete_reading(reading_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    row = db.get(models.GlucoseReading, reading_id)
    if not row or row.user_id != user.id or row.source != SOURCES['manual']: raise HTTPException(404, 'Not found')
    db.delete(row); db.commit()
    return {'deleted': True}


class ImportInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(default='', max_length=200)
    text: str = Field(min_length=1, max_length=5_000_000)


def import_file(data: ImportInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'glucose-import', user.id, 20, 3600)
    try: parsed = cgm_import.read(data.text)
    except cgm_import.ImportError_ as e: raise HTTPException(422, str(e))
    zone, now = zone_of(db, user), datetime.now(timezone.utc).replace(tzinfo=None)
    label = SOURCES[parsed['source']]
    points = []
    for local, mg in parsed['readings']:
        try: at = to_utc(local, zone)
        except Exception: continue
        if now - timedelta(days=KEEP_DAYS) <= at <= now + timedelta(minutes=5): points.append((at, mg))
    if not points: raise HTTPException(422, msg('The readings in this file are all more than a year old or in the future.'))
    points.sort()
    lo, hi = points[0][0] - timedelta(minutes=2), points[-1][0] + timedelta(minutes=2)
    existing = sorted(r.at for r in db.query(models.GlucoseReading.at).filter(models.GlucoseReading.user_id == user.id,
                                                                             models.GlucoseReading.at.between(lo, hi)))
    added = same = 0
    import bisect
    for at, mg in points:
        i = bisect.bisect_left(existing, at - timedelta(minutes=2))
        if i < len(existing) and existing[i] <= at + timedelta(minutes=2): same += 1; continue   # already here (this file again, or Health Connect)
        db.add(models.GlucoseReading(id=stable_id(user.id, 'glucose-' + parsed['source'], at.isoformat()), user_id=user.id, at=at, mg_dl=mg,
                                     relation='general', source=label))
        bisect.insort(existing, at); added += 1
    db.commit()
    return {'source': parsed['source'], 'unit': parsed['unit'], 'added': added, 'already': same, 'skipped': parsed['skipped'],
            'from': to_local(points[0][0], zone), 'to': to_local(points[-1][0], zone)}


def delete_source(source: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    if source not in SOURCES: raise HTTPException(404, 'Not found')
    n = db.query(models.GlucoseReading).filter(models.GlucoseReading.user_id == user.id, models.GlucoseReading.source == SOURCES[source]).delete()
    db.commit()
    return {'deleted': n}


class TimeInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    time: str = Field(pattern=HHMM.pattern)


def meal_time(meal_id: str, data: TimeInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """The time a meal was eaten, on the local day it is logged for. Later edits of the meal in the diary keep it."""
    log = db.get(models.MealLog, meal_id)
    if not log or log.user_id != user.id or log.is_deleted: raise HTTPException(404, msg('Meal not found.'))
    zone = zone_of(db, user)
    day = log.logged_at.replace(tzinfo=timezone.utc).astimezone(ZoneInfo(zone)).date()
    hour, minute = map(int, data.time.split(':'))
    at = to_utc(datetime.combine(day, datetime.min.time()).replace(hour=hour, minute=minute), zone)
    if at > datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=5): raise HTTPException(422, msg('That time has not come yet.'))
    log.logged_at = at; db.commit()
    return {'id': log.id, 'at': to_local(at, zone)}
