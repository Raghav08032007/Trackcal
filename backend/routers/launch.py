"""Launch (Phase 20): ratings, beta applications, error reports, the public accuracy figures and the launch room for
admins. See services/launch.py for the rules. No `from __future__ import annotations`: the binder needs real types."""
from typing import List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException, Query, Request
from routers.auth import get_current_active_user
from services import launch
from services.abuse_limits import consume
from services.i18n import msg


def admin(user):
    if user.role != models.UserRole.admin: raise HTTPException(403, 'Only an administrator can do this.')


class RatingInput(BaseModel):
    stars: Optional[int] = Field(default=None, ge=1, le=5)   # empty: "Not now"
    comment: Optional[str] = Field(default=None, max_length=1000)
    platform: Literal['web', 'android'] = 'web'


class BetaInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    country: str = Field(pattern=r'^[A-Za-z]{2}$')
    phone: Literal['android', 'iphone', 'both', 'none']
    interests: List[str] = Field(default_factory=list, max_length=10)
    language: str = Field(default='en', max_length=8)
    note: Optional[str] = Field(default=None, max_length=500)
    consent: bool


class DecisionInput(BaseModel):
    approve: bool


class ErrorInput(BaseModel):
    kind: str = Field(default='Error', max_length=200)
    message: str = Field(default='', max_length=2000)
    where: str = Field(default='/', max_length=500)
    stack: Optional[str] = Field(default=None, max_length=8000)
    release: Optional[str] = Field(default=None, max_length=40)


def rating_prompt(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    return {'ask': launch.should_ask(db, user)}


def add_rating(data: RatingInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'rating', user.id, 10, 86400)
    return launch.rate(db, user, data.stars, data.comment, data.platform)


def ratings(days: int = Query(90, ge=7, le=365), user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    admin(user); return launch.ratings_summary(db, days)


def apply_beta(data: BetaInput, request: Request, db: Session = Depends(get_db)):
    if not data.consent: raise HTTPException(422, msg('Tick the box so we may email you about the beta.'))
    consume(db, 'beta-apply', request.client.host or 'unknown', 10, 3600)
    consume(db, 'beta-apply-all', 'all', 500, 3600)
    return launch.apply(db, data.model_dump())


def beta(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    admin(user); return launch.beta_view(db)


def decide_beta(application_id: str, data: DecisionInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    admin(user); return launch.decide(db, application_id, data.approve)


def report_error(data: ErrorInput, request: Request, db: Session = Depends(get_db)):
    """From the web app's crash catcher. Anyone may send (a crash can happen before sign-in), so it is rate limited per address."""
    consume(db, 'client-error', request.client.host or 'unknown', 30, 3600)
    consume(db, 'client-error-all', 'all', 2000, 3600)
    launch.record_error(db, 'web', data.kind, data.message, data.where, data.stack, data.release)
    return {'ok': True}


def errors(days: int = Query(14, ge=1, le=90), user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    admin(user); return launch.errors_view(db, days)


def resolve(fingerprint: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    admin(user); return launch.resolve_error(db, fingerprint)


def public_accuracy(db: Session = Depends(get_db)):
    return launch.public_accuracy(db)


def launch_room(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    admin(user); return launch.health(db)
