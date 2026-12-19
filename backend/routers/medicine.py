"""Weight-loss medicine companion (Phase 5): the course a doctor prescribed, doses taken, side effects, the muscle guard and
a report for the doctor. The rules live in services/glp1.py; this module reads and writes the account's records.
TrackCal records and reminds; it never chooses, changes or times a dose."""
import uuid
from datetime import date, datetime, time, timedelta, timezone
from timeutil import utcnow
from typing import Literal, Optional
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session, selectinload

import models
from database import get_db
from flask_app.params import Depends, HTTPException, Query
from routers.auth import get_current_active_user
from routers.cloud_nutrition import diary_view, prefs, today
from services import glp1
from services.abuse_limits import consume

STRENGTH = ('bodyweight', 'strength', 'camera')   # training categories that count as strength work


class CourseInput(BaseModel):
    drug: str
    dose: float = Field(gt=0, le=100, allow_inf_nan=False)
    time: str = Field(pattern=r'^(?:[01]\d|2[0-3]):[0-5]\d$')
    start_date: date
    confirm_unusual: bool = False   # the person checked a dose that isn't one of the medicine's usual steps

    @field_validator('drug')
    @classmethod
    def known(cls, v):
        if v not in glp1.DRUGS: raise ValueError('Choose a medicine from the list.')
        return v


class DoseInput(BaseModel):
    day: date
    status: Literal['taken', 'skipped'] = 'taken'
    site: Optional[str] = None

    @field_validator('site')
    @classmethod
    def site_known(cls, v):
        if v is not None and v not in glp1.SITES: raise ValueError('Choose an injection site from the list.')
        return v


class EffectInput(BaseModel):
    day: date
    symptom: str
    severity: int = Field(ge=1, le=3)
    note: str = Field(default='', max_length=200)

    @field_validator('symptom')
    @classmethod
    def symptom_known(cls, v):
        if v not in glp1.SYMPTOMS: raise ValueError('Choose a symptom from the list.')
        return v


def course_of(db, user):
    return db.query(models.MedicineCourse).filter_by(user_id=user.id, ended_on=None).order_by(models.MedicineCourse.created_at.desc()).first()


def course_view(c):
    return {'id': c.id, 'drug': c.drug, 'dose': c.dose, 'every_days': c.every_days, 'time': c.time, 'start_date': c.start_date, 'ended_on': c.ended_on}


def dose_view(d):
    return {'id': d.id, 'day': d.day, 'dose': d.dose, 'status': d.status, 'site': d.site}


def effect_view(e):
    return {'id': e.id, 'day': e.day, 'symptom': e.symptom, 'severity': e.severity, 'note': e.note or ''}


def _weights(db, user, since):
    rows = db.query(models.WellnessMeasurement).filter_by(user_id=user.id, kind='weight').filter(models.WellnessMeasurement.recorded_at >= since).order_by(models.WellnessMeasurement.recorded_at).all()
    zone = ZoneInfo(prefs(db, user).timezone)
    by_day = {}
    for r in rows:   # the last weigh-in of each day
        by_day[r.recorded_at.replace(tzinfo=timezone.utc).astimezone(zone).date().isoformat()] = round(r.canonical_value, 1)
    return sorted(by_day.items())


def _protein_days(db, user, first: date, last: date):
    """{day: grams} for days with food logged."""
    settings = prefs(db, user); zone = ZoneInfo(settings.timezone)
    start = datetime.combine(first, time.min, zone).astimezone(timezone.utc).replace(tzinfo=None)
    end = datetime.combine(last + timedelta(days=1), time.min, zone).astimezone(timezone.utc).replace(tzinfo=None)
    rows = db.query(models.MealLog).filter_by(user_id=user.id, is_deleted=False).filter(models.MealLog.logged_at >= start, models.MealLog.logged_at < end)\
        .options(selectinload(models.MealLog.items)).limit(2000).all()
    out = {}
    for log in rows:
        v = diary_view(log, settings.timezone)
        out[v['day']] = out.get(v['day'], 0) + (v['totals']['protein'] or 0)
    return {d: round(g, 1) for d, g in out.items()}


def _strength_days(db, user, first: date):
    from routers.training import CATEGORIES
    zone = ZoneInfo(prefs(db, user).timezone)
    since = datetime.combine(first, time.min, zone).astimezone(timezone.utc).replace(tzinfo=None)
    rows = db.query(models.WorkoutSession).filter_by(user_id=user.id, is_deleted=False, status='completed').filter(models.WorkoutSession.completed_at >= since).all()
    days = []
    for r in rows:
        keys = [e.get('exercise_id') for e in (r.details or {}).get('exercises', [])]
        if any(CATEGORIES.get(k) in STRENGTH for k in keys):
            days.append(r.completed_at.replace(tzinfo=timezone.utc).astimezone(zone).date().isoformat())
    return days


def overview(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Everything the medicine page shows: the course and where the person is in it, recent doses and side effects,
    protein and water targets, and the muscle guard for this week."""
    now = today(db, user)
    c = course_of(db, user)
    since = now - timedelta(days=84)
    doses = db.query(models.MedicineDose).filter_by(user_id=user.id).filter(models.MedicineDose.day >= since.isoformat()).order_by(models.MedicineDose.day).all() if c else []
    effects = db.query(models.SideEffectLog).filter_by(user_id=user.id).filter(models.SideEffectLog.day >= since.isoformat()).order_by(models.SideEffectLog.day.desc(), models.SideEffectLog.created_at.desc()).limit(200).all()
    weights = _weights(db, user, utcnow() - timedelta(days=90))
    target = glp1.targets(weights[-1][1] if weights else None, [])
    week = _protein_days(db, user, now - timedelta(days=6), now)
    guard = glp1.muscle_guard(glp1.loss_rate(weights, now), list(week.values()), target['protein_g'], len(_strength_days(db, user, now - timedelta(days=6))))
    course_doses = [d for d in doses if c and d.course_id == c.id]
    return {'today': now.isoformat(),
            'drugs': [{'id': k, **{f: v[f] for f in ('name', 'brands', 'every_days', 'injection')}, 'doses': list(v['doses'])} for k, v in glp1.DRUGS.items()],
            'sites': list(glp1.SITES), 'symptoms': {'common': list(glp1.COMMON), 'urgent': list(glp1.URGENT), 'doctor': list(glp1.DOCTOR)},
            'course': course_view(c) if c else None,
            'schedule': glp1.schedule(course_view(c), [dose_view(d) for d in course_doses], now) if c else None,
            'next_site': glp1.next_site([d.site for d in course_doses if d.site]) if c and glp1.DRUGS[c.drug]['injection'] else None,
            'doses': [dose_view(d) for d in reversed(course_doses)][:30], 'effects': [effect_view(e) for e in effects][:30],
            'targets': target, 'weights': weights[-12:], 'loss': glp1.loss_rate(weights, now), 'guard': guard}


def set_course(data: CourseInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Start (or replace) the prescribed course. A dose that isn't one of the medicine's usual steps needs a second look,
    because "0.25" typed as "25" is easy to do."""
    consume(db, 'medicine-course', str(user.id), 30, 3600)
    if not glp1.usual_dose(data.drug, data.dose) and not data.confirm_unusual:
        raise HTTPException(409, 'That dose isn’t one of the usual steps for this medicine. Please check your prescription.')   # the app asks to confirm
    if data.start_date > today(db, user) + timedelta(days=60): raise HTTPException(422, 'Choose a start date in the next two months.')
    old = course_of(db, user)
    if old: old.ended_on = today(db, user).isoformat()
    c = models.MedicineCourse(id=str(uuid.uuid4()), user_id=user.id, drug=data.drug, dose=data.dose, every_days=glp1.DRUGS[data.drug]['every_days'],
                              time=data.time, start_date=data.start_date.isoformat())
    db.add(c); db.commit()
    return {'course': course_view(c)}


def end_course(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    c = course_of(db, user)
    if not c: raise HTTPException(404, 'No medicine course is running.')
    c.ended_on = today(db, user).isoformat(); db.commit()
    return {'ended': True}


def log_dose(data: DoseInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """A dose taken (or skipped on purpose) on a day; a second one the same day replaces the first."""
    consume(db, 'medicine-dose', str(user.id), 60, 3600)
    c = course_of(db, user)
    if not c: raise HTTPException(409, 'Add your medicine first.')
    if data.day > today(db, user): raise HTTPException(422, 'Doses can be logged for today or earlier.')
    if data.day.isoformat() < c.start_date: raise HTTPException(422, 'That day is before this course started.')
    row = db.query(models.MedicineDose).filter_by(course_id=c.id, day=data.day.isoformat()).first()
    if not row:
        row = models.MedicineDose(id=str(uuid.uuid4()), user_id=user.id, course_id=c.id, day=data.day.isoformat(), dose=c.dose)
        db.add(row)
    row.status, row.site, row.dose = data.status, data.site if glp1.DRUGS[c.drug]['injection'] else None, c.dose
    db.commit()
    return {'dose': dose_view(row)}


def delete_dose(identifier: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    row = db.get(models.MedicineDose, identifier)
    if not row or row.user_id != user.id: raise HTTPException(404, 'Dose not found.')
    db.delete(row); db.commit()
    return {'deleted': True}


def log_effect(data: EffectInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """A side effect, answered with what to do: get help now, tell your doctor today, self-care, or nothing needed."""
    consume(db, 'medicine-effect', str(user.id), 60, 3600)
    if data.day > today(db, user): raise HTTPException(422, 'Side effects can be logged for today or earlier.')
    recent = db.query(models.SideEffectLog).filter_by(user_id=user.id).filter(models.SideEffectLog.day >= (data.day - timedelta(days=6)).isoformat()).all()
    row = models.SideEffectLog(id=str(uuid.uuid4()), user_id=user.id, day=data.day.isoformat(), symptom=data.symptom, severity=data.severity, note=data.note.strip() or None)
    db.add(row); db.commit()
    advice = glp1.side_effect_advice(data.symptom, data.severity, [effect_view(r) for r in recent] + [effect_view(row)])
    return {'effect': effect_view(row), 'advice': advice}


def delete_effect(identifier: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    row = db.get(models.SideEffectLog, identifier)
    if not row or row.user_id != user.id: raise HTTPException(404, 'Side effect not found.')
    db.delete(row); db.commit()
    return {'deleted': True}


def report(weeks: int = Query(12, ge=1, le=52), user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Week by week for the doctor, from the course's start (at most `weeks` back)."""
    c = course_of(db, user) or db.query(models.MedicineCourse).filter_by(user_id=user.id).order_by(models.MedicineCourse.created_at.desc()).first()
    if not c: raise HTTPException(404, 'Add your medicine first.')
    now = today(db, user)
    first = max(date.fromisoformat(c.start_date), now - timedelta(days=7 * weeks - 1))
    doses = db.query(models.MedicineDose).filter_by(course_id=c.id).filter(models.MedicineDose.day >= first.isoformat()).all()
    effects = db.query(models.SideEffectLog).filter_by(user_id=user.id).filter(models.SideEffectLog.day >= first.isoformat()).all()
    weights = _weights(db, user, datetime.combine(first, time.min) - timedelta(days=1))
    out = glp1.doctor_report(course_view(c), [dose_view(d) for d in doses], [effect_view(e) for e in effects], weights,
                             _protein_days(db, user, first, now), _strength_days(db, user, first), now, weeks)
    out['drug_name'] = glp1.DRUGS[c.drug]['name']; out['brands'] = glp1.DRUGS[c.drug]['brands']; out['every_days'] = c.every_days
    return out
