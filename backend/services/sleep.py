"""Phase 8: sleep score, readiness and the morning sleep report. Pure functions over what the person logged (bed and wake
time, night awakenings, how rested, resting heart rate on waking) plus training load and muscle recovery.

Sleep score, out of 100, in the spirit of Fitbit's and Oura's (their exact formulas are not public):
  duration 50: full marks for 7-9 hours (8-10 for under-18s: AASM / National Sleep Foundation), falling to 0 at 4 hours,
               and gently down above the range;
  restfulness 30: night awakenings and how rested you felt;
  consistency 20: bedtime within 30 minutes of your usual one (the median of the last 7 nights) scores full marks.
  A part with nothing logged is left out and the rest are scaled to 100.

Readiness, out of 100: sleep 40, resting heart rate 25, training load 20, body 15. After a poor night (sleep under 60) it is
  held to the sleep score plus 15: a broken 5-hour night isn't a day for a personal best, however fresh the muscles are. A resting heart rate 7 or more beats above
  normal holds it to 55 (go easy).
  Heart: today's resting heart rate against your normal (median of the last 14 mornings, at least 3). A rise of 5 or more
         beats a minute often comes with illness, stress, alcohol or not having recovered (e.g. Buchheit, Front Physiol 2014).
  Load: the acute:chronic ratio from services/training_load.py; 0.8-1.3 is steady, above 1.5 injury risk rises (Gabbett 2016).
  Body: the recovery map's average for recently trained muscles (lib/muscle-recovery.ts) and how sore and energetic you feel.
These are estimates to guide the day, not a medical measurement."""
from __future__ import annotations

from statistics import median

from services.i18n import msg

WEIGHTS = {'sleep': 40, 'heart': 25, 'load': 20, 'body': 15}
GOOD_NIGHT = 70            # a sleep score from here earns XP and grows your character
POOR_NIGHT = 60            # below this, readiness is held to the sleep score plus 15
HEART_WARNING = 7          # beats above your normal at which readiness is held to 55 (go easy)


def _minutes(clock: str) -> int:
    h, m = clock.split(':')
    return int(h) * 60 + int(m)


def duration(bed: str, wake: str) -> float:
    """Hours between going to sleep and waking, across midnight."""
    return round(((_minutes(wake) - _minutes(bed)) % 1440) / 60, 2)


def _evening(clock: str) -> int:
    """Minutes since 18:00, so 23:30 and 00:30 are an hour apart, not 23."""
    return (_minutes(clock) - 18 * 60) % 1440


def sleep_score(night: dict, past_bedtimes: list[str], minor: bool = False) -> dict | None:
    """night: {'sleep_hours', 'awakenings', 'sleep_quality' ('poor'|'ok'|'good'), 'bed_time'}; past_bedtimes: the 7 nights before."""
    hours = night.get('sleep_hours')
    if not hours:
        return None
    low, high = (8, 10) if minor else (7, 9)
    if hours < low: dur = 50 * max(0.0, hours - 4) / (low - 4)
    elif hours <= high: dur = 50.0
    else: dur = max(35.0, 50 - 5 * (hours - high))
    parts = {'duration': (dur, 50)}
    subs = []
    if night.get('awakenings') is not None: subs.append({0: 1, 1: .8, 2: .6, 3: .4}.get(night['awakenings'], .2))
    if night.get('sleep_quality'): subs.append({'good': 1, 'ok': .65, 'poor': .25}[night['sleep_quality']])
    if subs: parts['restfulness'] = (30 * sum(subs) / len(subs), 30)
    past = [b for b in past_bedtimes if b]
    shift = None
    if night.get('bed_time') and len(past) >= 3:
        shift = round(abs(_evening(night['bed_time']) - median(_evening(b) for b in past)))
        parts['consistency'] = (20.0 if shift <= 30 else 4.0 if shift >= 120 else 20 - 16 * (shift - 30) / 90, 20)
    score = round(100 * sum(p for p, _ in parts.values()) / sum(m for _, m in parts.values()))
    return {'score': score, 'hours': hours, 'bedtime_shift_min': shift, 'target': [low, high],
            'parts': {k: {'points': round(p), 'max': m, 'percent': round(100 * p / m)} for k, (p, m) in parts.items()}}


def sleep_label(score: int) -> str:
    return msg('Excellent') if score >= 85 else msg('Good') if score >= 70 else msg('Fair') if score >= 50 else msg('Poor')


def heart_part(today: int | None, previous: list[int]) -> dict | None:
    """Today's resting heart rate against your normal: 100 at or below it, about 8 points less for each beat above."""
    known = [p for p in previous if p]
    if not today or len(known) < 3:
        return None
    normal = round(median(known))
    diff = today - normal
    return {'today': today, 'normal': normal, 'diff': diff, 'score': 100 if diff <= 0 else max(5, round(100 - 8 * diff))}


def load_part(ratio: float | None) -> int | None:
    if ratio is None: return None
    if ratio < .8: return 90                       # lighter than usual: fresh, if a little detrained
    if ratio <= 1.3: return 100
    if ratio <= 1.5: return round(100 - 40 * (ratio - 1.3) / .2)
    return max(20, round(60 - 100 * (ratio - 1.5)))


def body_part(muscles: int | None, sore: str | None, energy: str | None) -> int | None:
    """The recovery map's average, capped by how sore and how tired you say you are."""
    if muscles is None and not sore and not energy: return None
    score = 100 if muscles is None else muscles
    if sore: score = min(score, {'no': 100, 'bit': 70, 'very': 35}[sore])
    if energy: score = min(score, {'great': 100, 'ok': 85, 'low': 55}[energy])
    return round(score)


READY = [(80, msg('Ready to push'), msg('A good day for a hard workout or a personal best.')),
         (60, msg('Steady'), msg('Train as planned, at a moderate effort.')),
         (40, msg('Go easy'), msg('Pick an easy session today: a walk, yoga or mobility.')),
         (0, msg('Rest and recover'), msg('Rest today: a gentle walk, some stretching and an early night.'))]


def readiness(sleep: dict | None, heart: dict | None, load: int | None, body: int | None) -> dict | None:
    """Readiness out of 100 from whichever parts are known; needs last night's sleep or this morning's heart rate."""
    if not sleep and not heart:
        return None
    parts = {k: v for k, v in {'sleep': sleep and sleep['score'], 'heart': heart and heart['score'], 'load': load, 'body': body}.items() if v is not None}
    score = round(sum(WEIGHTS[k] * v for k, v in parts.items()) / sum(WEIGHTS[k] for k in parts))
    if sleep and sleep['score'] < POOR_NIGHT:
        score = min(score, sleep['score'] + 15)    # a poor night limits the day, however fresh the rest looks
    if heart and heart['diff'] >= HEART_WARNING:
        score = min(score, 55)                     # a clearly raised resting heart rate: go easy, whatever else says
    _, label, advice = next(r for r in READY if score >= r[0])
    return {'score': score, 'label': label, 'advice': advice, 'parts': parts, 'missing': [k for k in WEIGHTS if k not in parts]}


HEART_HIGH = msg('Your resting heart rate is {diff} beats above your normal. Illness, stress, alcohol or a hard session can do this, so take it easy.')
SHORT_NIGHT = msg('A short night. Try going to bed {minutes} minutes earlier tonight.')

TIPS = {'duration': msg('Aim for 7 to 9 hours: going to bed 30 minutes earlier is the easiest way to get there.'),
        'restfulness': msg('Woken in the night? Keep the room dark and cool, and avoid tea, coffee and heavy meals late in the day.'),
        'consistency': msg('Your bedtime moved a lot from your usual one. A regular bedtime is the easiest sleep win.'),
        'none': msg('A great night. Keep the same routine tonight.')}


def report(sleep: dict | None, week_hours: list[float]) -> dict | None:
    """The morning report: last night's score, how it compares with your week, and one tip for the weakest part."""
    if not sleep:
        return None
    weakest = min(sleep['parts'].items(), key=lambda kv: kv[1]['percent'])
    tip = weakest[0] if weakest[1]['percent'] < 80 else 'none'
    avg = round(sum(week_hours) / len(week_hours), 1) if week_hours else None
    return {'score': sleep['score'], 'label': sleep_label(sleep['score']), 'hours': sleep['hours'], 'week_avg_hours': avg,
            'vs_week_min': round((sleep['hours'] - avg) * 60) if avg is not None else None, 'tip_key': tip, 'tip': TIPS[tip],
            'short_by_min': max(0, round((sleep['target'][0] - sleep['hours']) * 60))}
