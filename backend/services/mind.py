"""Calm mind (Phase 22): mood check-ins and their trend, finished sessions, and the multi-day courses' progress.

A check-in is a mood from 1 (very low) to 5 (great), up to 3 feelings and an optional short note. It is sealed with a key
for each person (AES-GCM, as cycle data: services/cycle.py), so the database alone shows only which days have one.

The trend is worked out from the check-ins, in plain numbers a person can check against their own diary:
  - the average of the last 7 days next to the 7 before;
  - the direction over the last 14 days: a least-squares line through the check-ins; a rise or fall of half a point or
    more across the window is "better" or "lower", anything less is "steady". It needs 4 check-ins, spread over at least
    5 days, so one good morning is not a trend;
  - the best day of the week, once each weekday has 2 check-ins;
  - how mood goes with sleep (the hours logged on the Sleep page for the same day), once there are 3 days of each kind;
  - the feelings named most often.
A low stretch (7-day average 2 or under, from at least 4 check-ins) shows a gentle notice with helplines. It is never a
diagnosis.
"""
from __future__ import annotations

import base64
import json
import re
import secrets
from datetime import date, timedelta

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

import models
from services.cycle import _master
from services.i18n import msg

MOODS = (1, 2, 3, 4, 5)
FEELINGS = ('calm', 'grateful', 'happy', 'hopeful', 'energetic', 'tired', 'stressed', 'anxious', 'sad', 'angry', 'lonely', 'overwhelmed')
KINDS = ('course', 'story', 'sleep', 'focus', 'breathe')
# The multi-day courses and their number of days (the scripts live in the web app, lib/mind-content.ts).
COURSES = {'calm-basics': 5, 'sleep-better': 5, 'stress-less': 3}
STORIES = ('lighthouse', 'night-train', 'tea-garden')
SOUNDS = ('rain', 'ocean', 'wind', 'stream', 'fire', 'fan', 'brown', 'pink', 'white')
ITEM = re.compile(r'^(course:[a-z-]{3,20}:\d{1,2}|story:[a-z-]{3,20}|(?:sleep|focus):[a-z]{3,8}(?:\+[a-z]{3,8}){0,2}|breathe:[a-z-]{3,20})$')
TREND_DAYS, HISTORY_DAYS, STEP = 14, 90, 0.5
LOW_NOTICE = msg('Your mood has been low for a while. That is worth talking about: with someone you trust, a doctor, or a helpline. You don’t have to wait until it gets worse.')


# ── Sealing (a key for each person, separate from the cycle key) ──────────────────────────────────────────────────────

def _key(user_id: str) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=b'trackcal-mind-v1', info=user_id.encode()).derive(_master())


def seal(user_id: str, value) -> str:
    nonce = secrets.token_bytes(12)
    data = AESGCM(_key(user_id)).encrypt(nonce, json.dumps(value, separators=(',', ':')).encode(), user_id.encode())
    return 'v1.' + base64.b64encode(nonce + data).decode()


def unseal(user_id: str, sealed: str):
    raw = base64.b64decode(sealed.split('.', 1)[1])
    return json.loads(AESGCM(_key(user_id)).decrypt(raw[:12], raw[12:], user_id.encode()))


# ── Check-ins ───────────────────────────────────────────────────────────────────────────────────────────────────────

def clean(mood: int, feelings, note) -> dict:
    """A check-in as it is sealed. Unknown feelings are dropped; at most 3 are kept, in the order given."""
    if mood not in MOODS: raise ValueError(msg('Choose how you feel, from 1 to 5.'))
    kept = []
    for f in feelings or []:
        if f in FEELINGS and f not in kept: kept.append(f)
    note = (note or '').strip()[:300]
    return {'mood': mood, 'feelings': kept[:3], **({'note': note} if note else {})}


def checkins(db, user, since: date | None = None) -> dict[date, dict]:
    q = db.query(models.MoodCheckin).filter_by(user_id=user.id)
    if since: q = q.filter(models.MoodCheckin.day >= since)
    out = {}
    for row in q.order_by(models.MoodCheckin.day):
        try: out[row.day] = unseal(user.id, row.sealed)
        except Exception: continue   # a row sealed with another key (e.g. a key change) is skipped, not shown wrong
    return out


# ── The trend ───────────────────────────────────────────────────────────────────────────────────────────────────────

def _mean(values):
    return round(sum(values) / len(values), 2) if values else None


def direction(points: list[tuple[int, float]]) -> str | None:
    """'up', 'down' or 'steady' from (day number, mood) points, or None when there are too few to say."""
    if len(points) < 4 or max(x for x, _ in points) - min(x for x, _ in points) < 4: return None
    n = len(points); mx = sum(x for x, _ in points) / n; my = sum(y for _, y in points) / n
    sxx = sum((x - mx) ** 2 for x, _ in points)
    slope = sum((x - mx) * (y - my) for x, y in points) / sxx
    change = slope * (max(x for x, _ in points) - min(x for x, _ in points))
    return 'up' if change >= STEP else 'down' if change <= -STEP else 'steady'


def trend(series: dict[date, dict], today: date, sleep: dict[date, float] | None = None) -> dict:
    """Everything the page shows about the trend; pure, so tests and the benchmark use it directly."""
    mood = {d: v['mood'] for d, v in series.items() if d <= today}
    last7 = [m for d, m in mood.items() if today - timedelta(days=6) <= d]
    prev7 = [m for d, m in mood.items() if today - timedelta(days=13) <= d < today - timedelta(days=6)]
    window = [((d - today).days, m) for d, m in mood.items() if today - timedelta(days=TREND_DAYS - 1) <= d]
    weekdays: dict[int, list[int]] = {}
    for d, m in mood.items():
        if today - d < timedelta(days=HISTORY_DAYS): weekdays.setdefault(d.weekday(), []).append(m)
    by_weekday = {k: _mean(v) for k, v in weekdays.items() if len(v) >= 2}
    best = max(by_weekday, key=by_weekday.get) if len(by_weekday) == 7 and len(set(by_weekday.values())) > 1 else None
    feelings: dict[str, int] = {}
    for d, v in series.items():
        if today - d < timedelta(days=30):
            for f in v.get('feelings', []): feelings[f] = feelings.get(f, 0) + 1
    sleep_link = None
    if sleep:
        good = [m for d, m in mood.items() if sleep.get(d) is not None and sleep[d] >= 7]
        short = [m for d, m in mood.items() if sleep.get(d) is not None and sleep[d] < 6]
        if len(good) >= 3 and len(short) >= 3:
            sleep_link = {'rested': _mean(good), 'short': _mean(short), 'difference': round(_mean(good) - _mean(short), 1)}
    streak, d = 0, today if today in mood else today - timedelta(days=1)
    while d in mood: streak += 1; d -= timedelta(days=1)
    avg7 = _mean(last7)
    return {'average_7': avg7, 'average_prev_7': _mean(prev7), 'count_7': len(last7), 'direction': direction(window),
            'best_weekday': best, 'by_weekday': by_weekday, 'feelings': sorted(feelings, key=lambda f: (-feelings[f], FEELINGS.index(f)))[:3],
            'sleep': sleep_link, 'streak': streak, 'low': bool(avg7 is not None and avg7 <= 2 and len(last7) >= 4)}


# ── Sessions and courses ────────────────────────────────────────────────────────────────────────────────────────────

def valid_item(kind: str, item: str) -> bool:
    if kind not in KINDS or not ITEM.match(item or '') or not item.startswith(kind + ':'): return False
    parts = item.split(':')
    if kind == 'course': return parts[1] in COURSES and 1 <= int(parts[2]) <= COURSES[parts[1]]
    if kind == 'story': return parts[1] in STORIES
    if kind in ('sleep', 'focus'): return all(s in SOUNDS for s in parts[1].split('+'))
    return True


def course_progress(sessions) -> dict[str, list[int]]:
    """Days finished in each course; a day counts once however often it is repeated."""
    out = {c: set() for c in COURSES}
    for s in sessions:
        if s.kind == 'course':
            _, course, day = s.item.split(':')
            if course in out: out[course].add(int(day))
    return {c: sorted(v) for c, v in out.items()}


def minutes_by_kind(sessions, since: date) -> dict[str, int]:
    out = {k: 0 for k in KINDS}
    for s in sessions:
        if s.day >= since: out[s.kind] = out.get(s.kind, 0) + s.minutes
    return out


def export(db, user) -> dict:
    return {'checkins': {d.isoformat(): v for d, v in checkins(db, user).items()},
            'sessions': [{'kind': s.kind, 'item': s.item, 'minutes': s.minutes, 'day': s.day.isoformat()}
                         for s in db.query(models.MindSession).filter_by(user_id=user.id).order_by(models.MindSession.created_at)]}
