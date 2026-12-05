"""Families (Phase 17): who is in whose family, the adult-only guard for child profiles, and what happens to a family
when someone closes their account.

A family has one owner and up to FAMILY_SIZE people. Adults join by invite; a parent makes child profiles (accounts with
no email or password of their own, `is_minor`), opens them on their own device or gives the child's device a one-time
code. Child profiles never see calorie numbers (existing minor rules), and the adult-only areas below refuse them.
"""
import hashlib
import secrets
import uuid

import models
from database import get_db
from flask_app.params import Depends, HTTPException, Request

FAMILY_SIZE = 5
CHILD_DOMAIN = 'children.trackcal.invalid'      # RFC 2606: never delivers, so a child profile never gets email


def utcnow():
    return models.utcnow()


def digest(code):
    return hashlib.sha256(code.encode()).hexdigest()


def new_code(length=8, alphabet='ABCDEFGHJKMNPQRSTUVWXYZ23456789'):
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def membership(db, user_id):
    return db.get(models.FamilyMember, str(user_id))


def member_ids(db, user_id):
    """Everyone in this person's family (including them), or [] if they have none."""
    mine = membership(db, user_id)
    if not mine: return []
    return [row[0] for row in db.query(models.FamilyMember.user_id).filter_by(family_id=mine.family_id)]


def is_child_profile(user):
    return bool(user.email and user.email.endswith('@' + CHILD_DOMAIN))


def make_child(db, parent, family, name, birth_year, now=None):
    """A child profile: a sign-in-less account under the parent, with the parent's consent recorded."""
    now = now or utcnow()
    child = models.User(id=str(uuid.uuid4()), email=f'{uuid.uuid4().hex}@{CHILD_DOMAIN}', email_verified=False, hashed_password=None,
                        is_minor=True, is_active=True)
    db.add(child); db.flush()
    db.add(models.UserProfile(user_id=child.id, display_name=name))
    db.add(models.UserSettings(user_id=child.id, show_calorie_counts=False))
    db.add(models.PersonalizationProfile(user_id=child.id, preferences={'age_group': 'under18'}, step=1))
    db.add(models.FamilyMember(user_id=child.id, family_id=family.id, role='child', managed_by=str(parent.id), birth_year=birth_year,
                               consent_at=now, joined_at=now))
    return child


def can_manage(db, adult, child_id):
    """The parent who made the child profile, or the family's owner."""
    row = membership(db, child_id); mine = membership(db, adult.id)
    if not row or row.role != 'child' or not mine or mine.family_id != row.family_id or mine.role == 'child': return None
    family = db.get(models.Family, row.family_id)
    return row if (row.managed_by == str(adult.id) or family.owner_id == str(adult.id)) else None


def close_child(db, child_id, now=None):
    """Close a child profile now (erased after the usual window) and take it out of the family."""
    child = db.get(models.User, child_id)
    if child and child.is_active:
        child.is_active, child.deleted_at = False, (now or utcnow()).replace(microsecond=0)
    db.query(models.FamilyMember).filter_by(user_id=child_id).delete(synchronize_session=False)
    db.query(models.FamilyCode).filter_by(child_id=child_id).delete(synchronize_session=False)


def leave(db, user_id, now=None):
    """Take someone out of their family. An owner leaving hands the family to the longest-standing adult; with no adult
    left, the children's profiles are closed and the family ends. A parent leaving takes their own child profiles along
    only when no other adult can look after them (then they are closed)."""
    mine = membership(db, user_id)
    if not mine: return
    family = db.get(models.Family, mine.family_id)
    adults = (db.query(models.FamilyMember).filter(models.FamilyMember.family_id == family.id, models.FamilyMember.role != 'child',
                                                   models.FamilyMember.user_id != str(user_id)).order_by(models.FamilyMember.joined_at).all())
    db.query(models.FamilyShare).filter((models.FamilyShare.from_id == str(user_id)) | (models.FamilyShare.to_id == str(user_id))).delete(synchronize_session=False)
    db.delete(mine); db.flush()
    if not adults:
        for child in db.query(models.FamilyMember).filter_by(family_id=family.id, role='child').all(): close_child(db, child.user_id, now)
        db.delete(family); db.flush()
        return
    heir = adults[0]
    if family.owner_id == str(user_id):
        family.owner_id = heir.user_id; heir.role = 'owner'
    db.query(models.FamilyMember).filter_by(family_id=family.id, managed_by=str(user_id)).update({'managed_by': family.owner_id}, synchronize_session=False)
    db.flush()


# ---- the adult-only guard -------------------------------------------------------------------------------------------

def adults_only(request: Request, db=Depends(get_db)):
    """Before every endpoint of an adult area (feed, communities, events, challenges, experts, coaching, coach clients):
    a child profile is refused. Requests without a valid session pass through to the endpoint's own sign-in check."""
    scheme, _, token = request.headers.get('Authorization', '').partition(' ')
    if scheme.lower() != 'bearer' or not token: return
    from routers.auth import _decode_token
    try: data = _decode_token(token)
    except Exception: return
    if data.user_id and db.query(models.User.is_minor).filter_by(id=data.user_id).scalar(): raise HTTPException(403, 'This part of TrackCal is for adults.')
