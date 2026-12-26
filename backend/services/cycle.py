"""Cycle tracking (Phase 21): periods, symptoms and mood; the next period, the fertile window and the phase of the cycle;
pregnancy, postpartum and perimenopause modes; sharing a little with a partner; and a privacy mode.

Privacy:
- Everything a person logs (flow, symptoms, mood, tests, notes) and their settings (mode, due date, contraception...) is
  sealed with AES-GCM under a key for that person alone, derived (HKDF-SHA256) from CYCLE_DATA_KEY (or, if that is not
  set, from APP_SECRET_KEY). The database shows only which dates have an entry. Losing the key loses the data: back the
  key up with the other secrets.
- A PIN (4 to 8 digits, PBKDF2-SHA256) locks the cycle pages: the data is only returned with an unlock token that lasts
  15 minutes. Five wrong PINs in a row lock it until the account password is given again.
- `hidden` keeps the pages off Today, the menus and search.
- Not shared with coaches, families or the AI chat. A partner sees only what was chosen (next period, fertile days,
  phase, mood today), never symptoms or notes. Children cannot use fertility, pregnancy or partner sharing.

Predictions (see docs/CYCLE-ACCURACY.md):
- A period starts on a day with bleeding (light or more) after at least 10 days without; spotting alone never starts one.
- The next start = the last start + the predicted length: half the median of the last six cycles plus half the mean of
  the last three, after setting aside cycles that look like a missed log (about twice the usual length) or are under 15
  or over 90 days. With no full cycle yet, the typical length the person gave (28 if none).
- Regular means the last cycles vary by 3 days or less (standard deviation); the range shown is then ±2 days, otherwise
  ± the variation (at most ±7).
- Ovulation is estimated 14 days before the next start, or the person's own luteal length when positive ovulation (LH)
  tests were logged in at least two cycles. Fertile days: five days before ovulation to one day after. Not shown with
  hormonal contraception (there is no ovulation to predict), and never presented as contraception.
- A late period (no bleeding logged by the end of the expected range) keeps the cycle open: the phase stays luteal and no
  new ovulation or fertile window is predicted until the next period is logged, since that cycle has not begun. The next
  start rolls forward so the calendar still shows when to expect it.

Nothing here diagnoses. Notices ask the person to see a doctor for: cycles repeatedly under 21 or over 35 days, no period
for 90 days (when not pregnant), very heavy bleeding several days running, bleeding after 12 months without periods, and
pregnancy warning signs. The web app words every code (lib/cycle.ts)."""

import base64
import hashlib
import hmac
import json
import os
import secrets
import statistics
import time
from dataclasses import dataclass
from datetime import date, timedelta

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

import models
from flask_app.params import HTTPException
from services.i18n import msg

MODES = ('cycle', 'pregnancy', 'postpartum', 'perimenopause')
CONTRACEPTION = ('none', 'hormonal', 'iud_copper', 'barrier', 'other')
FLOWS = ('none', 'spotting', 'light', 'medium', 'heavy')
BLEEDING = ('light', 'medium', 'heavy')
SYMPTOMS = ('cramps', 'headache', 'bloating', 'tender_breasts', 'acne', 'back_pain', 'tiredness', 'cravings', 'nausea',
            'trouble_sleeping', 'hot_flush', 'night_sweats', 'dizziness', 'constipation', 'diarrhoea', 'swelling')
MOODS = ('calm', 'happy', 'energetic', 'irritable', 'anxious', 'low', 'sensitive', 'unfocused')
SHOWS = ('period', 'fertile', 'phase', 'mood')
LUTEAL, MIN_GAP, PIN_MINUTES, PIN_TRIES, CODE_DAYS = 14, 10, 15, 5, 7
DEFAULTS = {'mode': 'cycle', 'cycle_length': 28, 'period_length': 5, 'contraception': 'none', 'due_date': None,
            'birth_date': None, 'breastfeeding': False, 'goal': 'track'}   # goal: track | conceive | avoid (avoid: never a method)


# ── Sealing ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def _master() -> bytes:
    raw = os.getenv('CYCLE_DATA_KEY') or ('cycle:' + os.getenv('APP_SECRET_KEY', 'dev-secret-change-me'))
    return hashlib.sha256(raw.encode()).digest()


def _key(user_id: str) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=b'trackcal-cycle-v1', info=user_id.encode()).derive(_master())


def seal(user_id: str, value) -> str:
    nonce = secrets.token_bytes(12)
    data = AESGCM(_key(user_id)).encrypt(nonce, json.dumps(value, separators=(',', ':')).encode(), user_id.encode())
    return 'v1.' + base64.b64encode(nonce + data).decode()


def unseal(user_id: str, sealed: str):
    raw = base64.b64decode(sealed.split('.', 1)[1])
    return json.loads(AESGCM(_key(user_id)).decrypt(raw[:12], raw[12:], user_id.encode()))   # raises if tampered or moved


# ── PIN and unlock tokens ───────────────────────────────────────────────────────────────────────────────────────────

def hash_pin(pin: str) -> str:
    salt, rounds = secrets.token_hex(16), 200_000
    return f'pbkdf2_sha256${rounds}${salt}${hashlib.pbkdf2_hmac("sha256", pin.encode(), salt.encode(), rounds).hex()}'


def check_pin(pin: str, stored: str) -> bool:
    _, rounds, salt, digest = stored.split('$')
    return hmac.compare_digest(hashlib.pbkdf2_hmac('sha256', pin.encode(), salt.encode(), int(rounds)).hex(), digest)


def unlock_token(user_id: str, pin_hash: str, now: float | None = None) -> str:
    """Bound to the person and to this PIN (changing the PIN ends every token), valid for 15 minutes."""
    until = int((now or time.time()) + PIN_MINUTES * 60)
    mac = hmac.new(_master(), f'{user_id}|{until}|{pin_hash}'.encode(), hashlib.sha256).hexdigest()[:40]
    return f'{until}.{mac}'


def token_ok(user_id: str, pin_hash: str, token: str | None, now: float | None = None) -> bool:
    try:
        until, mac = (token or '').split('.')
        if int(until) < (now or time.time()): return False
        good = hmac.new(_master(), f'{user_id}|{until}|{pin_hash}'.encode(), hashlib.sha256).hexdigest()[:40]
        return hmac.compare_digest(mac, good)
    except ValueError:
        return False


# ── Reading and writing ─────────────────────────────────────────────────────────────────────────────────────────────

def settings(db, user) -> dict | None:
    row = db.get(models.CycleProfile, user.id)
    return {**DEFAULTS, **unseal(user.id, row.sealed)} if row else None


def save_settings(db, user, changes: dict) -> dict:
    row = db.get(models.CycleProfile, user.id)
    current = {**DEFAULTS, **(unseal(user.id, row.sealed) if row else {})}
    current.update({k: v for k, v in changes.items() if k in DEFAULTS})
    if user.is_minor: current.update(mode='cycle', goal='track')   # fertility and pregnancy modes are for adults
    if current['mode'] not in MODES or current['contraception'] not in CONTRACEPTION or current['goal'] not in ('track', 'conceive', 'avoid'):
        raise HTTPException(422, msg('Choose one of the options.'))
    if not 15 <= int(current['cycle_length']) <= 90 or not 1 <= int(current['period_length']) <= 14:
        raise HTTPException(422, msg('A cycle is 15 to 90 days and a period 1 to 14 days.'))
    if row: row.sealed = seal(user.id, current)
    else: db.add(models.CycleProfile(user_id=user.id, sealed=seal(user.id, current)))
    db.commit()
    return current


def days(db, user, since: date | None = None) -> dict[date, dict]:
    q = db.query(models.CycleDay).filter(models.CycleDay.user_id == user.id)
    if since: q = q.filter(models.CycleDay.day >= since)
    return {r.day: unseal(user.id, r.sealed) for r in q.order_by(models.CycleDay.day).all()}


def clean_entry(entry: dict) -> dict:
    flow = entry.get('flow') or 'none'
    if flow not in FLOWS: raise HTTPException(422, msg('Choose one of the options.'))
    out = {'flow': flow, 'symptoms': [s for s in dict.fromkeys(entry.get('symptoms') or []) if s in SYMPTOMS],
           'moods': [m for m in dict.fromkeys(entry.get('moods') or []) if m in MOODS],
           'lh': entry.get('lh') if entry.get('lh') in ('positive', 'negative') else None,
           'pregnancy_test': entry.get('pregnancy_test') if entry.get('pregnancy_test') in ('positive', 'negative') else None,
           'temperature': None, 'note': (entry.get('note') or '').strip()[:500] or None}
    t = entry.get('temperature')
    if t is not None:
        t = float(t)
        if not 35.0 <= t <= 38.5: raise HTTPException(422, msg('A resting temperature is between 35.0 and 38.5 °C.'))
        out['temperature'] = round(t, 2)
    return out


def empty(entry: dict) -> bool:
    return entry['flow'] == 'none' and not entry['symptoms'] and not entry['moods'] and not entry['lh'] \
        and not entry['pregnancy_test'] and entry['temperature'] is None and not entry['note']


def log_day(db, user, day: date, entry: dict, today: date):
    if day > today: raise HTTPException(422, msg('That day has not happened yet.'))
    if day < today - timedelta(days=730): raise HTTPException(422, msg('Only the last two years can be changed.'))
    entry = clean_entry(entry)
    if user.is_minor: entry.update(lh=None, pregnancy_test=None)
    row = db.query(models.CycleDay).filter_by(user_id=user.id, day=day).first()
    if empty(entry):
        if row: db.delete(row)
    elif row: row.sealed = seal(user.id, entry)
    else: db.add(models.CycleDay(user_id=user.id, day=day, sealed=seal(user.id, entry)))
    db.commit()
    return None if empty(entry) else entry


# ── Cycles and predictions ──────────────────────────────────────────────────────────────────────────────────────────

def period_starts(logged: dict[date, dict]) -> list[date]:
    """Days that begin a period: bleeding after at least MIN_GAP days without bleeding."""
    starts, last = [], None
    for d in sorted(k for k, v in logged.items() if v.get('flow') in BLEEDING):
        if last is None or (d - last).days > MIN_GAP: starts.append(d)
        last = d
    return starts


def period_lengths(logged: dict[date, dict], starts: list[date]) -> list[int]:
    out = []
    for s in starts:
        n, d = 0, s
        while n < 15 and (logged.get(d, {}).get('flow') in BLEEDING + ('spotting',) or logged.get(d + timedelta(days=1), {}).get('flow') in BLEEDING):
            n, d = n + 1, d + timedelta(days=1)
        out.append(max(1, n))
    return out


def usable(lengths: list[int], typical: int = 28) -> list[float]:
    """Cycle lengths ready for averaging. A cycle about twice the usual length is almost always a period that was not
    logged: it counts as two cycles of half the length. Lengths under 15 or (otherwise) over 90 days are set aside."""
    ok = [n for n in lengths if 15 <= n <= 180]
    if not ok: return []
    single = [n for n in ok if n <= 90]
    ref = statistics.median(single) if len(single) >= 3 else min(single + [typical]) if single else typical
    out = []
    for n in ok:
        r = n / ref
        if 1.7 <= r <= 2.3: out += [n / 2, n / 2]
        elif n <= 90 and (r < 1.6 or len(single) < 3): out.append(n)
    return out


@dataclass
class Forecast:
    next_start: date | None
    spread: int                 # ± days
    length: float               # predicted cycle length
    regular: bool | None        # None until there are three usable cycles
    variation: float | None
    cycles: int                 # usable full cycles
    ovulation: date | None
    fertile: tuple[date, date] | None
    luteal: int
    luteal_learned: bool
    late: bool = False          # the expected range has passed with no period logged


def forecast(starts: list[date], typical: int, today: date, logged: dict[date, dict] | None = None, fertile: bool = True) -> Forecast:
    lengths = usable([(b - a).days for a, b in zip(starts, starts[1:])], typical)
    recent = lengths[-6:]
    if not recent: length = float(typical)
    elif len(recent) < 3: length = statistics.mean(recent + [typical]) if len(recent) == 1 else statistics.mean(recent)
    else: length = 0.5 * statistics.median(recent) + 0.5 * statistics.mean(recent[-3:])
    variation = statistics.pstdev(recent) if len(recent) >= 3 else None
    regular = None if variation is None else variation <= 3
    spread = 2 if regular in (None, True) else min(7, max(3, round(variation)))
    nxt, late = None, False
    if starts:
        nxt = starts[-1] + timedelta(days=round(length))
        while nxt + timedelta(days=spread) < today: nxt, late = nxt + timedelta(days=round(length)), True   # a late period rolls forward
    luteal, learned = LUTEAL, False
    if logged and starts:
        seen = []
        for a, b in zip(starts, starts[1:]):
            lh = [d for d in sorted(logged) if a <= d < b and logged[d].get('lh') == 'positive']
            if lh and 8 <= (b - lh[0]).days - 1 <= 18: seen.append((b - lh[0]).days - 1)
        if len(seen) >= 2: luteal, learned = round(statistics.median(seen)), True
    ov = nxt - timedelta(days=luteal) if nxt and fertile and not late else None   # late: the next cycle has not begun
    if ov and starts and ov <= starts[-1]: ov = None
    return Forecast(nxt, spread, round(length, 1), regular, None if variation is None else round(variation, 1), len(lengths),
                    ov, (ov - timedelta(days=5), ov + timedelta(days=1)) if ov else None, luteal, learned, late)


def phase_of(today: date, starts: list[date], f: Forecast, logged: dict) -> tuple[str | None, int | None]:
    """menstrual | follicular | fertile | luteal, and the day of the cycle (1 = the first day of the last period)."""
    if not starts or today < starts[-1]: return None, None
    day = (today - starts[-1]).days + 1
    lengths = period_lengths(logged, starts[-1:])
    if day <= lengths[0] or logged.get(today, {}).get('flow') in BLEEDING: return 'menstrual', day
    if f.late: return 'luteal', day   # still waiting for the period that ends this cycle
    if f.fertile and f.fertile[0] <= today <= f.fertile[1]: return 'fertile', day
    if f.ovulation and today > f.ovulation: return 'luteal', day
    if f.next_start and today >= f.next_start - timedelta(days=f.luteal): return 'luteal', day
    return 'follicular', day


# ── Modes ───────────────────────────────────────────────────────────────────────────────────────────────────────────

def pregnancy(s: dict, starts: list[date], today: date) -> dict | None:
    due = date.fromisoformat(s['due_date']) if s.get('due_date') else (starts[-1] + timedelta(days=280) if starts else None)
    if not due: return None
    days_in = 280 - (due - today).days
    week, day = divmod(max(0, days_in), 7)
    return {'due_date': due.isoformat(), 'week': week, 'day': day, 'trimester': 1 if week < 14 else 2 if week < 28 else 3,
            'days_left': (due - today).days, 'from_period': not s.get('due_date')}


def postpartum(s: dict, today: date) -> dict | None:
    if not s.get('birth_date'): return None
    born = date.fromisoformat(s['birth_date'])
    weeks = max(0, (today - born).days) // 7
    return {'birth_date': born.isoformat(), 'weeks': weeks, 'stage': 'early' if weeks < 6 else 'recovering' if weeks < 12 else 'later',
            'breastfeeding': bool(s.get('breastfeeding'))}


def perimenopause(starts: list[date], logged: dict, today: date) -> dict:
    lengths = [(b - a).days for a, b in zip(starts, starts[1:])]
    changes = sum(1 for a, b in zip(lengths, lengths[1:]) if abs(a - b) >= 7)
    since = (today - starts[-1]).days if starts else None
    recent = {d: v for d, v in logged.items() if d > today - timedelta(days=30)}
    count = lambda s: sum(1 for v in recent.values() if s in v.get('symptoms', []))
    return {'days_since_period': since, 'big_changes': changes, 'hot_flushes_30d': count('hot_flush'),
            'night_sweats_30d': count('night_sweats'), 'poor_sleep_30d': count('trouble_sleeping'),
            'stage': 'after' if since is not None and since >= 365 else 'late' if since is not None and since >= 60 else 'early' if changes else 'unclear'}


def notices(s: dict, starts: list[date], logged: dict, today: date, f: Forecast) -> list[str]:
    out = []
    mode = s['mode']
    recent = [(b - a).days for a, b in zip(starts, starts[1:])][-4:]
    if mode == 'cycle' and len(recent) >= 3 and sum(n < 21 for n in recent) >= 2: out.append('short_cycles')
    if mode == 'cycle' and len(recent) >= 3 and sum(35 < n <= 90 for n in recent) >= 2: out.append('long_cycles')
    if mode == 'cycle' and starts and (today - starts[-1]).days >= 90 and s['contraception'] != 'hormonal': out.append('no_period_90')
    heavy_run, run = 0, 0
    for d in sorted(k for k in logged if k > today - timedelta(days=45)):
        run = run + 1 if logged[d].get('flow') == 'heavy' else 0
        heavy_run = max(heavy_run, run)
    if heavy_run >= 4 or (starts and any(n >= 8 for n in period_lengths(logged, starts[-3:]))): out.append('heavy_or_long')
    if mode == 'perimenopause' and starts and len(starts) >= 2 and (starts[-1] - starts[-2]).days >= 365: out.append('bleeding_after_menopause')
    if mode == 'pregnancy': out.append('pregnancy_signs')
    if mode == 'pregnancy' and any(logged.get(today - timedelta(days=i), {}).get('flow') in BLEEDING for i in range(3)): out.append('bleeding_in_pregnancy')
    if mode == 'postpartum': out.append('postpartum_signs')
    if mode == 'cycle' and logged and any(v.get('pregnancy_test') == 'positive' for d, v in logged.items() if d > today - timedelta(days=14)):
        out.append('positive_test')
    return out


# ── The page ────────────────────────────────────────────────────────────────────────────────────────────────────────

def overview(db, user, today: date) -> dict:
    s = settings(db, user)
    if s is None: return {'set_up': False, 'adult': not user.is_minor}
    logged = days(db, user, today - timedelta(days=730))
    starts = period_starts(logged)
    fertile_ok = s['mode'] == 'cycle' and s['contraception'] != 'hormonal' and not user.is_minor
    f = forecast(starts, int(s['cycle_length']), today, logged, fertile_ok)
    phase, cycle_day = phase_of(today, starts, f, logged) if s['mode'] in ('cycle', 'perimenopause') else (None, None)
    lengths = [(b - a).days for a, b in zip(starts, starts[1:])]
    periods = period_lengths(logged, starts)
    history = [{'start': a.isoformat(), 'length': (starts[i + 1] - a).days if i + 1 < len(starts) else None, 'period': periods[i]}
               for i, a in enumerate(starts)][-12:]
    upcoming = []
    if f.next_start and s['mode'] in ('cycle', 'perimenopause'):
        for k in range(3):
            st = f.next_start + timedelta(days=round(f.length) * k)
            ov = st - timedelta(days=f.luteal) if fertile_ok and not (f.late and k == 0) else None   # late: that cycle hasn't begun
            upcoming.append({'start': st.isoformat(), 'ovulation': ov.isoformat() if ov else None,
                             'fertile': [(ov - timedelta(days=5)).isoformat(), (ov + timedelta(days=1)).isoformat()] if ov else None})
    count = {}
    for v in logged.values():
        for x in v.get('symptoms', []): count[x] = count.get(x, 0) + 1
    return {
        'set_up': True, 'adult': not user.is_minor, 'settings': s, 'today': today.isoformat(),
        'phase': phase, 'cycle_day': cycle_day,
        'forecast': {'next_start': f.next_start.isoformat() if f.next_start else None, 'spread': f.spread, 'length': f.length,
                     'regular': f.regular, 'variation': f.variation, 'cycles': f.cycles, 'luteal': f.luteal, 'luteal_learned': f.luteal_learned,
                     'ovulation': f.ovulation.isoformat() if f.ovulation else None,
                     'fertile': [f.fertile[0].isoformat(), f.fertile[1].isoformat()] if f.fertile else None,
                     'late_by': (today - (starts[-1] + timedelta(days=round(f.length)))).days if starts and s['mode'] == 'cycle'
                                and today > starts[-1] + timedelta(days=round(f.length) + f.spread) else 0},
        'upcoming': upcoming, 'history': history,
        'averages': {'cycle': round(statistics.mean(usable(lengths)), 1) if usable(lengths) else None,
                     'period': round(statistics.mean(periods), 1) if periods else None},
        'days': {d.isoformat(): v for d, v in logged.items() if d >= today - timedelta(days=200)},
        'top_symptoms': sorted(count, key=lambda k: -count[k])[:5],
        'pregnancy': pregnancy(s, starts, today) if s['mode'] == 'pregnancy' else None,
        'postpartum': postpartum(s, today) if s['mode'] == 'postpartum' else None,
        'perimenopause': perimenopause(starts, logged, today) if s['mode'] == 'perimenopause' else None,
        'notices': notices(s, starts, logged, today, f),
    }


def partner_view(owner_view: dict, shows: list[str], today_entry: dict | None) -> dict:
    """What a partner sees: only the chosen parts, never symptoms, notes, tests or the mode's details."""
    out = {}
    if 'period' in shows: out['next_start'], out['spread'] = owner_view['forecast']['next_start'], owner_view['forecast']['spread']
    if 'fertile' in shows: out['fertile'] = owner_view['forecast']['fertile']
    if 'phase' in shows: out['phase'], out['cycle_day'] = owner_view['phase'], owner_view['cycle_day']
    if 'mood' in shows: out['moods'] = (today_entry or {}).get('moods', [])
    return out


def export(db, user) -> dict:
    """For the data export: everything, unsealed (the person's own copy)."""
    row = db.get(models.CycleProfile, user.id)
    return {'settings': unseal(user.id, row.sealed) if row else None, 'pin_set': bool(row and row.pin_hash), 'hidden': bool(row and row.hidden),
            'days': {d.isoformat(): v for d, v in days(db, user).items()},
            'shares': [{'id': s.id, 'shows': s.shows, 'accepted_at': s.accepted_at.isoformat() if s.accepted_at else None}
                       for s in db.query(models.CycleShare).filter_by(owner_id=user.id)]}


def code_digest(code: str) -> str:
    return hashlib.sha256(code.strip().upper().encode()).hexdigest()


def new_code() -> str:
    alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    return 'CY-' + ''.join(secrets.choice(alphabet) for _ in range(4)) + '-' + ''.join(secrets.choice(alphabet) for _ in range(4))
