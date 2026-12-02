"""Follow-along classes (Phase 9): save a finished class, and its leaderboard.

POST /api/v1/classes/<id>/results  {reps, seconds, steps: [reps per move]}
GET  /api/v1/classes/<id>/board    this week's top 10 (each person's best), your best, your place, and each move's class average

Privacy: someone shows by their @handle only when they have a public social profile; everyone else is "A TrackCal member".
Under-18 accounts never appear on a board and see only their own result and the class averages."""
import re
from datetime import datetime, timedelta, timezone

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException
from routers.auth import get_current_active_user
from routers.personalization import local_now, prefs_for
from services.abuse_limits import consume
from services.i18n import msg, tr

CLASS_ID = re.compile(r'^[a-z0-9-]{2,40}$')
MEMBER = msg('A TrackCal member')


class ClassResultInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    reps: int = Field(ge=0, le=5000)
    seconds: int = Field(ge=0, le=14400)
    steps: list[int] = Field(max_length=60)


def checked(class_id):
    if not CLASS_ID.match(class_id or ''): raise HTTPException(404, 'Not found')
    return class_id


def save_result(class_id: str, data: ClassResultInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    checked(class_id)
    if any(s < 0 or s > 1000 for s in data.steps) or sum(data.steps) != data.reps: raise HTTPException(422, 'The moves must add up to the total reps.')
    consume(db, 'class-result', str(user.id), 30, 3600)
    day = local_now(prefs_for(db.get(models.PersonalizationProfile, user.id))).date().isoformat()
    db.add(models.ClassResult(user_id=user.id, class_id=class_id, day=day, reps=data.reps, seconds=data.seconds, steps=data.steps)); db.commit()
    return {'saved': True, **board_view(db, user, class_id)}


def board(class_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    return board_view(db, user, checked(class_id))


def board_view(db, user, class_id):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    week = db.query(models.ClassResult, models.User.is_minor).join(models.User, models.User.id == models.ClassResult.user_id) \
        .filter(models.ClassResult.class_id == class_id, models.ClassResult.created_at >= now - timedelta(days=7)).all()
    best = {}
    for r, minor in week:
        if minor and r.user_id != user.id: continue                     # under-18s never appear on anyone else's board
        if r.user_id not in best or (r.reps, -r.seconds) > (best[r.user_id][0].reps, -best[r.user_id][0].seconds): best[r.user_id] = (r, minor)
    ranked = sorted(best.values(), key=lambda x: (-x[0].reps, x[0].seconds))
    profiles = {p.user_id: p for p in db.query(models.SocialProfile).filter(models.SocialProfile.user_id.in_([r.user_id for r, _ in ranked]))} if ranked else {}
    def name(r):
        p = profiles.get(r.user_id)
        return '@' + p.handle if p and not p.private else tr(MEMBER)
    public = [(r, m) for r, m in ranked if not m]
    mine = next((r for r, _ in ranked if r.user_id == user.id), None)
    others = [r for r, m in public if r.user_id != user.id]
    place = (1 + sum(1 for r in others if (r.reps, -r.seconds) > (mine.reps, -mine.seconds))) if mine else None
    beaten = round(100 * sum(1 for r in others if r.reps < mine.reps) / len(others)) if mine and others else None
    month = db.query(models.ClassResult.steps).filter(models.ClassResult.class_id == class_id, models.ClassResult.created_at >= now - timedelta(days=30)).limit(2000).all()
    lengths = [len(s) for (s,) in month if s]
    usual = max(set(lengths), key=lengths.count) if lengths else 0
    same = [s for (s,) in month if s and len(s) == usual]
    step_avg = [round(sum(s[i] for s in same) / len(same)) for i in range(usual)] if same else []
    # Equal results share a place (1, 2, 2, 4), and among equals you come first, so the list agrees with "your place".
    public.sort(key=lambda x: (-x[0].reps, x[0].seconds, x[0].user_id != user.id))
    shared = lambda r: 1 + sum(1 for o, _ in public if (o.reps, -o.seconds) > (r.reps, -r.seconds))
    top = [] if user.is_minor else [{'rank': shared(r), 'name': tr(msg('You')) if r.user_id == user.id else name(r), 'you': r.user_id == user.id, 'reps': r.reps,
                                     'minutes': round(r.seconds / 60, 1)} for r, _ in public[:10]]
    return {'class_id': class_id, 'people': len(public) + (1 if user.is_minor and mine else 0), 'top': top, 'public': not user.is_minor,
            'you': {'reps': mine.reps, 'minutes': round(mine.seconds / 60, 1), 'place': None if user.is_minor else place, 'beat_percent': None if user.is_minor else beaten} if mine else None,
            'step_avg': step_avg}
