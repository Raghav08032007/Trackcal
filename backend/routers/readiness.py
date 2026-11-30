"""GET /api/v1/personalization/readiness: last night's sleep score and morning report, today's readiness and the last 14 nights
(Phase 8, services/sleep.py). `muscles` is the recovery map's 0-100 average, worked out in the app from saved training."""
from datetime import timedelta

from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, Query
from routers.auth import get_current_active_user
from routers.personalization import local_now, prefs_for, reward
from services import gamification, sleep as rules
from services.i18n import tr

NIGHTS = 14


def nights(db, user, today, minor):
    """Each of the last 21 days' row, and the sleep score of every night logged, scored against the 7 nights before it."""
    first = today - timedelta(days=NIGHTS + 7)
    rows = {r.day: r for r in db.query(models.DailyWellness).filter(models.DailyWellness.user_id == user.id,
            models.DailyWellness.day >= first.isoformat(), models.DailyWellness.day <= today.isoformat())}
    scores = {}
    for n in range(NIGHTS + 7, -1, -1):
        key = (today - timedelta(days=n)).isoformat(); row = rows.get(key)
        if not row or not row.sleep_hours: continue
        past = [rows[k].bed_time for k in ((today - timedelta(days=n + i)).isoformat() for i in range(1, 8)) if k in rows]
        scores[key] = rules.sleep_score({'sleep_hours': row.sleep_hours, 'awakenings': row.awakenings, 'sleep_quality': row.sleep_quality,
                                         'bed_time': row.bed_time}, past, minor)
    return rows, scores


def award_good_night(db, user, day):
    """10 XP, once a day, for a night scoring 70 or more: good sleep grows your character."""
    today = local_now(prefs_for(db.get(models.PersonalizationProfile, user.id))).date()
    if day != today.isoformat(): return 0
    _, scores = nights(db, user, today, bool(user.is_minor))
    if not scores.get(day) or scores[day]['score'] < rules.GOOD_NIGHT: return 0
    if not db.get(models.GamificationRule, 'sleep'): gamification.seed(db)     # before migration 0035 has run
    return reward(db, user, 'sleep', f'sleep:{day}')


def readiness_view(muscles: int | None = Query(None, ge=0, le=100), user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    prefs = prefs_for(db.get(models.PersonalizationProfile, user.id)); today = local_now(prefs).date(); key = today.isoformat()
    rows, scores = nights(db, user, today, bool(user.is_minor))
    row = rows.get(key)
    sleep = scores.get(key)
    previous = [rows[d].resting_hr for d in ((today - timedelta(days=i)).isoformat() for i in range(1, NIGHTS + 1)) if d in rows]
    heart = rules.heart_part(row.resting_hr if row else None, previous)
    from routers.training_trend import collect
    from services import training_load as tl
    ratio = tl.summarise(collect(db, user.id, prefs, today, 4), today, 4)['trend']['ratio']
    body = rules.body_part(muscles, row.sore if row else None, row.energy if row else None)
    ready = rules.readiness(sleep, heart, rules.load_part(ratio), body)
    week = [scores[d]['hours'] for d in ((today - timedelta(days=i)).isoformat() for i in range(1, 8)) if d in scores]
    morning = rules.report(sleep, week)
    notes = []
    if heart and heart['diff'] >= 5: notes.append(tr(rules.HEART_HIGH, diff=heart['diff']))
    if morning and morning['short_by_min'] >= 30: notes.append(tr(rules.SHORT_NIGHT, minutes=min(90, round(morning['short_by_min'] / 15) * 15)))
    if ready: ready = {**ready, 'label': tr(ready['label']), 'advice': tr(ready['advice'])}
    if morning: morning = {**morning, 'label': tr(morning['label']), 'tip': tr(morning['tip'])}
    return {'today': key, 'sleep': sleep, 'report': morning, 'heart': heart, 'load_ratio': ratio, 'muscles': muscles, 'readiness': ready, 'notes': notes,
            'night': {f: getattr(row, f) if row else None for f in ('bed_time', 'wake_time', 'awakenings', 'sleep_quality', 'sleep_hours', 'resting_hr', 'sore', 'energy')},
            'nights': [{'day': d, 'hours': s['hours'], 'score': s['score']} for d, s in sorted(scores.items()) if d > (today - timedelta(days=NIGHTS)).isoformat()],
            'good_night': rules.GOOD_NIGHT}
