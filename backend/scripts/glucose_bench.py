"""How well TrackCal finds which foods spike someone (Phase 19).

A simulated person wears a sensor for 14 days and eats 3-4 Indian meals a day whose true glucose response is known (how much it
rises and when it peaks), on a baseline that drifts through the day, with sensor noise. 40% of meals are logged late (the time
the person logged them, 20-75 minutes after eating), and a few snacks are not logged at all. We then check what services/glucose.py
reports against the truth:

  - each meal's rise within 15 mg/dL of the true rise, and its band (steady / moderate / spike) the same as the true band
    (after the person accepts the suggested eating time for late-logged meals, as the app asks them to);
  - late-logged meals: a suggested time within 15 minutes of when they really ate;
  - unlogged snacks found;
  - the "foods that spike you" list against the list the true rises give;
  - the same trace written as a LibreView export (day-first dates, mmol/L) and a Dexcom Clarity export, read back exactly.

Run for FreeStyle Libre (a reading every 15 minutes) and Dexcom (every 5 minutes), 5 seeds each.

  python scripts/glucose_bench.py            [--seeds 5] [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services import cgm_import, glucose  # noqa: E402

# (foods, true rise above the pre-meal value in mg/dL, minutes to peak) for this simulated person
MEALS = {
    'breakfast': [(('Poha', 'Chai'), 58, 45), (('Idli', 'Sambar'), 46, 40), (('Oats', 'Milk'), 26, 50), (('Eggs', 'Toast'), 20, 40),
                  (('Upma',), 50, 45), (('Paneer paratha', 'Curd'), 36, 55)],
    'lunch': [(('White rice', 'Dal', 'Sabzi'), 64, 45), (('Roti', 'Dal', 'Sabzi'), 32, 50), (('Brown rice', 'Rajma'), 40, 55),
              (('Salad', 'Grilled chicken'), 10, 40), (('Biryani', 'Raita'), 72, 50), (('Millet khichdi', 'Curd'), 28, 55)],
    'snack': [(('Banana',), 34, 35), (('Almonds',), 4, 40), (('Samosa', 'Chai'), 44, 40), (('Apple', 'Peanut butter'), 16, 40)],
    'dinner': [(('Roti', 'Paneer sabzi'), 30, 50), (('White rice', 'Fish curry'), 58, 45), (('Dosa', 'Chutney'), 52, 40),
               (('Dal', 'Roti', 'Salad'), 24, 50)],
}
WHEN = {'breakfast': (7 * 60 + 30, 9 * 60), 'lunch': (12 * 60 + 45, 13 * 60 + 45), 'snack': (16 * 60 + 40, 17 * 60 + 20), 'dinner': (20 * 60, 21 * 60)}
UNLOGGED = (('Biscuits', 'Chai'), 42, 35)


def curve(t: float, peak: float) -> float:
    """1 at the peak, 0 before eating; back to about a sixth of the peak at three times the peak time."""
    if t <= 0: return 0.0
    x = t / peak
    return x * x * math.exp(2 * (1 - x))


def simulate(seed: int, every: int, days: int = 14):
    rng = random.Random(seed)
    start = datetime(2026, 11, 20)
    eaten = []           # (true time, logged time, foods, true rise, peak minutes, logged?)
    for d in range(days):
        day = start + timedelta(days=d)
        for slot in ('breakfast', 'lunch', 'snack', 'dinner'):
            if slot == 'snack' and rng.random() < 0.4: continue
            foods, rise, peak = rng.choice(MEALS[slot])
            lo, hi = WHEN[slot]
            at = day + timedelta(minutes=rng.randint(lo, hi))
            late = rng.random() < 0.4
            logged = at + timedelta(minutes=rng.randint(20, 75)) if late else at
            eaten.append((at, logged, foods, rise * rng.uniform(0.9, 1.1), peak + rng.randint(-5, 5), True))
        if d % 4 == 2:   # a snack that is never logged
            at = day + timedelta(minutes=rng.randint(10 * 60 + 15, 11 * 60))
            eaten.append((at, at, UNLOGGED[0], UNLOGGED[1], UNLOGGED[2], False))
    base = {d: rng.uniform(84, 94) for d in range(days)}
    readings, t = [], start + timedelta(minutes=rng.randint(0, every - 1))
    end = start + timedelta(days=days)
    while t < end:
        d = (t - start).days
        hour = t.hour + t.minute / 60
        value = base[d] + 4 * math.sin(2 * math.pi * hour / 24) + (7 if 4.5 <= hour <= 7 else 0)   # daily drift, dawn rise
        for at, _log, _f, rise, peak, _l in eaten:
            value += rise * curve((t - at).total_seconds() / 60, peak)
        readings.append(glucose.Reading(t, round(value + rng.gauss(0, 4), 1)))
        t += timedelta(minutes=every)
    return eaten, readings


def true_level(rise, base_value, high=140):
    return glucose.level(rise, base_value + rise, high)


def run(seed: int, every: int):
    eaten, readings = simulate(seed, every)
    logged = [e for e in eaten if e[5]]
    meals = [glucose.Meal(id=str(i), at=e[1], name=', '.join(e[2]), foods=e[2]) for i, e in enumerate(logged)]
    first = glucose.analyse(readings, meals)
    # The person accepts each suggested time, as the app asks; then the meals are measured again.
    fixed = []
    for m, r in zip(meals, first['meals']):
        if r['suggest'] is not None: fixed.append(glucose.Meal(m.id, r['suggest'], m.name, m.foods))
        else: fixed.append(m)
    second = glucose.analyse(readings, fixed)
    by_id = {r['meal_id']: r for r in second['meals']}
    res = {'meals': 0, 'rise_ok': 0, 'band_ok': 0, 'clear': 0, 'clear_ok': 0, 'late': 0, 'late_found': 0, 'late_close': 0, 'on_time_moved': 0, 'on_time': 0, 'misses': []}
    for i, (e, m, r1) in enumerate(zip(logged, meals, first['meals'])):
        at, log, foods, rise, _peak, _ = e
        r = by_id[m.id]
        if r['overlap'] or r['rise'] is None: continue
        res['meals'] += 1
        start_value = next(x.mg_dl for x in readings if x.at >= at)   # roughly the true pre-meal level
        ok_rise = abs(r['rise'] - rise) <= 15
        ok_band = r['level'] == true_level(rise, start_value)
        res['rise_ok'] += ok_rise; res['band_ok'] += ok_band
        clear = min(abs(rise - 30), abs(rise - 50), abs(start_value + rise - 140)) > 5   # not within noise of a cut-off
        res['clear'] += clear; res['clear_ok'] += clear and ok_band
        if not (ok_rise and ok_band): res['misses'].append({'meal': ', '.join(foods), 'true_rise': round(rise), 'read_rise': r['rise'], 'band': r['level'],
                                                            'true_band': true_level(rise, start_value)})
        if log != at and rise >= 20:   # a meal that barely moves glucose leaves nothing to time it by
            res['late'] += 1
            if r1['suggest'] is not None:
                res['late_found'] += 1
                res['late_close'] += abs((r1['suggest'] - at).total_seconds()) <= 15 * 60
        elif log == at:
            res['on_time'] += 1; res['on_time_moved'] += r1['suggest'] is not None
    snacks = [e[0] for e in eaten if not e[5]]
    found = [u['at'] for u in second['unlogged']]
    res['unlogged'] = len(snacks)
    res['unlogged_found'] = sum(any(abs((f - s).total_seconds()) <= 30 * 60 for f in found) for s in snacks)
    res['unlogged_false'] = sum(not any(abs((f - s).total_seconds()) <= 30 * 60 for s in snacks) for f in found)
    # Foods: what the true rises say, with the same rule
    truth = glucose.foods([{'rise': e[3], 'overlap': False, 'foods': list(e[2])} for e in logged])
    want = {x['food'] for x in truth['spike']}
    got = {x['food'] for x in second['foods']['spike']}
    res['spike_true'], res['spike_found'], res['spike_wrong'] = len(want), len(want & got), len(got - want)
    res['steady_wrong'] = len({x['food'] for x in second['foods']['steady']} & want)
    return res, readings


def libreview_csv(readings, mmol=False):
    unit = 'mmol/L' if mmol else 'mg/dL'
    lines = ['Glucose Data,Generated on,21-12-2026 10:00 AM UTC,Generated by,SAMPLE PATIENT',
             f'Device,Serial Number,Device Timestamp,Record Type,Historic Glucose {unit},Scan Glucose {unit},Non-numeric Rapid-Acting Insulin,Rapid-Acting Insulin (units),Notes']
    for r in readings:
        v = f'{r.mg_dl / cgm_import.MMOL:.1f}' if mmol else f'{round(r.mg_dl)}'
        lines.append(f'FreeStyle LibreLink,SAMPLE-0001,{r.at:%d-%m-%Y %H:%M},0,{v},,,,')
    return '\n'.join(lines) + '\n'


def dexcom_csv(readings):
    head = ('Index,Timestamp (YYYY-MM-DDThh:mm:ss),Event Type,Event Subtype,Patient Info,Device Info,Source Device ID,Glucose Value (mg/dL),'
            'Insulin Value (u),Carb Value (grams),Duration (hh:mm:ss),Glucose Rate of Change (mg/dL/min),Transmitter Time (Long Integer),Transmitter ID')
    lines = [head, '1,,FirstName,,SAMPLE,,,,,,,,,', '2,,LastName,,PATIENT,,,,,,,,,', '3,,Device,,,Dexcom G7,,,,,,,,']
    for i, r in enumerate(readings):
        v = 'Low' if r.mg_dl < 40 else 'High' if r.mg_dl > 400 else str(round(r.mg_dl))
        lines.append(f'{i + 4},{r.at:%Y-%m-%dT%H:%M:%S},EGV,,,,Android G7,{v},,,,0.1,{1000 + i},SAMPLE')
    return '\n'.join(lines) + '\n'


def files_check(readings, out: Path | None):
    checks = {}
    for name, text, tol in (('libreview mg/dL', libreview_csv(readings), 0.5), ('libreview mmol/L', libreview_csv(readings, True), 1.0),
                            ('dexcom', dexcom_csv(readings), 0.5)):
        got = cgm_import.read(text)
        pairs = list(zip(got['readings'], readings))
        ok = len(got['readings']) == len(readings) and all(a[0] == b.at.replace(second=0) and abs(a[1] - b.mg_dl) <= tol for a, b in pairs)
        checks[name] = {'read': len(got['readings']), 'expected': len(readings), 'source': got['source'], 'unit': got['unit'], 'exact': ok}
        if out: (out / f"{name.replace(' ', '-').replace('/', '')}.csv").write_text(text, encoding='utf-8')
    return checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seeds', type=int, default=5)
    ap.add_argument('--out', default=None)
    args = ap.parse_args()
    out = Path(args.out) if args.out else None
    if out: out.mkdir(parents=True, exist_ok=True)
    report = {}
    for label, every in (('FreeStyle Libre (15 min)', 15), ('Dexcom (5 min)', 5)):
        tot: dict = {}
        misses = []
        for seed in range(args.seeds):
            res, readings = run(seed, every)
            misses += res.pop('misses')
            for k, v in res.items(): tot[k] = tot.get(k, 0) + v
        files = files_check(readings, out)
        pct = lambda a, b: round(100 * tot[a] / tot[b], 1) if tot[b] else None
        report[label] = {'meals': tot['meals'], 'rise_within_15': pct('rise_ok', 'meals'), 'band_same': pct('band_ok', 'meals'), 'band_same_clear': pct('clear_ok', 'clear'), 'clear_meals': tot['clear'],
                         'late_logged': tot['late'], 'late_time_suggested': pct('late_found', 'late'), 'suggested_within_15_min': pct('late_close', 'late'),
                         'on_time_meals_moved': tot['on_time_moved'], 'unlogged_snacks': tot['unlogged'], 'unlogged_found': tot['unlogged_found'],
                         'unlogged_false_alarms': tot['unlogged_false'], 'spike_foods_true': tot['spike_true'], 'spike_foods_found': tot['spike_found'],
                         'spike_foods_wrong': tot['spike_wrong'], 'spike_foods_called_steady': tot['steady_wrong'], 'files': files, 'misses': misses[:12]}
        r = report[label]
        print(f"== {label}: {r['meals']} meals; rise within 15 mg/dL {r['rise_within_15']}%; band right {r['band_same']}% ({r['band_same_clear']}% of {r['clear_meals']} not within 5 of a cut-off)")
        print(f"   late-logged {r['late_logged']}: time suggested {r['late_time_suggested']}%, within 15 min {r['suggested_within_15_min']}%; on-time meals moved {r['on_time_meals_moved']}")
        print(f"   unlogged snacks {r['unlogged_found']}/{r['unlogged_snacks']} found, {r['unlogged_false_alarms']} false alarms")
        print(f"   spike foods {r['spike_foods_found']}/{r['spike_foods_true']} found, {r['spike_foods_wrong']} wrong, {r['spike_foods_called_steady']} called steady")
        print('   files: ' + '; '.join(f"{k} {v['read']}/{v['expected']} {'exact' if v['exact'] else 'NOT EXACT'}" for k, v in files.items()))
    if out: (out / 'results.json').write_text(json.dumps(report, indent=2, default=str), encoding='utf-8')
    return report


if __name__ == '__main__':
    main()
