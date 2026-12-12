"""Rings, streaks and the recap (Phase 23); the rules are in services/rings.py.

  GET   /api/v1/rings                          today's rings, the last 7 days, the streak with freezes, rest days, goals and leagues
  PUT   /api/v1/rings/settings                 {eat, move, mind}   daily goals
  POST  /api/v1/rings/rest                     {rest: true|false}  make today a rest day (2 a week), or undo it
  GET   /api/v1/rings/recap?period=month|year&at=YYYY-MM|YYYY
  GET   /api/v1/communities/<slug>/league      this week's league in a club, and last week's top three
  POST  /api/v1/communities/<slug>/league      {join: true|false}
"""
import re
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException, Query
from routers.auth import get_current_active_user
from routers.personalization import local_now, prefs_for
from services import rings
from services.abuse_limits import consume
from services.i18n import msg, tr

RULE = msg('A day counts when you close 2 of your 3 rings. Every 7 days in a row earn a freeze (you can hold 2), and a freeze covers a missed day by itself. Rest days keep your streak going.')


class GoalsInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    eat: int = Field(ge=rings.LIMITS['eat'][0], le=rings.LIMITS['eat'][1])
    move: int = Field(ge=rings.LIMITS['move'][0], le=rings.LIMITS['move'][1])
    mind: int = Field(ge=rings.LIMITS['mind'][0], le=rings.LIMITS['mind'][1])


class RestInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    rest: bool = True


class LeagueInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    join: bool


def _prefs(db, user_id):
    return prefs_for(db.get(models.PersonalizationProfile, user_id))


def rest_weekdays(db, user_id) -> set[int]:
    """The rest weekdays the person chose in their plan. Without a plan there are none: the plan's defaults are not a choice."""
    row = db.get(models.PersonalizationProfile, user_id)
    chosen = (row.preferences or {}).get('rest_days') if row else None
    return {int(d) for d in chosen if str(d).isdigit() and 0 <= int(d) <= 6} if isinstance(chosen, list) else set()


def _rest_days(db, user_id) -> set[date]:
    out = set()
    for (day,) in db.query(models.StreakRecord.local_day).filter_by(user_id=user_id, kind='rest'):
        try: out.add(date.fromisoformat(day))
        except ValueError: continue
    return out


def history(db, user, today: date, days: int = rings.LOOKBACK):
    """(raw numbers, rings, goals) for the last `days` days of one person."""
    prefs = _prefs(db, user.id)
    goals = rings.goals_for(db.get(models.RingSettings, user.id))
    start = today - timedelta(days=days - 1)
    raw = rings.collect(db, {user.id: prefs.timezone}, start, today)[user.id]
    return raw, {d: rings.day_rings(v, goals) for d, v in raw.items()}, goals, prefs


def overview(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    prefs = _prefs(db, user.id); today = local_now(prefs).date()
    raw, by_day, goals, prefs = history(db, user, today)
    rest = _rest_days(db, user.id); weekdays = rest_weekdays(db, user.id)
    empty = rings.day_rings({}, goals)
    monday = today - timedelta(days=today.weekday())
    week = [{'day': (today - timedelta(days=i)).isoformat(), **by_day.get(today - timedelta(days=i), empty)} for i in range(6, -1, -1)]
    clubs = db.query(models.Community.slug, models.Community.name).join(models.LeagueMember, models.LeagueMember.community_id == models.Community.id).filter(
        models.LeagueMember.user_id == user.id, models.Community.archived.is_(False)).order_by(models.Community.name).limit(20).all()
    return {'today': today.isoformat(), 'rings': by_day.get(today, empty), 'goals': goals, 'limits': rings.LIMITS, 'week': week,
            'kcal_today': round(raw.get(today, {}).get('kcal', 0)),
            'streak': rings.streak(by_day, today, rest, weekdays), 'rule': tr(RULE),
            'rest': {'today': today in rest or today.weekday() in weekdays, 'planned_weekday': today.weekday() in weekdays, 'weekdays': sorted(weekdays),
                     'left': max(0, rings.REST_PER_WEEK - sum(monday <= d <= today for d in rest if d.weekday() not in weekdays))},
            'leagues': [{'slug': s, 'name': n} for s, n in clubs]}


def save_settings(data: GoalsInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'ring-goals', user.id, 30, 3600)
    row = db.get(models.RingSettings, user.id)
    if not row: row = models.RingSettings(user_id=user.id); db.add(row)
    row.eat_goal, row.move_goal, row.mind_goal = data.eat, data.move, data.mind
    db.commit()
    return overview(user, db)


def rest_today(data: RestInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'ring-rest', user.id, 20, 3600)
    prefs = _prefs(db, user.id); today = local_now(prefs).date()
    row = db.query(models.StreakRecord).filter_by(user_id=user.id, local_day=today.isoformat()).with_for_update().first()
    if data.rest and not row:
        if today.weekday() in rest_weekdays(db, user.id): return overview(user, db)   # already a planned rest day
        monday = today - timedelta(days=today.weekday())
        used = sum(monday <= d <= today for d in _rest_days(db, user.id))
        if used >= rings.REST_PER_WEEK: raise HTTPException(409, tr("You've used this week's 2 rest days. Your streak can still use a freeze."))
        db.add(models.StreakRecord(user_id=user.id, local_day=today.isoformat(), kind='rest'))
    elif not data.rest and row and row.kind == 'rest':
        db.delete(row)
    db.commit()
    return overview(user, db)


def _period(period: str, at: str, today: date) -> tuple[date, date]:
    if period == 'year':
        if not re.fullmatch(r'\d{4}', at): raise HTTPException(422, tr('Choose a year.'))
        year = int(at)
        if not 2000 <= year <= today.year: raise HTTPException(422, tr('Choose a year.'))
        return date(year, 1, 1), min(date(year, 12, 31), today)
    if not re.fullmatch(r'\d{4}-\d{2}', at): raise HTTPException(422, tr('Choose a month.'))
    year, month = int(at[:4]), int(at[5:])
    if not (2000 <= year and 1 <= month <= 12) or date(year, month, 1) > today: raise HTTPException(422, tr('Choose a month.'))
    end = (date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1))
    return date(year, month, 1), min(end, today)


def recap_view(period: Literal['month', 'year'] = Query('month'), at: str = Query('', max_length=7),
               user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    from datetime import datetime
    from services import mind
    prefs = _prefs(db, user.id); today = local_now(prefs).date()
    start, end = _period(period, at or (str(today.year) if period == 'year' else today.strftime('%Y-%m')), today)
    goals = rings.goals_for(db.get(models.RingSettings, user.id))
    raw = rings.collect(db, {user.id: prefs.timezone}, start, end)[user.id]
    by_day = {d: rings.day_rings(v, goals) for d, v in raw.items()}
    since, until = datetime.combine(start - timedelta(days=1), datetime.min.time()), datetime.combine(end + timedelta(days=2), datetime.min.time())
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(prefs.timezone)
    foods = [name for name, at_ in db.query(models.MealItem.display_name, models.MealLog.logged_at).join(models.MealLog, models.MealItem.meal_log_id == models.MealLog.id).filter(
        models.MealLog.user_id == user.id, models.MealLog.is_deleted.is_(False), models.MealLog.logged_at >= since, models.MealLog.logged_at < until)
        if start <= rings._local(at_, tz).date() <= end]
    sports = {}
    for sport, at_, metres in db.query(models.Activity.sport, models.Activity.started_at, models.Activity.distance_m).filter(
            models.Activity.user_id == user.id, models.Activity.is_deleted.is_(False), models.Activity.started_at >= since, models.Activity.started_at < until):
        if start <= rings._local(at_, tz).date() <= end: sports[sport] = sports.get(sport, 0) + (metres or 0) / 1000
    moods = [v['mood'] for d, v in mind.checkins(db, user, start).items() if d <= end and v.get('mood')]
    out = rings.recap(raw, by_day, start, end, period, foods, moods, sports)
    first = db.query(models.MealLog.logged_at).filter(models.MealLog.user_id == user.id, models.MealLog.is_deleted.is_(False)).order_by(models.MealLog.logged_at).first()
    out['first_year'] = (first[0].year if first else today.year)
    out['today'] = today.isoformat(); out['goals'] = goals
    return out


# ── The club league ─────────────────────────────────────────────────────────────────────────────────────────────────

def _club(db, slug, user):
    from routers import communities
    communities.require_flags(db)
    club = communities.by_slug(db, slug)
    if not communities.can_read(db, club, user): raise HTTPException(403, tr('This community is private.'))
    return club, communities.membership(db, club, user.id)


def _table(db, club, ids: list[str], start: date, end: date, viewer: str):
    from routers import social
    profiles = {p.user_id: p for p in db.query(models.SocialProfile).filter(models.SocialProfile.user_id.in_(ids))} if ids else {}
    tzs = {u: _prefs(db, u).timezone for u in ids}
    goals = {r.user_id: rings.goals_for(r) for r in db.query(models.RingSettings).filter(models.RingSettings.user_id.in_(ids))} if ids else {}
    raw = rings.collect(db, tzs, start, end)
    hidden = social.blocked_ids(db, viewer)
    rows = []
    for uid in ids:
        if uid in hidden or uid not in profiles: continue
        days = [rings.day_rings(v, goals.get(uid, rings.DEFAULT_GOALS)) for d, v in raw[uid].items() if start <= d <= end]
        p = profiles[uid]
        rows.append({'handle': p.handle, 'display_name': p.display_name, 'character_id': p.character_id, 'me': uid == viewer,
                     'points': sum(rings.points(r) for r in days), 'closed': sum(r['closed'] for r in days), 'perfect': sum(r['closed'] == 3 for r in days)})
    rows.sort(key=lambda r: (-r['points'], -r['closed'], r['display_name'].lower()))
    for i, r in enumerate(rows): r['rank'] = i + 1 if i == 0 or r['points'] != rows[i - 1]['points'] else rows[i - 1]['rank']
    return rows


def league(slug: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    club, member = _club(db, slug, user)
    today = local_now(_prefs(db, user.id)).date(); monday = today - timedelta(days=today.weekday())
    ids = [u for (u,) in db.query(models.LeagueMember.user_id).join(models.CommunityMember, (models.CommunityMember.community_id == models.LeagueMember.community_id) & (
        models.CommunityMember.user_id == models.LeagueMember.user_id)).filter(models.LeagueMember.community_id == club.id, models.CommunityMember.status == 'active').limit(200)]
    joined = user.id in ids
    return {'club': {'slug': club.slug, 'name': club.name}, 'joined': joined, 'can_join': bool(member and member.status == 'active'),
            'week': {'start': monday.isoformat(), 'end': (monday + timedelta(days=6)).isoformat(), 'days_left': 6 - today.weekday()},
            'table': _table(db, club, ids, monday, today, user.id),
            'last_week': _table(db, club, ids, monday - timedelta(days=7), monday - timedelta(days=1), user.id)[:3],
            'rule': tr('Each ring gives up to 100 points a day, so closing it is the most it can earn: going far past your goal never wins. Weeks start on Monday. Only your points and rings closed are shown.')}


def league_join(slug: str, data: LeagueInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'league-join', user.id, 30, 3600)
    club, member = _club(db, slug, user)
    row = db.get(models.LeagueMember, (club.id, user.id))
    if data.join:
        if not (member and member.status == 'active'): raise HTTPException(403, tr('Join the club first.'))
        if not row: db.add(models.LeagueMember(community_id=club.id, user_id=user.id))
    elif row: db.delete(row)
    db.commit()
    return league(slug, user, db)
