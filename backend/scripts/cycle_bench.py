"""Cycle prediction benchmark (Phase 21): simulated people with known true cycles, logged the way people really log.

Population (after Bull et al. 2019, npj Digital Medicine, 612,613 ovulatory cycles: mean cycle 29.3 days, luteal phase
12.4 days, follicular phase most of the variation):
- 1,000 people; 70% regular (cycle-to-cycle variation of the follicular phase SD 0.8-2.2 days), 30% irregular (SD 4-8).
- Each person's usual cycle ~ N(29.3, 2.5) days (22-38), usual luteal ~ N(12.4, 1.2) (9-16, per cycle +-0.8), period 3-7 days.
- Logging: the first bleeding day is logged on the day 80% of the time, 1 day late 15%, 2 days late 5%; spotting before a
  period sometimes; 4% of periods are not logged at all; a fifth of people log LH (ovulation) tests in some cycles.

For each person, a history of 3 cycles (about 3 months) or 6 cycles is logged; TrackCal's forecast (services/cycle.py) is
compared with the true next start and the true ovulation day. Baselines: a fixed 28-day calendar and "same as the last
cycle". Target set before the run: 85% of regular cycles' next period within +-2 days from 3 months of history.

    python scripts/cycle_bench.py [--people 1000] [--seed 21] [--json out.json]"""
import argparse
import json
import random
import statistics
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.cycle import forecast, period_starts   # noqa: E402

START = date(2026, 1, 1)


def person(rng: random.Random, regular: bool):
    mean = min(38, max(22, rng.gauss(29.3, 2.5)))
    luteal = min(16, max(9, rng.gauss(12.4, 1.2)))
    sd = rng.uniform(0.8, 2.2) if regular else rng.uniform(4, 8)
    return {'mean': mean, 'luteal': luteal, 'sd': sd, 'period': rng.randint(3, 7), 'lh': rng.random() < 0.2, 'regular': regular}


def simulate(rng: random.Random, p: dict, cycles: int):
    """True starts and ovulations for cycles + 1 cycles, and the days as the person logged them."""
    starts, ovulations, day = [], [], START + timedelta(days=rng.randint(0, 27))
    for _ in range(cycles + 2):
        luteal = round(min(17, max(8, rng.gauss(p['luteal'], 0.8))))
        follicular = max(8, round(rng.gauss(p['mean'] - p['luteal'], p['sd'])))
        starts.append(day); ovulations.append(day + timedelta(days=follicular - 1))
        day = day + timedelta(days=follicular + luteal)
    logged = {}
    for i, s in enumerate(starts[:cycles + 1]):
        if 0 < i < cycles and rng.random() < 0.04: continue              # an earlier period not logged at all (the latest is: it was just logged)
        late = 0 if rng.random() < 0.8 else 1 if rng.random() < 0.75 else 2
        if rng.random() < 0.25: logged[s - timedelta(days=1)] = {'flow': 'spotting'}
        length = max(2, p['period'] + rng.choice((-1, 0, 0, 1)))
        for k in range(late, length):
            logged[s + timedelta(days=k)] = {'flow': 'heavy' if k == 1 else 'medium' if k < 3 else 'light'}
        if p['lh'] and i < cycles and rng.random() < 0.7:
            logged[ovulations[i] - timedelta(days=1)] = {**logged.get(ovulations[i] - timedelta(days=1), {}), 'flow': 'none', 'lh': 'positive'}
    return starts, ovulations, logged


def run(people: int, seed: int) -> dict:
    rng = random.Random(seed)
    out = {}
    for history in (3, 6):
        rows = []
        for n in range(people):
            p = person(rng, n < people * 0.7)
            starts, ovulations, logged = simulate(rng, p, history)
            truth_next, truth_ov = starts[history + 1], ovulations[history + 1] if False else ovulations[history]
            seen = period_starts(logged)
            today = seen[-1] + timedelta(days=3) if seen else starts[history] + timedelta(days=3)
            f = forecast(seen, 28, today, logged, True)
            # the cycle being predicted is the one that started at starts[history]: its ovulation is ovulations[history]
            # and its end is starts[history + 1]
            err = (f.next_start - truth_next).days
            ov_err = (f.ovulation - truth_ov).days if f.ovulation else None
            lengths = [(b - a).days for a, b in zip(seen, seen[1:])]
            naive_last = (seen[-1] + timedelta(days=lengths[-1]) - truth_next).days if lengths else None
            calendar = (seen[-1] + timedelta(days=28) - truth_next).days
            rows.append({'regular': p['regular'], 'err': err, 'ov_err': ov_err, 'lh': f.luteal_learned, 'spread': f.spread,
                         'said_regular': f.regular, 'last': naive_last, 'calendar': calendar})
        def share(group, key, limit):
            vals = [r[key] for r in group if r[key] is not None]
            return round(sum(abs(v) <= limit for v in vals) / len(vals), 3) if vals else None
        res = {}
        for name, group in (('regular', [r for r in rows if r['regular']]), ('irregular', [r for r in rows if not r['regular']]), ('all', rows)):
            res[name] = {'people': len(group), 'within_2': share(group, 'err', 2), 'within_3': share(group, 'err', 3),
                         'mean_abs_error': round(statistics.mean(abs(r['err']) for r in group), 2),
                         'inside_shown_range': round(sum(abs(r['err']) <= r['spread'] for r in group) / len(group), 3),
                         'ovulation_within_2': share(group, 'ov_err', 2),
                         'ovulation_within_2_with_lh': share([r for r in group if r['lh']], 'ov_err', 2),
                         'baseline_last_cycle_within_2': share(group, 'last', 2), 'baseline_28_days_within_2': share(group, 'calendar', 2),
                         'called_regular': round(sum(r['said_regular'] is True for r in group) / len(group), 3)}
        out[f'{history}_cycles'] = res
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--people', type=int, default=1000); ap.add_argument('--seed', type=int, default=21); ap.add_argument('--json')
    a = ap.parse_args()
    result = run(a.people, a.seed)
    print(json.dumps(result, indent=1))
    if a.json: Path(a.json).write_text(json.dumps(result, indent=1))
