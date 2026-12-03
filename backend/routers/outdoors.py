"""GPS outdoors (Phase 12): saved routes and the route builder, the heatmap of your own routes, running plans that adapt, and live
location links for a trusted contact.

Everything here is private to its owner, except a live link, which anyone holding the link can open until it expires. The link's
secret is shown once and only its hash is kept, it carries only the recent trail of this one activity, and it stops working an
hour after the activity ends (or at once, if the person stops it)."""
import hashlib
import secrets
from datetime import date, datetime, timedelta
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException, Query
from routers.auth import get_current_active_user
from routers.personalization import local_now, prefs_for
from services import activity_stats, run_plans as rp
from services.abuse_limits import consume
from timeutil import utcnow

Sport = Literal['walk', 'run', 'hike', 'ride']
MAX_ROUTES = 100
MAX_ROUTE_POINTS = 500
LIVE_HOURS = 12            # a link never outlives this, even if the activity is never ended
LIVE_AFTER_END = timedelta(hours=1)
LIVE_TRAIL = 240


def today_for(db, user):
    return local_now(prefs_for(db.get(models.PersonalizationProfile, user.id))).date()


# ── Saved routes and the route builder ─────────────────────────────────────

def _valid_points(points):
    out = []
    for p in points:
        if not (isinstance(p, (list, tuple)) and len(p) >= 2):
            raise ValueError('Each point is [latitude, longitude].')
        lat, lon = float(p[0]), float(p[1])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError('A point is outside the map.')
        out.append([round(lat, 6), round(lon, 6)])
    return out


def route_length(points, loop=False):
    pts = points + ([points[0]] if loop and len(points) > 2 else [])
    return sum(activity_stats.metres(a, b) for a, b in zip(pts, pts[1:]))


class RouteInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    sport: Sport = 'run'
    points: list = Field(default_factory=list, max_length=MAX_ROUTE_POINTS)
    loop: bool = False
    from_activity: Optional[str] = Field(default=None, min_length=36, max_length=36)

    @field_validator('points')
    @classmethod
    def points_ok(cls, value):
        return _valid_points(value)


def route_view(r, full=True):
    data = {'id': r.id, 'name': r.name, 'sport': r.sport, 'distance_m': round(r.distance_m, 1), 'loop': r.loop,
            'created_at': r.created_at.isoformat() + 'Z'}
    if full:
        data['points'] = r.points
    else:
        step = max(1, len(r.points) // 40)
        data['preview'] = r.points[::step]
    return data


def list_routes(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    rows = db.query(models.SavedRoute).filter(models.SavedRoute.user_id == user.id).order_by(models.SavedRoute.created_at.desc()).all()
    return {'routes': [route_view(r, full=False) for r in rows]}


def create_route(data: RouteInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'route-create', str(user.id), 60, 3600)
    if db.query(models.SavedRoute).filter(models.SavedRoute.user_id == user.id).count() >= MAX_ROUTES:
        raise HTTPException(status_code=409, detail='You have 100 saved routes. Delete one to save another.')
    points, sport = data.points, data.sport
    if data.from_activity:
        a = db.get(models.Activity, data.from_activity)
        if not a or a.is_deleted or a.user_id != user.id:
            raise HTTPException(status_code=404, detail='Activity not found.')
        route = a.route or []
        step = max(1, len(route) // MAX_ROUTE_POINTS + 1)
        points = [[round(p[0], 6), round(p[1], 6)] for p in route[::step]]
        if route and points[-1] != [round(route[-1][0], 6), round(route[-1][1], 6)]:
            points.append([round(route[-1][0], 6), round(route[-1][1], 6)])
        sport = a.sport
    if len(points) < 2:
        raise HTTPException(status_code=422, detail='A route needs at least two points.')
    loop = data.loop and len(points) > 2
    row = models.SavedRoute(user_id=user.id, name=data.name.strip(), sport=sport, points=points, loop=loop, distance_m=route_length(points, loop))
    db.add(row)
    db.commit()
    return {'route': route_view(row)}


def get_route(route_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    row = db.get(models.SavedRoute, route_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status_code=404, detail='Route not found.')
    return {'route': route_view(row)}


def delete_route(route_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    row = db.get(models.SavedRoute, route_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status_code=404, detail='Route not found.')
    db.delete(row)
    db.commit()
    return None


# ── Heatmap ─────────────────────────────────────────────────────────────────

def heatmap(sport: Optional[Sport] = Query(None), user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Every route you recorded (yours only, with their real ends), thinned for drawing. The newest 400."""
    rows = db.query(models.Activity).filter(models.Activity.user_id == user.id, models.Activity.is_deleted.is_(False))
    if sport:
        rows = rows.filter(models.Activity.sport == sport)
    rows = rows.order_by(models.Activity.started_at.desc()).limit(400).all()
    lines = []
    for a in rows:
        route = a.route or []
        if len(route) < 2:
            continue
        step = max(1, len(route) // 300)
        lines.append({'sport': a.sport, 'points': [[p[0], p[1]] for p in route[::step]] + [[route[-1][0], route[-1][1]]]})
    return {'lines': lines, 'activities': len(lines)}


# ── Running plans ───────────────────────────────────────────────────────────

class PlanInput(BaseModel):
    goal: Literal['5k', '10k', 'half', 'marathon']
    level: Literal['new', 'regular'] = 'regular'
    days: Literal[3, 4, 5] = 3
    recent_5k_s: Optional[int] = Field(default=None, ge=rp.MIN_PACE * 5, le=rp.MAX_PACE * 5)
    start: Literal['this_week', 'next_week'] = 'next_week'


class PlanResult(BaseModel):
    activity_id: str = Field(min_length=36, max_length=36)
    effort: Optional[Literal[1, 2, 3, 4]] = None              # easy, good, hard, too hard
    steps: Optional[list] = Field(default=None, max_length=80)  # the phone's per-step metres and seconds, for intervals


def active_plan(db, user):
    return db.query(models.RunPlan).filter(models.RunPlan.user_id == user.id, models.RunPlan.status == 'active').order_by(models.RunPlan.created_at.desc()).first()


def recent_5k(db, user):
    """The fastest 5 km (or prediction from a longer effort) in the last 90 days of runs, if any."""
    since = utcnow() - timedelta(days=90)
    best = None
    for a in db.query(models.Activity).filter(models.Activity.user_id == user.id, models.Activity.sport == 'run',
                                              models.Activity.is_deleted.is_(False), models.Activity.started_at >= since):
        s = rp.predicted_5k(a)
        if s and (best is None or s < best):
            best = s
    return best


def plan_view(plan, today):
    runs = rp.schedule(plan, today)
    state = plan.state
    p5 = state['p5']
    done = sum(1 for r in runs if r['status'] == 'done')
    upcoming = next((r for r in runs if r['status'] in ('today', 'planned')), None)
    return {'id': plan.id, 'goal': plan.goal, 'level': plan.level, 'days': plan.days, 'weeks': plan.weeks, 'status': plan.status,
            'start_date': plan.start_date.isoformat(), 'week': max(1, min(plan.weeks, (today - plan.start_date).days // 7 + 1)),
            'paces': {z: rp.pace_for(p5, z) for z in rp.ZONES} | {'race': rp.goal_pace(p5, plan.goal)},
            'predicted_s': round(rp.riegel(p5 * 5, 5000, rp.GOALS[plan.goal][0])), 'p5_source': state.get('p5_source'),
            'runs': runs, 'done': done, 'total': len(runs), 'next': upcoming, 'changes': state.get('changes', [])[-6:]}


def get_plan(user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    plan = active_plan(db, user)
    if not plan:
        return {'plan': None, 'recent_5k_s': recent_5k(db, user)}
    today = today_for(db, user)
    if rp.adapt(plan, today):          # missed runs lighten next week, once
        db.commit()
    return {'plan': plan_view(plan, today)}


def create_plan(data: PlanInput, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'run-plan-create', str(user.id), 20, 86400)
    today = today_for(db, user)
    for old in db.query(models.RunPlan).filter(models.RunPlan.user_id == user.id, models.RunPlan.status == 'active'):
        old.status = 'ended'
    found = None if data.recent_5k_s else recent_5k(db, user)
    p5 = (data.recent_5k_s or found or rp.DEFAULT_5K_PACE[data.level] * 5) / 5
    source = 'typed' if data.recent_5k_s else 'gps' if found else 'default'
    if data.goal == 'marathon' and data.level == 'new':
        raise HTTPException(status_code=422, detail='Start with a 5 km or 10 km plan first: a marathon plan expects you to run 30 minutes comfortably.')
    weeks = rp.GOALS[data.goal][1]
    start = rp.start_monday(today) + (timedelta(days=7) if data.start == 'next_week' else timedelta())
    plan = models.RunPlan(user_id=user.id, goal=data.goal, level=data.level, days=data.days, weeks=weeks, start_date=start,
                          state={'p5': round(p5, 1), 'p5_source': source, 'results': {}, 'changes': [], 'week_scale': {}, 'hard': []})
    db.add(plan)
    db.commit()
    return {'plan': plan_view(plan, today)}


def end_plan(plan_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    plan = db.get(models.RunPlan, plan_id)
    if not plan or plan.user_id != user.id:
        raise HTTPException(status_code=404, detail='Plan not found.')
    plan.status = 'ended'
    db.commit()
    return None


def record_run(plan_id: str, key: str, data: PlanResult, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """A saved GPS activity counts for one planned run: it is graded against the targets, and the plan adapts."""
    plan = db.get(models.RunPlan, plan_id)
    if not plan or plan.user_id != user.id or plan.status != 'active':
        raise HTTPException(status_code=404, detail='Plan not found.')
    activity = db.get(models.Activity, data.activity_id)
    if not activity or activity.is_deleted or activity.user_id != user.id:
        raise HTTPException(status_code=404, detail='Activity not found.')
    today = today_for(db, user)
    runs = {r['key']: r for r in rp.schedule(plan, today)}
    run = runs.get(key)
    if not run:
        raise HTTPException(status_code=404, detail='That run is not in your plan.')
    state = dict(plan.state)
    results = dict(state.get('results', {}))
    if any(r.get('activity_id') == activity.id for k, r in results.items() if k != key):
        raise HTTPException(status_code=409, detail='That activity already counts for another run.')
    result = rp.grade(run, activity, data.steps)
    result.update(activity_id=activity.id, effort=data.effort, on=today.isoformat())
    results[key] = result
    state['results'] = results
    plan.state = state
    made = rp.adapt(plan, today, effort=data.effort, result=result, fresh_5k_s=rp.predicted_5k(activity))
    db.commit()
    return {'result': result, 'changes': made, 'plan': plan_view(plan, today)}


def plan_result_for(db, activity):
    """The planned run this activity counted for, for the activity's summary."""
    for plan in db.query(models.RunPlan).filter(models.RunPlan.user_id == activity.user_id).order_by(models.RunPlan.created_at.desc()).limit(3):
        for key, r in (plan.state or {}).get('results', {}).items():
            if r.get('activity_id') == activity.id:
                run = next((x for x in rp.schedule(plan, plan.start_date) if x['key'] == key), None)
                return {'type': run['type'] if run else None, 'week': run['week'] if run else None, 'verdict': r.get('verdict'),
                        'completed': r.get('completed')}
    return None


# ── Live location for a trusted contact ───────────────────────────────────

def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


class LiveStart(BaseModel):
    sport: Sport = 'run'
    name: str = Field(min_length=1, max_length=40)


class LivePoint(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    accuracy_m: float = Field(default=10, ge=0, le=5000)
    distance_m: float = Field(default=0, ge=0, le=1_000_000)
    elapsed_s: float = Field(default=0, ge=0, le=86400 * 2)
    paused: bool = False


def _owned_share(db, user, share_id):
    row = db.get(models.LiveShare, share_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status_code=404, detail='Live link not found.')
    return row


def start_live(data: LiveStart, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'live-start', str(user.id), 12, 3600)
    now = utcnow()
    for old in db.query(models.LiveShare).filter(models.LiveShare.user_id == user.id, models.LiveShare.ended_at.is_(None)):
        old.ended_at, old.expires_at = now, min(old.expires_at, now + LIVE_AFTER_END)
    token = secrets.token_urlsafe(24)
    row = models.LiveShare(user_id=user.id, token_hash=_hash(token), name=data.name.strip(), sport=data.sport, started_at=now,
                           expires_at=now + timedelta(hours=LIVE_HOURS), trail=[], progress=None)
    db.add(row)
    db.commit()
    return {'id': row.id, 'token': token, 'path': f'/live/{token}', 'expires_at': row.expires_at.isoformat() + 'Z'}


def live_point(share_id: str, data: LivePoint, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    consume(db, 'live-point', str(user.id), 720, 3600)   # one every 5 s at most, on average
    row = _owned_share(db, user, share_id)
    now = utcnow()
    if row.ended_at or row.expires_at <= now:
        raise HTTPException(status_code=410, detail='This live link has ended.')
    trail = list(row.trail or [])
    trail.append([round(data.lat, 6), round(data.lon, 6), int(now.timestamp())])
    row.trail = trail[-LIVE_TRAIL:]
    row.progress = {'distance_m': round(data.distance_m, 1), 'elapsed_s': round(data.elapsed_s), 'accuracy_m': round(data.accuracy_m), 'paused': data.paused}
    row.updated_at = now
    db.commit()
    return {'ok': True}


def end_live(share_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Finished: the contact sees "finished" and the last position for an hour, then the link stops working."""
    row = _owned_share(db, user, share_id)
    now = utcnow()
    if not row.ended_at:
        row.ended_at = now
    row.expires_at = min(row.expires_at, now + LIVE_AFTER_END)
    db.commit()
    return {'ok': True}


def stop_live(share_id: str, user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Stop sharing now: the link and the trail are deleted."""
    db.delete(_owned_share(db, user, share_id))
    db.commit()
    return None


def view_live(token: str, db: Session = Depends(get_db)):
    """What the trusted contact sees, no sign-in: the name chosen for the link, the sport, the recent trail and progress."""
    from flask import request
    consume(db, 'live-view', request.remote_addr or 'unknown', 1200, 3600)   # a page refreshing every 15 s is 240 an hour
    if not 16 <= len(token) <= 64:
        raise HTTPException(status_code=404, detail='This live link has ended or does not exist.')
    row = db.query(models.LiveShare).filter(models.LiveShare.token_hash == _hash(token)).first()
    now = utcnow()
    if not row or row.expires_at <= now:
        raise HTTPException(status_code=404, detail='This live link has ended or does not exist.')
    age = (now - row.updated_at).total_seconds() if row.updated_at else None
    status = 'finished' if row.ended_at else 'waiting' if age is None else 'live' if age <= 120 else 'quiet'
    return {'name': row.name, 'sport': row.sport, 'started_at': row.started_at.isoformat() + 'Z', 'status': status,
            'updated_at': row.updated_at.isoformat() + 'Z' if row.updated_at else None, 'seconds_since_update': None if age is None else round(age),
            'trail': row.trail or [], 'progress': row.progress, 'expires_at': row.expires_at.isoformat() + 'Z'}
