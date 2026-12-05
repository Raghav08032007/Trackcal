"""Families (Phase 17, flag `family`): up to five people, a shared shopping list and a week of meals, child profiles made
by a parent, and what each adult chooses to show the others. See services/family.py for the rules about membership."""
import os
import re
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import case
from sqlalchemy.orm import Session

import models
from database import get_db
from flask_app.params import Depends, HTTPException, Query, Request
from routers.auth import _create_access_token, _create_refresh_token, get_current_active_user
from routers.coach_clients import display_name, summary, zone_of
from services import family as fam
from services.feature_flags import is_enabled
from services.i18n import tr
from timeutil import utcnow

INVITE_DAYS, CODE_MINUTES, MAX_LIST, MAX_MEALS_DAY = 7, 10, 300, 12
SLOTS = ('breakfast', 'lunch', 'dinner', 'snack')
THIS_YEAR = lambda: utcnow().year


def iso(value):
    return value.isoformat() + 'Z' if value else None


def require_flag(db):
    if not is_enabled(db, 'family'): raise HTTPException(404, 'Families are not available yet.')


def limit(db, action, subject, count, seconds):
    if os.getenv('APP_ENV') == 'production':
        from services.abuse_limits import consume
        consume(db, action, subject, count, seconds)


def mine(db, user, adult=False):
    """This person's membership and family, or 404; `adult` refuses child profiles."""
    require_flag(db)
    row = fam.membership(db, user.id)
    if not row: raise HTTPException(404, "You're not in a family yet.")
    if adult and row.role == 'child': raise HTTPException(403, 'Ask a parent to do this.')
    return row, db.get(models.Family, row.family_id)


def clean(text, most):
    return re.sub(r'\s+', ' ', (text or '')).strip()[:most]


def notify(db, user_id, code):
    try:
        from services.notifications import _enqueue_now
        with db.begin_nested(): _enqueue_now(db, user_id, 'family', code)
    except Exception: pass


# ---- the family ------------------------------------------------------------------------------------------------------

class Share(BaseModel):
    diary: bool = False
    workouts: bool = False
    weight: bool = False
    sleep: bool = False


def sleep_week(db, user_id, days=7):
    zone = zone_of(db, user_id); today = utcnow().replace(tzinfo=timezone.utc).astimezone(zone).date()
    rows = db.query(models.DailyWellness).filter(models.DailyWellness.user_id == user_id, models.DailyWellness.day >= (today - timedelta(days=days - 1)).isoformat()).all()
    hours = [r.sleep_hours for r in rows if r.sleep_hours]
    return {'nights': len(hours), 'average_hours': round(sum(hours) / len(hours), 1) if hours else None}


def shared(db, from_id, to_id, share):
    """What `from_id` shows `to_id` this week, limited to what they chose."""
    link = SimpleNamespace(id=from_id, client_id=from_id, share={k: share.get(k, False) for k in ('diary', 'workouts', 'weight')}, accepted_at=None)
    out = summary(db, link)
    if share.get('sleep'): out['sleep'] = sleep_week(db, from_id)
    out['share'] = Share(**share).model_dump()
    return out


def child_week(db, child_id, days=7):
    """A child's week for their parents: never calories or weight, only habits."""
    zone = zone_of(db, child_id); today = utcnow().replace(tzinfo=timezone.utc).astimezone(zone).date(); first = today - timedelta(days=days - 1)
    start = datetime.combine(first, datetime.min.time(), zone).astimezone(timezone.utc).replace(tzinfo=None)
    meals = {stamp.replace(tzinfo=timezone.utc).astimezone(zone).date() for (stamp,) in db.query(models.MealLog.logged_at).filter(models.MealLog.user_id == child_id, models.MealLog.logged_at >= start)}
    rows = db.query(models.DailyWellness).filter(models.DailyWellness.user_id == child_id, models.DailyWellness.day >= first.isoformat()).all()
    workouts = db.query(models.WorkoutSession.recorded_minutes).filter(models.WorkoutSession.user_id == child_id, models.WorkoutSession.status == 'completed',
                                                                      models.WorkoutSession.is_deleted.is_(False), models.WorkoutSession.completed_at >= start).all()
    water = [r.water_ml for r in rows if r.water_ml]
    return {'days_with_meals': len(meals), 'active_minutes': sum(r.active_minutes or 0 for r in rows) + sum(int(m or 0) for (m,) in workouts),
            'water_average_ml': round(sum(water) / len(water)) if water else None, **{'sleep': sleep_week(db, child_id, days)}}


def overview(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    row = fam.membership(db, user.id)
    if not row:
        return {'family': None, 'me': {'id': user.id, 'child': bool(user.is_minor)}, 'size': fam.FAMILY_SIZE, 'can_create': not user.is_minor}
    family = db.get(models.Family, row.family_id)
    members = db.query(models.FamilyMember).filter_by(family_id=family.id).order_by(case((models.FamilyMember.role == 'owner', 0), else_=1), models.FamilyMember.joined_at).all()
    outgoing = {s.to_id: s.share for s in db.query(models.FamilyShare).filter_by(from_id=user.id)}
    incoming = {s.from_id: s.share for s in db.query(models.FamilyShare).filter_by(to_id=user.id)}
    adult = row.role != 'child'
    people = []
    for m in members:
        you = m.user_id == user.id
        person = {'id': m.user_id, 'name': display_name(db, m.user_id), 'role': m.role, 'child': m.role == 'child', 'you': you,
                  'age': (THIS_YEAR() - m.birth_year) if m.birth_year else None, 'joined_at': iso(m.joined_at)}
        if m.role == 'child':
            manages = adult and fam.can_manage(db, user, m.user_id) is not None
            person['manage'] = manages
            if manages: person['week'] = child_week(db, m.user_id)
        elif not you and adult:
            person['i_share'] = Share(**outgoing.get(m.user_id, {})).model_dump()
            if any(incoming.get(m.user_id, {}).values()): person['shared'] = shared(db, m.user_id, user.id, incoming[m.user_id])
        people.append(person)
    from services import billing
    payer = billing.family_payer(db, user.id)
    sub = billing.subscription(db, user.id)
    own_family_plan = bool(sub and billing.tier(sub.plan_id) == 'family' and billing.entitled(sub))
    invites = db.query(models.FamilyInvite).filter(models.FamilyInvite.family_id == family.id, models.FamilyInvite.used_at.is_(None),
                                                   models.FamilyInvite.code_hash.isnot(None), models.FamilyInvite.expires_at > utcnow()).count() if adult else 0
    return {'family': {'id': family.id, 'name': family.name, 'owner': family.owner_id == user.id, 'size': len(members), 'max': fam.FAMILY_SIZE},
            'me': {'id': user.id, 'role': row.role, 'child': row.role == 'child'}, 'members': people, 'open_invites': invites,
            'plan': {'covered': bool(payer) or own_family_plan, 'paid_by': display_name(db, payer) if payer else (display_name(db, user.id) if own_family_plan else None),
                     'you_pay': own_family_plan},
            'list_open': db.query(models.FamilyListItem).filter_by(family_id=family.id, checked=False).count(),
            'can_invite': adult and len(members) < fam.FAMILY_SIZE, 'can_add_child': adult and len(members) < fam.FAMILY_SIZE}


class Naming(BaseModel):
    name: str = Field(min_length=1, max_length=60)


def create(data: Naming, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    if user.is_minor: raise HTTPException(403, 'Ask a parent to do this.')
    if not user.email_verified: raise HTTPException(403, 'Verify your email before starting a family.')
    db.query(models.User).filter_by(id=user.id).with_for_update().first()
    if fam.membership(db, user.id): raise HTTPException(409, "You're already in a family. Leave it first.")
    name = clean(data.name, 60)
    if not name: raise HTTPException(422, 'Give your family a name.')
    family = models.Family(name=name, owner_id=user.id); db.add(family); db.flush()
    db.add(models.FamilyMember(user_id=user.id, family_id=family.id, role='owner', joined_at=utcnow()))
    db.commit()
    return overview(user, db)


def rename(data: Naming, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user, adult=True)
    if family.owner_id != user.id: raise HTTPException(403, 'Only the person who runs the family can rename it.')
    name = clean(data.name, 60)
    if not name: raise HTTPException(422, 'Give your family a name.')
    family.name = name; db.commit()
    return overview(user, db)


def leave(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user, adult=True)
    fam.leave(db, user.id); db.commit()
    return {'left': True}


# ---- adults join by invite --------------------------------------------------------------------------------------------

def invite(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user, adult=True)
    limit(db, 'family-invite', str(user.id), 10, 3600)
    if db.query(models.FamilyMember).filter_by(family_id=family.id).count() >= fam.FAMILY_SIZE: raise HTTPException(409, 'Your family is full (5 people).')
    code = fam.new_code(10)
    db.add(models.FamilyInvite(family_id=family.id, created_by=user.id, code_hash=fam.digest(code), expires_at=utcnow() + timedelta(days=INVITE_DAYS)))
    db.commit()
    return {'code': code, 'path': f'/family/join?code={code}', 'expires_at': iso(utcnow() + timedelta(days=INVITE_DAYS))}


def find_invite(db, code):
    row = db.query(models.FamilyInvite).filter_by(code_hash=fam.digest((code or '').strip().upper())).first()
    if not row or row.used_at or row.expires_at <= utcnow(): raise HTTPException(404, 'This invite has expired or was already used. Ask for a new one.')
    return row


def preview(code: str, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    limit(db, 'family-preview', str(user.id), 30, 3600)
    row = find_invite(db, code); family = db.get(models.Family, row.family_id)
    size = db.query(models.FamilyMember).filter_by(family_id=family.id).count()
    return {'family': family.name, 'from': display_name(db, row.created_by), 'size': size, 'full': size >= fam.FAMILY_SIZE,
            'in_a_family': fam.membership(db, user.id) is not None}


class Joining(BaseModel):
    code: str = Field(min_length=4, max_length=20)


def join(data: Joining, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    require_flag(db)
    if user.is_minor: raise HTTPException(403, 'Ask a parent to do this.')
    limit(db, 'family-join', str(user.id), 10, 3600)
    db.query(models.User).filter_by(id=user.id).with_for_update().first()
    row = find_invite(db, data.code)
    if fam.membership(db, user.id): raise HTTPException(409, "You're already in a family. Leave it first.")
    family = db.query(models.Family).filter_by(id=row.family_id).with_for_update().first()
    if db.query(models.FamilyMember).filter_by(family_id=family.id).count() >= fam.FAMILY_SIZE: raise HTTPException(409, 'This family is full (5 people).')
    now = utcnow()
    db.add(models.FamilyMember(user_id=user.id, family_id=family.id, role='adult', joined_at=now))
    row.used_at, row.used_by, row.code_hash = now, user.id, None
    db.flush()
    for other in db.query(models.FamilyMember).filter(models.FamilyMember.family_id == family.id, models.FamilyMember.role != 'child', models.FamilyMember.user_id != user.id):
        notify(db, other.user_id, f'join:{user.id}')
    db.commit()
    return overview(user, db)


def remove(member_id: str, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """The owner takes an adult out; a child's parent (or the owner) removes a child profile, which closes it."""
    row, family = mine(db, user, adult=True)
    target = fam.membership(db, member_id)
    if not target or target.family_id != family.id or member_id == user.id: raise HTTPException(404, 'Not found')
    if target.role == 'child':
        if not fam.can_manage(db, user, member_id): raise HTTPException(403, "Only the child's parent can remove this profile.")
        fam.close_child(db, member_id)
    else:
        if family.owner_id != user.id: raise HTTPException(403, 'Only the person who runs the family can remove someone.')
        fam.leave(db, member_id)
    db.commit()
    return overview(user, db)


# ---- child profiles ---------------------------------------------------------------------------------------------------

class Child(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    birth_year: int
    consent: bool

    @field_validator('birth_year')
    @classmethod
    def young(cls, value):
        age = THIS_YEAR() - value
        if not 3 <= age <= 17: raise ValueError('Child profiles are for ages 3 to 17.')
        return value


def add_child(data: Child, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user, adult=True)
    if not data.consent: raise HTTPException(422, "Tick the box to confirm you're their parent or guardian.")
    db.query(models.Family).filter_by(id=family.id).with_for_update().first()
    if db.query(models.FamilyMember).filter_by(family_id=family.id).count() >= fam.FAMILY_SIZE: raise HTTPException(409, 'Your family is full (5 people).')
    name = clean(data.name, 40)
    if not name: raise HTTPException(422, 'Give your child a name.')
    child = fam.make_child(db, user, family, name, data.birth_year)
    db.commit()
    return {'id': child.id, **overview(user, db)}


def rename_child(child_id: str, data: Naming, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    mine(db, user, adult=True)
    if not fam.can_manage(db, user, child_id): raise HTTPException(404, 'Not found')
    profile = db.query(models.UserProfile).filter_by(user_id=child_id).first()
    profile.display_name = clean(data.name, 40) or profile.display_name; db.commit()
    return overview(user, db)


def tokens(user):
    return {'access_token': _create_access_token(user.id, user.hashed_password), 'refresh_token': _create_refresh_token(user.id, user.hashed_password),
            'token_type': 'bearer'}


def child_session(child_id: str, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Open a child's profile on the parent's own device (the browser keeps the parent's session to come back to)."""
    mine(db, user, adult=True)
    if not fam.can_manage(db, user, child_id): raise HTTPException(404, 'Not found')
    child = db.get(models.User, child_id)
    if not child or not child.is_active: raise HTTPException(404, 'Not found')
    return {**tokens(child), 'name': display_name(db, child_id)}


def child_code(child_id: str, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """A one-time code (10 minutes) the child types on their own device to open their profile there."""
    mine(db, user, adult=True)
    if not fam.can_manage(db, user, child_id): raise HTTPException(404, 'Not found')
    limit(db, 'family-code', str(user.id), 20, 3600)
    db.query(models.FamilyCode).filter(models.FamilyCode.child_id == child_id, models.FamilyCode.used_at.is_(None)).delete(synchronize_session=False)
    code = fam.new_code(6, '0123456789')
    expires = utcnow() + timedelta(minutes=CODE_MINUTES)
    db.add(models.FamilyCode(code_hash=fam.digest(f'{child_id}:{code}'), child_id=child_id, created_by=user.id, expires_at=expires))
    db.commit()
    return {'code': code, 'expires_at': iso(expires), 'name': display_name(db, child_id)}


class Redeem(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    code: str = Field(pattern=r'^\d{6}$')


def redeem(data: Redeem, request: Request, db: Session = Depends(get_db)):
    """On the child's device (no one signed in): their first name as the parent wrote it, and the code."""
    require_flag(db)
    from services.abuse_limits import consume
    consume(db, 'family-redeem', request.client.host or 'unknown', 10, 900)
    now, name = utcnow(), clean(data.name, 40).casefold()
    for code in db.query(models.FamilyCode).filter(models.FamilyCode.used_at.is_(None), models.FamilyCode.expires_at > now).all():
        if code.code_hash != fam.digest(f'{code.child_id}:{data.code}'): continue
        if display_name(db, code.child_id).casefold() != name: break
        child = db.get(models.User, code.child_id)
        if not child or not child.is_active: break
        code.used_at = now; db.commit()
        return {**tokens(child), 'name': display_name(db, child.id)}
    raise HTTPException(400, "That code didn't work. Ask your parent for a new one.")


# ---- what adults show each other --------------------------------------------------------------------------------------

def set_share(member_id: str, data: Share, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user, adult=True)
    other = fam.membership(db, member_id)
    if not other or other.family_id != family.id or other.role == 'child' or member_id == user.id: raise HTTPException(404, 'Not found')
    link = db.query(models.FamilyShare).filter_by(from_id=user.id, to_id=member_id).first()
    if not link: link = models.FamilyShare(family_id=family.id, from_id=user.id, to_id=member_id); db.add(link)
    link.share = data.model_dump(); db.commit()
    return overview(user, db)


# ---- the shopping list ------------------------------------------------------------------------------------------------

def item_json(db, item, names):
    who = lambda uid: names.setdefault(uid, display_name(db, uid)) if uid else None
    return {'id': item.id, 'name': item.name, 'amount': item.amount, 'checked': item.checked, 'added_by': who(item.added_by),
            'checked_by': who(item.checked_by) if item.checked else None, 'at': iso(item.updated_at)}


def list_items(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user)
    items = db.query(models.FamilyListItem).filter_by(family_id=family.id).order_by(models.FamilyListItem.checked, models.FamilyListItem.created_at.desc()).all()
    names = {}
    return {'items': [item_json(db, i, names) for i in items]}


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    amount: str = Field(default='', max_length=30)


def add_items(db, family, user, items):
    open_count = db.query(models.FamilyListItem).filter_by(family_id=family.id, checked=False).count()
    existing = {i.name.casefold(): i for i in db.query(models.FamilyListItem).filter_by(family_id=family.id, checked=False)}
    added = 0
    for entry in items:
        name, amount = clean(entry.name, 80), clean(entry.amount, 30)
        if not name: continue
        same = existing.get(name.casefold())
        if same:                                   # already on the list: keep one line, with the newer amount if given
            if amount: same.amount = amount
            continue
        if open_count + added >= MAX_LIST: raise HTTPException(409, 'The list is full. Tick off or clear some items first.')
        row = models.FamilyListItem(family_id=family.id, name=name, amount=amount, added_by=user.id); db.add(row); existing[name.casefold()] = row; added += 1
    return added


def add_item(data: Item, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user)
    add_items(db, family, user, [data]); db.commit()
    return list_items(user, db)


class Items(BaseModel):
    items: List[Item] = Field(min_length=1, max_length=60)


def add_many(data: Items, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user)
    added = add_items(db, family, user, data.items); db.commit()
    return {'added': added, **list_items(user, db)}


class ItemChange(BaseModel):
    checked: Optional[bool] = None
    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    amount: Optional[str] = Field(default=None, max_length=30)


def own_item(db, family, item_id):
    item = db.query(models.FamilyListItem).filter_by(id=item_id, family_id=family.id).first()
    if not item: raise HTTPException(404, 'Not found')
    return item


def change_item(item_id: str, data: ItemChange, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user)
    item = own_item(db, family, item_id)
    if data.checked is not None: item.checked, item.checked_by = data.checked, (user.id if data.checked else None)
    if data.name is not None: item.name = clean(data.name, 80) or item.name
    if data.amount is not None: item.amount = clean(data.amount, 30)
    db.commit()
    return list_items(user, db)


def delete_item(item_id: str, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user)
    item = own_item(db, family, item_id)
    if row.role == 'child' and item.added_by != user.id: raise HTTPException(403, 'Ask a parent to do this.')
    db.delete(item); db.commit()
    return list_items(user, db)


def clear_done(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user, adult=True)
    db.query(models.FamilyListItem).filter_by(family_id=family.id, checked=True).delete(synchronize_session=False); db.commit()
    return list_items(user, db)


# ---- the week of meals ------------------------------------------------------------------------------------------------

def monday(value):
    try: day = date.fromisoformat(value) if value else None
    except ValueError: raise HTTPException(422, 'Use a date like 2026-12-07.')
    day = day or utcnow().date()
    return day - timedelta(days=day.weekday())


def meal_json(db, meal, names):
    who = lambda uid: names.setdefault(uid, display_name(db, uid)) if uid else None
    return {'id': meal.id, 'day': meal.day, 'slot': meal.slot, 'title': meal.title, 'ingredients': meal.ingredients or [],
            'cook': {'id': meal.cook_id, 'name': who(meal.cook_id)} if meal.cook_id else None, 'added_by': who(meal.created_by)}


def week(start: Optional[str] = Query(None), user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user)
    first = monday(start); days = [(first + timedelta(days=i)).isoformat() for i in range(7)]
    meals = (db.query(models.FamilyMeal).filter(models.FamilyMeal.family_id == family.id, models.FamilyMeal.day >= days[0], models.FamilyMeal.day <= days[-1])
             .order_by(models.FamilyMeal.day, models.FamilyMeal.created_at).all())
    names = {}
    return {'start': days[0], 'days': days, 'slots': list(SLOTS), 'meals': [meal_json(db, m, names) for m in meals]}


class Ingredient(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    amount: str = Field(default='', max_length=30)


class Meal(BaseModel):
    day: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    slot: Literal['breakfast', 'lunch', 'dinner', 'snack']
    title: str = Field(min_length=1, max_length=80)
    ingredients: List[Ingredient] = Field(default_factory=list, max_length=25)
    cook_id: Optional[str] = Field(default=None, max_length=36)


def checked_meal(db, family, user, data):
    try: day = date.fromisoformat(data.day)
    except ValueError: raise HTTPException(422, 'Use a date like 2026-12-07.')
    if abs((day - utcnow().date()).days) > 400: raise HTTPException(422, 'Plan within a year from today.')
    if data.cook_id:
        cook = fam.membership(db, data.cook_id)
        if not cook or cook.family_id != family.id: raise HTTPException(422, 'Choose someone in your family to cook.')
    title = clean(data.title, 80)
    if not title: raise HTTPException(422, 'Name the dish.')
    return title, [{'name': clean(i.name, 80), 'amount': clean(i.amount, 30)} for i in data.ingredients if clean(i.name, 80)]


def add_meal(data: Meal, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user, adult=True)
    title, ingredients = checked_meal(db, family, user, data)
    if db.query(models.FamilyMeal).filter_by(family_id=family.id, day=data.day).count() >= MAX_MEALS_DAY: raise HTTPException(409, 'That day is full.')
    meal = models.FamilyMeal(family_id=family.id, day=data.day, slot=data.slot, title=title, ingredients=ingredients, cook_id=data.cook_id, created_by=user.id)
    db.add(meal); db.flush()
    if data.cook_id and data.cook_id != user.id: notify(db, data.cook_id, f'cook:{meal.id}')
    db.commit()
    return week(data.day, user, db)


def own_meal(db, family, meal_id):
    meal = db.query(models.FamilyMeal).filter_by(id=meal_id, family_id=family.id).first()
    if not meal: raise HTTPException(404, 'Not found')
    return meal


def change_meal(meal_id: str, data: Meal, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user, adult=True)
    meal = own_meal(db, family, meal_id)
    title, ingredients = checked_meal(db, family, user, data)
    newly = data.cook_id and data.cook_id != meal.cook_id and data.cook_id != user.id
    meal.day, meal.slot, meal.title, meal.ingredients, meal.cook_id = data.day, data.slot, title, ingredients, data.cook_id
    if newly: notify(db, data.cook_id, f'cook:{meal.id}:{data.cook_id}')
    db.commit()
    return week(data.day, user, db)


def delete_meal(meal_id: str, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user, adult=True)
    meal = own_meal(db, family, meal_id); day = meal.day
    db.delete(meal); db.commit()
    return week(day, user, db)


def meal_to_list(meal_id: str, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    row, family = mine(db, user, adult=True)
    meal = own_meal(db, family, meal_id)
    added = add_items(db, family, user, [Item(name=i['name'], amount=i.get('amount', '')) for i in meal.ingredients or [] if i.get('name')])
    db.commit()
    return {'added': added}
