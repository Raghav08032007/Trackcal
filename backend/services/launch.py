"""Launch (Phase 20): asking for a rating at a good moment, beta tester applications, grouped error reports, and the live
half of the public accuracy page.

Ratings: we ask only someone who has really used TrackCal (account at least 7 days old, meals logged on 3 or more days),
never a child profile, never twice within 120 days of an answer, and not again for 30 days after "Not now". Any answer on Android
is offered the store page (no gating on the stars); notes go only to the team. Nobody is rewarded for a rating.

Error reports: one row per distinct error (a fingerprint of where, kind and the message with numbers taken out), counted
as it repeats. Messages are scrubbed of emails, long digit runs and token-like strings, and no user id, request body or
address is stored, so this holds no personal data.
"""
import hashlib
import re
import threading
import time
from datetime import timedelta

from sqlalchemy import func

import models
from flask_app.params import HTTPException
from services import invites
from services.i18n import msg
from timeutil import utcnow

ASK_AFTER_DAYS, MEAL_DAYS, ANSWER_PAUSE, LATER_PAUSE = 7, 3, 120, 30
BETA_TARGET = 50
INTERESTS = ('food', 'camera', 'workouts', 'yoga', 'sleep', 'glucose', 'lab', 'family', 'coach', 'languages')
PHONES = ('android', 'iphone', 'both', 'none')


# ── Ratings ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def should_ask(db, user) -> bool:
    now = utcnow()
    if user.is_minor or not user.created_at or user.created_at > now - timedelta(days=ASK_AFTER_DAYS): return False
    mine = db.query(models.AppRating.id).filter(models.AppRating.user_id == user.id)
    if mine.filter(models.AppRating.stars.isnot(None), models.AppRating.created_at > now - timedelta(days=ANSWER_PAUSE)).first(): return False
    if mine.filter(models.AppRating.stars.is_(None), models.AppRating.created_at > now - timedelta(days=LATER_PAUSE)).first(): return False
    days = (db.query(func.count(func.distinct(func.date(models.MealLog.logged_at))))
            .filter(models.MealLog.user_id == user.id, models.MealLog.is_deleted == False).scalar() or 0)  # noqa: E712
    return days >= MEAL_DAYS


def rate(db, user, stars, comment, platform):
    if user.is_minor: raise HTTPException(403, msg('Child profiles are not asked for ratings.'))
    if stars is not None and not 1 <= stars <= 5: raise HTTPException(422, msg('Choose 1 to 5 stars.'))
    row = models.AppRating(user_id=user.id, stars=stars, comment=(comment or '').strip()[:1000] or None, platform=platform)
    db.add(row); db.commit()
    # Every answer on Android is offered the Play Store page, whatever the stars: sending only happy people there is "review
    # gating", which Google Play's rules forbid, and it would make the public rating dishonest.
    return {'id': row.id, 'stars': row.stars, 'store': bool(stars and platform == 'android')}


def ratings_summary(db, days=90):
    since = utcnow() - timedelta(days=days)
    rows = db.query(models.AppRating).filter(models.AppRating.created_at >= since, models.AppRating.stars.isnot(None)).all()
    later = db.query(func.count(models.AppRating.id)).filter(models.AppRating.created_at >= since, models.AppRating.stars.is_(None)).scalar()
    spread = {s: sum(1 for r in rows if r.stars == s) for s in range(1, 6)}
    notes = sorted((r for r in rows if r.comment), key=lambda r: r.created_at, reverse=True)[:30]
    return {'days': days, 'count': len(rows), 'later': later, 'average': round(sum(r.stars for r in rows) / len(rows), 2) if rows else None,
            'spread': spread, 'notes': [{'stars': r.stars, 'comment': r.comment, 'platform': r.platform, 'at': r.created_at.isoformat() + 'Z'} for r in notes]}


# ── Beta testers ────────────────────────────────────────────────────────────────────────────────────────────────────

def apply(db, data):
    email = data['email'].strip().lower()
    if data['phone'] not in PHONES: raise HTTPException(422, msg('Choose the phone you use.'))
    interests = [i for i in data.get('interests') or [] if i in INTERESTS][:len(INTERESTS)]
    if db.query(models.User.id).filter(models.User.email == email).first():
        return {'status': 'has_account'}
    row = db.query(models.BetaApplication).filter_by(email=email).first()
    if row: return {'status': row.status if row.status != 'declined' else 'waiting'}   # never says someone was declined
    db.add(models.BetaApplication(email=email, name=data['name'].strip()[:80], country=data['country'].upper()[:2], phone=data['phone'],
                                  interests=interests, language=(data.get('language') or 'en')[:8], note=(data.get('note') or '').strip()[:500] or None))
    db.commit()
    return {'status': 'waiting'}


def beta_view(db):
    rows = db.query(models.BetaApplication).order_by(models.BetaApplication.created_at.desc()).limit(300).all()
    hashes = [r.invite_hash for r in rows if r.invite_hash]
    used = {c.code_hash for c in db.query(models.InviteCode).filter(models.InviteCode.code_hash.in_(hashes), models.InviteCode.uses > 0)} if hashes else set()
    joined = len(used)
    return {'target': BETA_TARGET, 'waiting': sum(r.status == 'waiting' for r in rows), 'invited': sum(r.status == 'invited' for r in rows), 'joined': joined,
            'applications': [{'id': r.id, 'name': r.name, 'email': r.email, 'country': r.country, 'phone': r.phone, 'interests': r.interests,
                              'language': r.language, 'note': r.note, 'status': r.status, 'joined': r.invite_hash in used,
                              'at': r.created_at.isoformat() + 'Z'} for r in rows],
            'by_phone': {p: sum(r.phone == p for r in rows) for p in PHONES}}


def decide(db, application_id, approve):
    row = db.get(models.BetaApplication, application_id)
    if not row: raise HTTPException(404, msg('Application not found.'))
    if row.status == 'invited': raise HTTPException(409, msg('This person was already invited.'))
    row.decided_at = utcnow()
    if not approve:
        row.status = 'declined'; db.commit(); return {'status': 'declined'}
    code = invites.create(db, f'beta: {row.name}'[:80], max_uses=1, days=30)
    row.status, row.invite_hash = 'invited', invites.digest(code); db.commit()
    return {'status': 'invited', 'code': code, 'emailed': send_invite(row, code)}


def send_invite(row, code) -> bool:
    """Email the code when mail is set up; otherwise the admin copies it from the screen."""
    from email.message import EmailMessage
    from services import account_mail
    try: base = account_mail.configuration()
    except RuntimeError: return False
    message = EmailMessage(); message['To'] = row.email; message['Subject'] = 'Your TrackCal beta invite'
    message.set_content(f'Hello {row.name},\n\nThank you for helping test TrackCal. Your invite code is {code} (one person, 30 days).\n'
                        f'Sign up here: {base}/signup?invite={code}\n\nTell us anything that feels wrong from Me -> Help. The TrackCal team')
    try: account_mail.send(message); return True
    except Exception: return False


# ── Error reports ───────────────────────────────────────────────────────────────────────────────────────────────────

_EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+')
_TOKEN = re.compile(r'\b[A-Za-z0-9_-]{24,}\b')
_DIGITS = re.compile(r'\d{5,}')
_UUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', re.I)
_QUERY = re.compile(r'\?[^\s)]*')


def scrub(text, limit):
    text = _EMAIL.sub('[email]', str(text or ''))
    text = _UUID.sub('[id]', text); text = _QUERY.sub('', text); text = _TOKEN.sub('[token]', text); text = _DIGITS.sub('[n]', text)
    return text.strip()[:limit]


def record_error(db, source, kind, message, where, stack=None, release=None):
    kind, message, where = scrub(kind, 80) or 'Error', scrub(message, 300) or '(no message)', scrub(where, 200) or '/'
    stack = scrub(stack, 4000) or None
    shape = re.sub(r'\d+', '#', message)
    fingerprint = hashlib.sha256(f'{source}|{kind}|{where}|{shape}'.encode()).hexdigest()
    row = db.get(models.ErrorReport, fingerprint)
    if row:
        row.count += 1; row.last_seen = utcnow(); row.resolved = False
        if release: row.release = release[:40]
    else:
        db.add(models.ErrorReport(fingerprint=fingerprint, source=source, kind=kind, message=message, where=where, stack=stack, release=(release or '')[:40] or None))
    db.commit()
    return fingerprint


def errors_view(db, days=14):
    since = utcnow() - timedelta(days=days)
    rows = (db.query(models.ErrorReport).filter(models.ErrorReport.last_seen >= since)
            .order_by(models.ErrorReport.resolved, models.ErrorReport.count.desc()).limit(100).all())
    return {'days': days, 'open': sum(not r.resolved for r in rows), 'errors': [
        {'id': r.fingerprint, 'source': r.source, 'kind': r.kind, 'message': r.message, 'where': r.where, 'stack': r.stack, 'release': r.release,
         'count': r.count, 'first_seen': r.first_seen.isoformat() + 'Z', 'last_seen': r.last_seen.isoformat() + 'Z', 'resolved': r.resolved} for r in rows]}


def resolve_error(db, fingerprint):
    row = db.get(models.ErrorReport, fingerprint)
    if not row: raise HTTPException(404, msg('Error report not found.'))
    row.resolved = True; db.commit()
    return {'id': fingerprint, 'resolved': True}


# ── The live half of the public accuracy page ───────────────────────────────────────────────────────────────────────

# The public page needs no sign-in, and building it reads every completed workout and barcode lookup of the last 90 days, so one
# copy per process is reused for 10 minutes; requests arriving together wait for a single build instead of each running it.
PUBLIC_ACCURACY_TTL = 600
_public_accuracy = {"at": None, "value": None}
_public_accuracy_lock = threading.Lock()


def public_accuracy(db):
    """From real use in the last 90 days: shares only, and only once an area has enough samples (no counts per person)."""
    with _public_accuracy_lock:
        at = _public_accuracy["at"]
        if at is None or time.monotonic() - at >= PUBLIC_ACCURACY_TTL:
            _public_accuracy["value"] = _build_public_accuracy(db)
            _public_accuracy["at"] = time.monotonic()
        return _public_accuracy["value"]


def _build_public_accuracy(db):
    from services import accuracy
    report = accuracy.report(db, 90)
    out = {'days': 90, 'min_samples': report['min_samples'], 'areas': []}
    for area in report['areas']:
        enough = area['status'] != 'not_enough_data'
        row = {'area': area['area'], 'enough': enough, 'samples': area.get('samples', area.get('sets', area.get('lookups', 0)))}
        if enough:
            row.update({k: area[k] for k in ('kept_unchanged', 'within_target', 'median_abs_error_pct', 'within_one_rep', 'found') if area.get(k) is not None})
        out['areas'].append(row)
    return out


def health(db):
    """For the launch room: is everything that a launch needs in place? Each check is pass / warn / block."""
    import os
    from pathlib import Path
    from services.feature_flags import is_enabled
    checks = []
    def add(key, status, value=None): checks.append({'key': key, 'status': status, 'value': value})   # the page words each check
    folder = Path(os.getenv('BACKUP_DIR', './runtime/backups'))
    newest = max((p.stat().st_mtime for p in folder.glob('*.sql.gz')), default=None) if folder.is_dir() else None
    import time
    age_h = (time.time() - newest) / 3600 if newest else None
    add('backup', 'pass' if age_h is not None and age_h <= 26 else 'block', round(age_h) if age_h is not None else None)   # hours since
    drill = folder / 'last-restore-check.json'
    drill_days = (time.time() - drill.stat().st_mtime) / 86400 if drill.is_file() else None
    add('restore_drill', 'pass' if drill_days is not None and drill_days < 31 else 'warn', round(drill_days) if drill_days is not None else None)
    open_errors = db.query(func.count(models.ErrorReport.fingerprint)).filter(models.ErrorReport.resolved == False, models.ErrorReport.last_seen >= utcnow() - timedelta(days=1)).scalar()  # noqa: E712
    add('errors_last_day', 'pass' if not open_errors else 'warn', open_errors)
    beta_on = is_enabled(db, 'closed_beta')
    add('closed_beta', 'pass' if beta_on else 'warn', beta_on)
    https = os.getenv('PUBLIC_APP_URL', '').startswith('https://')
    add('https_origin', 'pass' if https else 'block', https)
    mail = bool(os.getenv('SMTP_HOST') and os.getenv('SMTP_FROM'))
    add('mail', 'pass' if mail else 'block', mail)
    joined = beta_view(db)['joined']
    add('beta_testers', 'pass' if joined >= BETA_TARGET else 'warn', joined)
    return {'checks': checks, 'ready': all(c['status'] != 'block' for c in checks)}
