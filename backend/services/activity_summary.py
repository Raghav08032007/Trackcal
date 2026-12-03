"""The summary after an activity (Phase 12): a few facts worth knowing, worked out from the person's own numbers.

Each note is {'kind', ...numbers}; the app words it in the person's language. Nothing here guesses: every note comes from the
measured splits, best efforts and the person's earlier activities of the same sport, and a note appears only when its numbers are
clear enough to be worth saying (for example a pace change of at least 5 s/km)."""
from __future__ import annotations

from statistics import median

MIN_KM = 1.0
CLEAR_S = 5          # s/km: smaller pace differences are noise
MAX_NOTES = 5


def _pace(distance_m, seconds):
    return seconds / (distance_m / 1000) if distance_m >= 200 and seconds > 0 else None


def notes(row, earlier, plan_result=None):
    """row: the activity; earlier: the same person's earlier activities of the same sport (newest first)."""
    out = []
    km = row.distance_m / 1000
    pace = _pace(row.distance_m, row.moving_s)
    stats = row.stats or {}
    if plan_result:
        out.append({'kind': 'plan', **plan_result})

    usual = [_pace(a.distance_m, a.moving_s) for a in earlier[:10] if a.distance_m >= MIN_KM * 1000]
    usual = [p for p in usual if p]
    if pace and len(usual) >= 3 and km >= MIN_KM:
        diff = round(pace - median(usual))
        if abs(diff) >= CLEAR_S:
            out.append({'kind': 'faster_than_usual' if diff < 0 else 'slower_than_usual', 'seconds': abs(diff), 'sport': row.sport})
        else:
            out.append({'kind': 'usual_pace', 'sport': row.sport})

    whole = [s for s in stats.get('splits', []) if s.get('pace_s_per_km') and s.get('distance_m', 0) >= 900]
    if len(whole) >= 2:
        half = len(whole) // 2
        first = sum(s['moving_s'] for s in whole[:half]) / sum(s['distance_m'] for s in whole[:half]) * 1000
        second = sum(s['moving_s'] for s in whole[half:]) / sum(s['distance_m'] for s in whole[half:]) * 1000
        change = round(second - first)
        spread = max(s['pace_s_per_km'] for s in whole) - min(s['pace_s_per_km'] for s in whole)
        if change <= -CLEAR_S:
            out.append({'kind': 'negative_split', 'seconds': -change})
        elif change >= max(CLEAR_S * 2, first * 0.05):
            out.append({'kind': 'positive_split', 'seconds': change})
        elif spread <= 15 and len(whole) >= 3:
            out.append({'kind': 'even_pacing', 'seconds': round(spread)})
        if len(whole) >= 3:
            fastest = min(whole, key=lambda s: s['pace_s_per_km'])
            out.append({'kind': 'fastest_km', 'km': int(round(fastest['km'])), 'pace_s': round(fastest['pace_s_per_km']), 'sport': row.sport})

    if row.elevation_gain_m >= 40 and km >= 1:
        out.append({'kind': 'climb', 'metres': round(row.elevation_gain_m), 'per_km': round(row.elevation_gain_m / km)})

    recent = [a for a in earlier if (row.started_at - a.started_at).days <= 30]
    if len(recent) >= 2 and row.distance_m > max(a.distance_m for a in recent) * 1.02:
        out.append({'kind': 'longest_this_month', 'km': round(km, 1), 'sport': row.sport})

    for label in (stats.get('records_set', []) if earlier else [])[:1]:   # a first activity sets times but beats nothing
        out.append({'kind': 'record', 'label': label})
    if not earlier:
        out.append({'kind': 'first', 'sport': row.sport})
    return out[:MAX_NOTES]
