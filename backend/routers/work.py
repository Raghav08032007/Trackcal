"""TrackCal at work (Phase 24, flag `work`): a company, its teams and team challenges. The rules for what a company may
see are in services/partners.py: groups of at least 5 people, rounded, from verified movement only.

  GET    /api/v1/work                               my company, my team, running team challenges with team standings
  POST   /api/v1/work                               {name, teams[], timezone}   start a free 30-day pilot; I run it
  POST   /api/v1/work/preview                       {code}   the company and its teams, before joining
  POST   /api/v1/work/join                          {code, team_id, consent: true}
  PUT    /api/v1/work/team                          {team_id}   change my team
  DELETE /api/v1/work/membership                    leave
  GET    /api/v1/work/admin                         (company admins) people, teams, seats, challenges and the group report
  POST   /api/v1/work/admin/code                    a new join code (the old one stops working)
  POST   /api/v1/work/admin/teams                   {name}
  PUT    /api/v1/work/admin/teams/<id>              {name}
  DELETE /api/v1/work/admin/teams/<id>              its people stay, without a team
  PUT    /api/v1/work/admin/people/<id>             {role}
  DELETE /api/v1/work/admin/people/<id>             remove someone
  POST   /api/v1/work/admin/challenges              {title, metric, starts_on, ends_on}
  DELETE /api/v1/work/admin/challenges/<id>         cancel it
  DELETE /api/v1/work/admin                         close the company (everyone is removed; their own data stays theirs)

What a company sees about people: names, teams and the date they joined, so it can manage seats. Health figures only as
group averages. It never sees meals, weight, sleep, mood, cycle, glucose, lab results or anyone's own numbers.
"""
import hashlib
import secrets
from datetime import date, datetime, timedelta
from typing import Literal, Optional
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException
from routers.auth import get_current_active_user
from routers.coach_clients import display_name
from services import adventure, partners
from services.abuse_limits import consume
from services.feature_flags import is_enabled
from timeutil import utcnow

PILOT_DAYS, PILOT_SEATS, MAX_TEAMS, WEEKS = 30, 60, 20, 4
CODE_ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'
METRICS = partners.METRICS


def require_flag(db):
    if not is_enabled(db, 'work'): raise HTTPException(404, 'TrackCal at work is not available yet.')


def digest(code):
    return hashlib.sha256(code.strip().upper().replace('-', '').replace(' ', '').encode()).hexdigest()


def new_code():
    raw = ''.join(secrets.choice(CODE_ALPHABET) for _ in range(10))
    return raw[:5] + '-' + raw[5:]


def membership(db, user_id):
    m = db.get(models.OrgMember, str(user_id))
    if not m: return None, None
    org = db.get(models.Organisation, m.org_id)
    return (m, org) if org and not org.archived else (None, None)


def org_today(org):
    return adventure.now().astimezone(ZoneInfo(org.timezone)).date()


def phase(c, today):
    if c.status != 'active': return 'cancelled'
    return 'upcoming' if today < date.fromisoformat(c.starts_on) else 'ended' if today > date.fromisoformat(c.ends_on) else 'running'


def members_of(db, org_id):
    return db.query(models.OrgMember).filter_by(org_id=org_id).all()


def challenge_view(db, org, c, members, today, me_id=None):
    start, end = date.fromisoformat(c.starts_on), date.fromisoformat(c.ends_on)
    until = min(end, today)
    since = {m.user_id: datetime.combine(start, datetime.min.time()) - timedelta(days=1) for m in members if m.team_id}
    days = partners.verified(db, since, org.timezone, start, until) if until >= start else {u: {} for u in since}
    teams = {}
    for m in members:
        if m.team_id: teams.setdefault(m.team_id, {})[m.user_id] = days.get(m.user_id, {})
    rows, hidden = partners.standings(c.metric, teams, start, until)
    names = {t.id: t.name for t in db.query(models.OrgTeam).filter_by(org_id=org.id).all()}
    for r in rows: r['team'] = names.get(r['team_id'], ''); r['mine'] = any(m.user_id == me_id and m.team_id == r['team_id'] for m in members)
    mine = partners.score(c.metric, days.get(me_id, {}), start, until) if me_id in days else None
    return {'id': c.id, 'title': c.title, 'metric': c.metric, 'starts_on': c.starts_on, 'ends_on': c.ends_on,
            'phase': phase(c, today), 'standings': rows, 'hidden_teams': hidden, 'mine': mine}


def org_view(org, members):
    return {'id': org.id, 'name': org.name, 'plan': org.plan, 'seats': org.seats, 'used': len(members), 'pilot_ends_on': org.pilot_ends_on,
            'timezone': org.timezone}


def overview(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    m, org = membership(db, user.id)
    base = {'min_group': partners.MIN_GROUP, 'pilot': {'days': PILOT_DAYS, 'seats': PILOT_SEATS}}
    if not m: return {**base, 'org': None}
    members, today = members_of(db, org.id), org_today(org)
    teams = db.query(models.OrgTeam).filter_by(org_id=org.id).order_by(models.OrgTeam.name).all()
    count = {t.id: sum(1 for x in members if x.team_id == t.id) for t in teams}
    rows = db.query(models.OrgChallenge).filter_by(org_id=org.id, status='active').order_by(models.OrgChallenge.starts_on.desc()).limit(20).all()
    return {**base, 'org': org_view(org, members), 'me': {'role': m.role, 'team_id': m.team_id, 'joined_at': m.joined_at.isoformat() + 'Z'},
            'teams': [{'id': t.id, 'name': t.name, 'people': count[t.id]} for t in teams],
            'challenges': [challenge_view(db, org, c, members, today, user.id) for c in rows if phase(c, today) != 'ended' or date.fromisoformat(c.ends_on) >= today - timedelta(days=14)]}


class TeamName(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(min_length=1, max_length=40)

    @field_validator('name')
    @classmethod
    def tidy(cls, v):
        v = ' '.join(v.split())
        if not v: raise ValueError('Give the team a name.')
        return v


class StartInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(min_length=2, max_length=80)
    teams: list[str] = Field(min_length=1, max_length=MAX_TEAMS)
    timezone: str = Field(default='UTC', max_length=64)

    @field_validator('name')
    @classmethod
    def tidy(cls, v): return ' '.join(v.split())

    @field_validator('teams')
    @classmethod
    def team_names(cls, v):
        names = []
        for n in v:
            n = ' '.join(n.split())[:40]
            if n and n.lower() not in {x.lower() for x in names}: names.append(n)
        if not names: raise ValueError('Add at least one team.')
        return names

    @field_validator('timezone')
    @classmethod
    def zone(cls, v):
        try: ZoneInfo(v)
        except Exception: raise ValueError('Choose a valid time zone.')
        return v


def start(data: StartInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db); consume(db, 'work-start', str(user.id), 3, 86400)
    db.query(models.User).filter_by(id=user.id).with_for_update().one()
    if membership(db, user.id)[0]: raise HTTPException(409, 'You are already in a company on TrackCal. Leave it first.')
    stale = db.get(models.OrgMember, user.id)
    if stale: db.delete(stale); db.flush()
    code = new_code()
    org = models.Organisation(name=data.name, code_hash=digest(code), plan='pilot', seats=PILOT_SEATS, timezone=data.timezone, created_by=user.id,
                              pilot_ends_on=str(adventure.now().astimezone(ZoneInfo(data.timezone)).date() + timedelta(days=PILOT_DAYS)))
    db.add(org); db.flush()
    db.add_all(models.OrgTeam(org_id=org.id, name=n) for n in data.teams)
    db.add(models.OrgMember(user_id=user.id, org_id=org.id, role='admin', consent_at=utcnow()))
    db.commit()
    return {'code': code, **overview(user, db)}


class CodeInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    code: str = Field(min_length=6, max_length=20)


def find_org(db, user, code):
    consume(db, 'work-code', str(user.id), 10, 3600)   # guessing codes is slow
    org = db.query(models.Organisation).filter_by(code_hash=digest(code), archived=False).first()
    if not org: raise HTTPException(404, 'That code did not work. Check it with the person who sent it.')
    return org


def preview(data: CodeInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    org = find_org(db, user, data.code)
    teams = db.query(models.OrgTeam).filter_by(org_id=org.id).order_by(models.OrgTeam.name).all()
    return {'org': {'name': org.name}, 'teams': [{'id': t.id, 'name': t.name} for t in teams], 'min_group': partners.MIN_GROUP}


class JoinInput(CodeInput):
    team_id: Optional[str] = Field(default=None, max_length=36)
    consent: Literal[True]


def join(data: JoinInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    if user.is_minor: raise HTTPException(403, 'TrackCal at work is for adults.')
    org = find_org(db, user, data.code)
    db.query(models.Organisation).filter_by(id=org.id).with_for_update().one()   # the last seat goes to one person only
    m, current = membership(db, user.id)
    if m and current.id != org.id: raise HTTPException(409, 'You are already in a company on TrackCal. Leave it first.')
    if m: return overview(user, db)
    if len(members_of(db, org.id)) >= org.seats: raise HTTPException(409, 'This company has used all its seats. Ask the person who runs it.')
    team = db.get(models.OrgTeam, data.team_id) if data.team_id else None
    if data.team_id and (not team or team.org_id != org.id): raise HTTPException(422, 'Choose one of this company\'s teams.')
    stale = db.get(models.OrgMember, user.id)
    if stale: db.delete(stale); db.flush()
    db.add(models.OrgMember(user_id=user.id, org_id=org.id, team_id=team.id if team else None, role='member', consent_at=utcnow()))
    db.commit()
    return overview(user, db)


class TeamInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    team_id: Optional[str] = Field(default=None, max_length=36)


def choose_team(data: TeamInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    m, org = membership(db, user.id)
    if not m: raise HTTPException(404, 'You are not in a company on TrackCal.')
    team = db.get(models.OrgTeam, data.team_id) if data.team_id else None
    if data.team_id and (not team or team.org_id != org.id): raise HTTPException(422, 'Choose one of this company\'s teams.')
    m.team_id = team.id if team else None; db.commit()
    return overview(user, db)


def leave(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    m, org = membership(db, user.id)
    if not m: return overview(user, db)
    if m.role == 'admin':
        others = [x for x in members_of(db, org.id) if x.user_id != m.user_id]
        if others and not any(x.role == 'admin' for x in others):
            raise HTTPException(409, 'Make someone else an admin first, or close the company.')
        db.delete(m); db.flush()
        if not others: db.delete(org)    # the last person out closes it
        db.commit()
        return overview(user, db)
    db.delete(m); db.commit()
    return overview(user, db)


# ── Company admins ─────────────────────────────────────────────────────────────────────────────────────────

def admin_of(db, user):
    require_flag(db)
    m, org = membership(db, user.id)
    if not m or m.role != 'admin': raise HTTPException(403, 'Only the people who run this company on TrackCal can do this.')
    return org


def week_start(d):
    return d - timedelta(days=d.weekday())


def report(db, org, members, today):
    """The last WEEKS weeks (Monday to Sunday, this week so far), for the whole company and each team.
    Any group under MIN_GROUP people shows nothing (None)."""
    first = week_start(today) - timedelta(weeks=WEEKS - 1)
    since = {m.user_id: m.joined_at for m in members}
    days = partners.verified(db, since, org.timezone, first, today)
    teams = db.query(models.OrgTeam).filter_by(org_id=org.id).order_by(models.OrgTeam.name).all()
    weeks = []
    for i in range(WEEKS):
        a = first + timedelta(weeks=i); b = min(a + timedelta(days=6), today)
        everyone = {m.user_id: days.get(m.user_id, {}) for m in members if m.joined_at.date() <= b}
        by_team = []
        for t in teams:
            group = {u: d for u, d in everyone.items() if any(m.user_id == u and m.team_id == t.id for m in members)}
            by_team.append({'team_id': t.id, 'team': t.name, 'figures': partners.group_figures(group, a, b)})
        weeks.append({'start': str(a), 'end': str(b), 'company': partners.group_figures(everyone, a, b), 'teams': by_team})
    return {'weeks': weeks, 'min_group': partners.MIN_GROUP}


def admin_view(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    org = admin_of(db, user)
    members, today = members_of(db, org.id), org_today(org)
    teams = db.query(models.OrgTeam).filter_by(org_id=org.id).order_by(models.OrgTeam.name).all()
    names = {t.id: t.name for t in teams}
    people = sorted(({'id': m.user_id, 'name': display_name(db, m.user_id), 'team': names.get(m.team_id), 'team_id': m.team_id, 'role': m.role,
                      'joined_on': str(m.joined_at.date()), 'me': m.user_id == user.id} for m in members), key=lambda p: (p['team'] or '~', p['name'].lower()))
    rows = db.query(models.OrgChallenge).filter_by(org_id=org.id).order_by(models.OrgChallenge.starts_on.desc()).limit(30).all()
    return {'org': org_view(org, members), 'teams': [{'id': t.id, 'name': t.name, 'people': sum(1 for m in members if m.team_id == t.id)} for t in teams],
            'people': people, 'challenges': [challenge_view(db, org, c, members, today) for c in rows if c.status == 'active'],
            'report': report(db, org, members, today)}


def admin_code(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    org = admin_of(db, user); code = new_code()
    org.code_hash = digest(code); db.commit()
    return {'code': code}


def admin_add_team(data: TeamName, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    org = admin_of(db, user)
    teams = db.query(models.OrgTeam).filter_by(org_id=org.id).all()
    if len(teams) >= MAX_TEAMS: raise HTTPException(409, 'A company can have up to 20 teams.')
    if any(t.name.lower() == data.name.lower() for t in teams): raise HTTPException(409, 'There is already a team with that name.')
    db.add(models.OrgTeam(org_id=org.id, name=data.name)); db.commit()
    return admin_view(user, db)


def team_of(db, org, team_id):
    t = db.get(models.OrgTeam, str(team_id))
    if not t or t.org_id != org.id: raise HTTPException(404, 'Team not found.')
    return t


def admin_rename_team(team_id: str, data: TeamName, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    org = admin_of(db, user); t = team_of(db, org, team_id)
    t.name = data.name; db.commit()
    return admin_view(user, db)


def admin_delete_team(team_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    org = admin_of(db, user); t = team_of(db, org, team_id)
    db.query(models.OrgMember).filter_by(team_id=t.id).update({'team_id': None}); db.delete(t); db.commit()
    return admin_view(user, db)


def person_of(db, org, person_id):
    m = db.get(models.OrgMember, str(person_id))
    if not m or m.org_id != org.id: raise HTTPException(404, 'That person is not in this company.')
    return m


class RoleInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    role: Literal['admin', 'member']


def admin_role(person_id: str, data: RoleInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    org = admin_of(db, user); m = person_of(db, org, person_id)
    if data.role == 'member' and m.role == 'admin' and not any(x.role == 'admin' and x.user_id != m.user_id for x in members_of(db, org.id)):
        raise HTTPException(409, 'A company needs at least one admin.')
    m.role = data.role; db.commit()
    return admin_view(user, db)


def admin_remove(person_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    org = admin_of(db, user); m = person_of(db, org, person_id)
    if m.user_id == user.id: raise HTTPException(409, 'To leave, use "Leave the company".')
    db.delete(m); db.commit()
    return admin_view(user, db)


class ChallengeInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: str = Field(min_length=3, max_length=120)
    metric: Literal[partners.METRICS]  # type: ignore[valid-type]
    starts_on: date
    ends_on: date

    @field_validator('title')
    @classmethod
    def tidy(cls, v): return ' '.join(v.split())

    @model_validator(mode='after')
    def sensible(self):
        if not 3 <= (self.ends_on - self.starts_on).days + 1 <= 60: raise ValueError('Team challenges last 3 to 60 days.')
        return self


def admin_challenge(data: ChallengeInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    org = admin_of(db, user); today = org_today(org)
    if not today - timedelta(days=7) <= data.starts_on <= today + timedelta(days=90): raise HTTPException(422, 'Team challenges start within the last week or the next 90 days.')
    running = [c for c in db.query(models.OrgChallenge).filter_by(org_id=org.id, status='active').all() if phase(c, today) != 'ended']
    if len(running) >= 5: raise HTTPException(409, 'A company can run up to 5 team challenges at a time.')
    db.add(models.OrgChallenge(org_id=org.id, title=data.title, metric=data.metric, starts_on=str(data.starts_on), ends_on=str(data.ends_on)))
    db.commit()
    return admin_view(user, db)


def admin_cancel(challenge_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    org = admin_of(db, user)
    c = db.get(models.OrgChallenge, str(challenge_id))
    if not c or c.org_id != org.id: raise HTTPException(404, 'Challenge not found.')
    c.status = 'cancelled'; db.commit()
    return admin_view(user, db)


def admin_close(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    org = admin_of(db, user)
    db.delete(org); db.commit()       # members, teams and challenges go with it; nobody's own records are touched
    return overview(user, db)
