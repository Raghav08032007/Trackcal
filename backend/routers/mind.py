"""Calm mind (Phase 22): mood check-ins, their trend, finished sessions and course progress. The companion's AI call is in the
web gateway (flask_app/web_gateway.py, /api/mind/companion), with its rules in services/mind_companion.py.

  GET    /api/v1/mind                     today's check-in, the last 90 days of moods, the trend, course progress, minutes this week
  POST   /api/v1/mind/checkins            {mood, feelings[], note}   today's check-in (a second one today replaces it)
  DELETE /api/v1/mind/checkins/<day>      remove one day's check-in
  POST   /api/v1/mind/sessions            {kind, item, minutes}      a finished course day, story, sleep sound, focus or breathing session
  POST   /api/v1/mind/erase               {confirm: "DELETE"}        every check-in and session, at once
"""
import re
from datetime import date, timedelta
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException
from routers.auth import get_current_active_user
from routers.personalization import local_now, prefs_for
from services import mind, screening
from services.abuse_limits import consume
from services.i18n import msg, tr

DAY = re.compile(r'\d{4}-\d{2}-\d{2}')


class CheckinInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    mood: int = Field(ge=1, le=5)
    feelings: list[str] = Field(default_factory=list, max_length=12)
    note: Optional[str] = Field(None, max_length=300)


class SessionInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    kind: Literal['course', 'story', 'sleep', 'focus', 'breathe']
    item: str = Field(max_length=60)
    minutes: int = Field(ge=1, le=240)


class EraseInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    confirm: Literal['DELETE']


def today_for(db, user) -> date:
    return local_now(prefs_for(db.get(models.PersonalizationProfile, user.id))).date()


def _sleep(db, user, since: date) -> dict[date, float]:
    rows = db.query(models.DailyWellness.day, models.DailyWellness.sleep_hours).filter(
        models.DailyWellness.user_id == user.id, models.DailyWellness.day >= since.isoformat(), models.DailyWellness.sleep_hours.isnot(None))
    out = {}
    for day, hours in rows:
        try: out[date.fromisoformat(day)] = float(hours)
        except (TypeError, ValueError): continue
    return out


def overview(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    today = today_for(db, user); since = today - timedelta(days=mind.HISTORY_DAYS - 1)
    series = mind.checkins(db, user, since)
    sessions = db.query(models.MindSession).filter_by(user_id=user.id).order_by(models.MindSession.created_at.desc()).limit(2000).all()
    week, shown = today - timedelta(days=6), mind.trend(series, today, _sleep(db, user, since))
    return {'today': today.isoformat(), 'checkin': series.get(today), 'minor': bool(user.is_minor),
            'days': [{'day': d.isoformat(), 'mood': v['mood'], 'feelings': v.get('feelings', [])} for d, v in sorted(series.items())],
            'trend': shown,
            'courses': mind.course_progress(sessions),
            'course_today': sorted({s.item.split(':')[1] for s in sessions if s.kind == 'course' and s.day == today}),
            'minutes_week': mind.minutes_by_kind(sessions, week),
            'recent': [{'kind': s.kind, 'item': s.item, 'minutes': s.minutes, 'day': s.day.isoformat()} for s in sessions[:8]],
            'low_notice': tr(mind.LOW_NOTICE) if shown['low'] else None}


def save_checkin(data: CheckinInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'mind-checkin', user.id, 60, 3600)
    try: value = mind.clean(data.mood, data.feelings, data.note)
    except ValueError as failure: raise HTTPException(422, tr(str(failure)))
    today = today_for(db, user)
    row = db.query(models.MoodCheckin).filter_by(user_id=user.id, day=today).with_for_update().first()
    if row: row.sealed = mind.seal(user.id, value)
    else: db.add(models.MoodCheckin(user_id=user.id, day=today, sealed=mind.seal(user.id, value)))
    db.commit()
    # A note with words about self-harm brings up the helplines straight away (the note itself stays private: no moderator sees it).
    support = bool(value.get('note')) and screening.screen(value['note']) == 'self_harm'
    if not support and value.get('note'):
        from services.mind_companion import route
        support = route(value['note']) == 'crisis'
    return {'saved': today.isoformat(), 'checkin': value, 'support': support}


def remove_checkin(day: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    if not DAY.fullmatch(day or ''): raise HTTPException(404, msg('Not found'))
    try: when = date.fromisoformat(day)
    except ValueError: raise HTTPException(404, msg('Not found'))
    deleted = db.query(models.MoodCheckin).filter_by(user_id=user.id, day=when).delete()
    db.commit()
    if not deleted: raise HTTPException(404, msg('Not found'))
    return {'removed': day}


def save_session(data: SessionInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'mind-session', user.id, 120, 86400)
    if not mind.valid_item(data.kind, data.item): raise HTTPException(422, tr(msg('That session is not in TrackCal.')))
    if data.kind == 'course':
        _, course, number = data.item.split(':')
        done = mind.course_progress(db.query(models.MindSession).filter_by(user_id=user.id, kind='course').all())[course]
        if int(number) > 1 and int(number) - 1 not in done: raise HTTPException(422, tr(msg('Finish the day before first.')))
    db.add(models.MindSession(user_id=user.id, kind=data.kind, item=data.item, minutes=data.minutes, day=today_for(db, user)))
    db.commit()
    return {'saved': True}


def erase(data: EraseInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    checkins = db.query(models.MoodCheckin).filter_by(user_id=user.id).delete()
    sessions = db.query(models.MindSession).filter_by(user_id=user.id).delete()
    db.commit()
    return {'erased': {'checkins': checkins, 'sessions': sessions}}
