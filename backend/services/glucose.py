"""How meals move blood glucose (Phase 19): pure calculations, no database, so the benchmark can call them directly.

Readings come from Health Connect (a sensor or a meter), a LibreView or Dexcom export, or typed in. Meals come from the diary.
For each meal we take the glucose just before eating (the baseline), the highest value in the next 2.5 hours (the peak), the rise
between them, the time to the peak, and when it came back to within 10 mg/dL of where it started. A meal is "steady" when it rose
less than 30 mg/dL, "a spike" when it rose 50 or more or went above the top of the target range, and "moderate" in between.

Sources for the numbers (so they can be checked):
  - Target ranges: 70-180 mg/dL for people with diabetes (International Consensus on Time in Range, Battelino et al., Diabetes Care
    2019); 70-140 mg/dL without (a normal 2-hour value is under 140 in the oral glucose tolerance test, ADA Standards of Care).
  - Below 70 is low; below 54 is clinically significant (level 2) low (the same consensus).
  - Variability: coefficient of variation (SD / mean) of 36% or less is stable (Monnier et al., Diabetes Care 2017).
  - Meal rise bands of 30 and 50 mg/dL above the pre-meal value are the cut-offs most CGM coaching uses; they describe a meal and
    are not a diagnosis.
Nothing here diagnoses or advises on medicine doses."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import mean, median, pstdev

RANGES = {'standard': (70, 140), 'diabetes': (70, 180)}
LOW, VERY_LOW, VERY_HIGH = 70, 54, 250
STEADY, SPIKE = 30, 50                       # rise above the pre-meal value, mg/dL
UNLOGGED_RISE = 20                           # a rise with no meal to explain it (it may sit on the end of the last meal's fall)
BEFORE, AFTER, SETTLE = 30, 150, 10          # minutes looked at before and after a meal; "back to start" within 10 mg/dL
MIN = timedelta(minutes=1)


@dataclass(frozen=True)
class Reading:
    at: datetime          # UTC, naive
    mg_dl: float


@dataclass(frozen=True)
class Meal:
    id: str
    at: datetime          # UTC, naive
    name: str
    foods: tuple[str, ...]
    carbs: float | None = None


def clean(readings: list[Reading]) -> list[Reading]:
    """Sorted, with copies of the same reading from two sources (a sensor app also writing to Health Connect) merged:
    readings under 2 minutes apart are one reading."""
    out: list[Reading] = []
    for r in sorted(readings, key=lambda r: r.at):
        if out and r.at - out[-1].at < 2 * MIN: continue
        out.append(r)
    return out


def minutes(a: datetime, b: datetime) -> float: return (b - a).total_seconds() / 60


def is_sensor(readings: list[Reading]) -> bool:
    """A sensor (CGM) reads every 1-15 minutes; a meter a few times a day."""
    if len(readings) < 12: return False
    gaps = [minutes(a.at, b.at) for a, b in zip(readings, readings[1:])]
    return median(gaps) <= 20


def level(rise: float | None, peak: float, high: float) -> str:
    if (rise is not None and rise >= SPIKE) or peak > high: return 'spike'
    if rise is not None and rise >= STEADY: return 'moderate'
    return 'steady' if rise is not None else 'unknown'


def response(meal: Meal, readings: list[Reading], next_meal_at: datetime | None, high: float) -> dict:
    """What one meal did. `readings` sorted and cleaned. A meal followed by another within the window is measured only up to
    15 minutes after the next one starts (glucose takes about that long to begin rising), and marked as overlapping."""
    end = meal.at + timedelta(minutes=AFTER)
    overlap = next_meal_at is not None and next_meal_at < end
    if overlap: end = next_meal_at + timedelta(minutes=15)
    before = [r for r in readings if meal.at - timedelta(minutes=BEFORE) <= r.at <= meal.at + 5 * MIN]
    if not before:   # a meter reading up to an hour before still counts as the starting point
        before = [r for r in readings if meal.at - timedelta(minutes=60) <= r.at <= meal.at + 10 * MIN][-1:]
    after = [r for r in readings if meal.at + 10 * MIN < r.at <= end]
    base = round(median(r.mg_dl for r in before)) if before else None
    out = {'meal_id': meal.id, 'at': meal.at, 'name': meal.name, 'foods': list(meal.foods), 'carbs': meal.carbs, 'baseline': base,
           'peak': None, 'rise': None, 'peak_minutes': None, 'back_minutes': None, 'level': 'unknown', 'overlap': overlap,
           'readings': len(after), 'curve': [], 'sure': False}
    if not after: return out
    top = max(after, key=lambda r: r.mg_dl)
    out['peak'], out['peak_minutes'] = round(top.mg_dl), round(minutes(meal.at, top.at))
    out['curve'] = [[round(minutes(meal.at, r.at)), round(r.mg_dl)] for r in readings
                    if meal.at - timedelta(minutes=BEFORE) <= r.at <= meal.at + timedelta(minutes=180)]
    if base is None: return out
    out['rise'] = max(0, round(top.mg_dl - base))
    out['level'] = level(out['rise'], top.mg_dl, high)
    later = [r for r in readings if top.at < r.at <= meal.at + timedelta(minutes=240)]
    back = next((r for r in later if r.mg_dl <= base + SETTLE), None)
    out['back_minutes'] = round(minutes(meal.at, back.at)) if back else None
    # A sensor with only one or two readings after the meal (a gap) can miss the peak: say how sure the number is.
    out['sure'] = len(after) >= 4 or (len(after) >= 1 and not is_sensor(readings))
    return out


def smooth(readings: list[Reading]) -> list[Reading]:
    """The median of the readings within 15 minutes either side (3 readings on a 15-minute sensor, 7 on a 5-minute one), so one
    noisy reading doesn't start or end a rise."""
    out, lo, hi, n = [], 0, 0, len(readings)
    for r in readings:
        while readings[lo].at < r.at - 15 * MIN: lo += 1
        while hi < n and readings[hi].at <= r.at + 15 * MIN: hi += 1
        out.append(Reading(r.at, median(x.mg_dl for x in readings[lo:hi])))
    return out


def rises(readings: list[Reading], min_rise: float = STEADY) -> list[dict]:
    """Rises on a sensor trace: each from a low point to a top at least `min_rise` higher within 2 hours, with an estimate of
    when eating began: glucose passes a fifth of the way up about 10 minutes after the first bite."""
    s = smooth(readings)
    out, i, n = [], 0, len(s)
    while i < n:
        start = s[i]
        window = [(j, r) for j, r in enumerate(s[i + 1:], i + 1) if r.at - start.at <= timedelta(minutes=120)]
        if not window: break
        if min(r.mg_dl for _, r in window[:max(1, len(window) // 3)]) < start.mg_dl - 2:   # still going down
            i += 1; continue
        j, top = max(window, key=lambda x: x[1].mg_dl)
        while j + 1 < n and s[j + 1].mg_dl >= top.mg_dl:   # the window ended partway up: follow the climb to its real top
            j += 1; top = s[j]
        if top.mg_dl - start.mg_dl < min_rise: i += 1; continue
        # the low point right before the climb (the window may begin on a plateau)
        k = max(range(i, j), key=lambda x: (s[x].mg_dl <= start.mg_dl + 3, x))
        low = s[k]
        mark = low.mg_dl + 0.2 * (top.mg_dl - low.mg_dl)
        cross = low.at
        for a, b in zip(s[k:j], s[k + 1:j + 1]):
            if b.mg_dl >= mark:
                f = (mark - a.mg_dl) / (b.mg_dl - a.mg_dl) if b.mg_dl != a.mg_dl else 0
                cross = a.at + (b.at - a.at) * f; break
        found = {'start': low.at, 'ate': cross - timedelta(minutes=10), 'top': top.at, 'low': low.mg_dl, 'rise': top.mg_dl - low.mg_dl}
        if out and found['ate'] - out[-1]['ate'] <= 30 * MIN:   # the same meal seen twice: one rise, from the first low to the higher top
            first = out[-1]
            out[-1] = {**first, 'top': found['top'], 'rise': max(first['rise'], top.mg_dl - first['low'])}
        else:
            out.append(found)
        i = j + 1
        while i < n - 1 and s[i + 1].mg_dl <= s[i].mg_dl + 1: i += 1   # walk down from the top
    return out


def match(meals: list[Meal], found: list[dict]) -> dict[str, dict]:
    """Each rise goes to at most one meal: the logged meal whose time it fits best, eaten up to 2.5 hours before it was logged
    (people log afterwards) or 30 minutes after."""
    pairs = sorted(((abs(minutes(r['ate'], m.at)), m.id, k) for m in meals for k, r in enumerate(found)
                    if m.at - timedelta(minutes=150) <= r['ate'] <= m.at + timedelta(minutes=30)), key=lambda x: x[0])
    taken, used, out = set(), set(), {}
    for _d, mid, k in pairs:
        if mid in taken or k in used: continue
        out[mid] = found[k]; taken.add(mid); used.add(k)
    return out


def suggest_time(meal: Meal, rise: dict | None) -> datetime | None:
    """If the meal's rise says it was eaten 20 minutes or more before (or after) the logged time, suggest that time, rounded to
    5 minutes."""
    if not rise or abs(minutes(rise['ate'], meal.at)) < 20: return None
    t = rise['ate']
    t = t - timedelta(minutes=t.minute % 5, seconds=t.second, microseconds=t.microsecond)
    return t + timedelta(minutes=5) if rise['ate'] - t >= timedelta(minutes=2, seconds=30) else t


def unlogged(found: list[dict], matched: dict[str, dict]) -> list[dict]:
    """Rises no logged meal explains: perhaps a meal or drink that wasn't logged."""
    claimed = {id(r) for r in matched.values()}
    return [{'at': r['ate'], 'rise': round(r['rise'])} for r in found if id(r) not in claimed and r['rise'] >= UNLOGGED_RISE]


def food_key(name: str) -> str: return ' '.join(name.lower().split())[:80]


def foods(responses: list[dict]) -> dict:
    """Foods that go with bigger rises for this person. Each meal's rise is shared by every food in it, so a food is listed only
    when meals with it rose clearly more (15 mg/dL or more) than meals without it, over at least 2 meals."""
    usable = [r for r in responses if r['rise'] is not None and not r['overlap']]
    names: dict[str, str] = {}
    by: dict[str, list[float]] = {}
    for r in usable:
        for f in set(food_key(x) for x in r['foods'] if x.strip()):
            by.setdefault(f, []).append(r['rise']); names.setdefault(f, next(x for x in r['foods'] if food_key(x) == f))
    rows = []
    for f, rises in by.items():
        others = [r['rise'] for r in usable if f not in {food_key(x) for x in r['foods']}]
        rows.append({'food': names[f], 'meals': len(rises), 'rise': round(mean(rises)), 'without': round(mean(others)) if others else None,
                     'sure': len(rises) >= 3})
    spike = sorted((r for r in rows if r['meals'] >= 2 and r['rise'] >= 40 and (r['without'] is None or r['rise'] - r['without'] >= 15)),
                   key=lambda r: -r['rise'])
    steady = sorted((r for r in rows if r['meals'] >= 2 and r['rise'] < STEADY and (r['without'] is None or r['rise'] <= r['without'])),
                    key=lambda r: r['rise'])
    return {'spike': spike[:8], 'steady': steady[:8]}


def stats(readings: list[Reading], low: float, high: float) -> dict:
    """Time in range from sensor readings (evenly spaced, so a share of readings is a share of time); a meter's readings are
    counted but not turned into time, since a few readings a day don't say how the rest of the day went."""
    if not readings: return {'readings': 0}
    values = [r.mg_dl for r in readings]
    avg = mean(values)
    out = {'readings': len(values), 'average': round(avg), 'lowest': round(min(values)), 'highest': round(max(values)),
           'sensor': is_sensor(readings), 'lows': sum(v < LOW for v in values), 'very_lows': sum(v < VERY_LOW for v in values),
           'days': len({r.at.date() for r in readings})}
    if out['sensor']:
        n = len(values)
        out.update({'in_range': round(100 * sum(low <= v <= high for v in values) / n), 'below': round(100 * sum(v < low for v in values) / n),
                    'above': round(100 * sum(v > high for v in values) / n),
                    'variability': round(100 * pstdev(values) / avg) if avg else None})
    return out


def safety(readings: list[Reading]) -> str:
    """'urgent' with any reading under 54 in the last day, 'low' with readings under 70, 'high' with 250 or more, else 'ok'."""
    if not readings: return 'ok'
    last = readings[-1].at
    recent = [r for r in readings if last - r.at <= timedelta(days=1)]
    if any(r.mg_dl < VERY_LOW for r in recent): return 'urgent'
    if any(r.mg_dl < LOW for r in readings): return 'low'
    if sum(r.mg_dl >= VERY_HIGH for r in recent) >= 2: return 'high'
    return 'ok'


def analyse(readings: list[Reading], meals: list[Meal], kind: str = 'standard') -> dict:
    low, high = RANGES.get(kind, RANGES['standard'])
    readings = clean(readings)
    meals = sorted(meals, key=lambda m: m.at)
    sensor = is_sensor(readings)
    found = rises(readings, 15) if sensor else []   # small rises still time a meal; only 30+ are called unlogged
    matched = match(meals, found)
    responses = []
    for i, m in enumerate(meals):
        r = response(m, readings, meals[i + 1].at if i + 1 < len(meals) else None, high)
        r['suggest'] = suggest_time(m, matched.get(m.id)) if sensor else None
        responses.append(r)
    return {'range': {'kind': kind, 'low': low, 'high': high}, 'stats': stats(readings, low, high), 'safety': safety(readings),
            'meals': responses, 'foods': foods(responses), 'unlogged': unlogged(found, matched) if sensor else []}
