"""Phase 7: the habit course's view of your own data, the water goal and its gentle pace (routers/personalization.py habits).

Pure functions over plain values, so the numbers the lessons quote can be checked without a database."""
from __future__ import annotations

WAKE, BED = 8 * 60, 22 * 60          # the day water is spread over: 08:00 to 22:00, local time
BEHIND_ML = 300                      # a reminder only when this far behind pace: one glass and a bit
LATE = '21:00'                       # "late eating" in the stress lesson: meals logged at or after 9 pm
MEALS = ('breakfast', 'lunch', 'dinner', 'snack')


def water_goal(weight_kg: float | None) -> int:
    """About 35 ml per kg of body weight, between 2 and 3.5 litres, to the nearest 100 ml; 2 litres when no weight is known.
    The same rule as the medicine companion (services/glp1.py targets)."""
    if not weight_kg: return 2000
    return int(min(3500, max(2000, round(35 * weight_kg / 100) * 100)))


def _minutes(clock: str) -> int:
    hours, minutes = clock.split(':')[:2]
    return int(hours) * 60 + int(minutes)


def expected_by(goal: int, clock: str) -> int:
    """Water a steady drinker would have had by this time of day, spread evenly from 08:00 to 22:00."""
    now = min(BED, max(WAKE, _minutes(clock)))
    return round(goal * (now - WAKE) / (BED - WAKE))


def behind(today_ml: float, goal: int, clock: str) -> int:
    """Millilitres behind the steady pace, or 0 when on pace or ahead (no reminder then)."""
    gap = expected_by(goal, clock) - today_ml
    return int(gap) if gap >= BEHIND_ML and today_ml < goal else 0


def insights(meals: list[dict], sleep_hours: list[float], protein_target: float | None, water_today: float, goal: int) -> dict:
    """What the week-1 lessons show from your own last 7 days.

    meals: {'day', 'time' ('HH:MM' local), 'meal_type', 'calories', 'protein'} for the last 7 days, today excluded."""
    days = {m['day'] for m in meals}
    by_type = {t: 0.0 for t in MEALS}
    for m in meals:
        if m.get('meal_type') in by_type: by_type[m['meal_type']] += m.get('calories') or 0
    total = sum(by_type.values())
    share = {t: round(100 * k / total) for t, k in by_type.items()} if total else {}
    biggest = max(share, key=share.get) if share else None
    protein_days: dict[str, float] = {}
    for m in meals: protein_days[m['day']] = protein_days.get(m['day'], 0) + (m.get('protein') or 0)
    nights = [h for h in sleep_hours if 0 < h <= 16][:7]
    return {
        'days_logged': len(days),
        'meal_share': share, 'biggest_meal': biggest, 'biggest_share': share.get(biggest) if biggest else None,
        'snacks': sum(1 for m in meals if m.get('meal_type') == 'snack'),
        'late_meals': sum(1 for m in meals if (m.get('time') or '') >= LATE),
        'meals': len(meals),
        'sleep_nights': len(nights), 'sleep_avg_h': round(sum(nights) / len(nights), 1) if nights else None,
        'protein_avg_g': round(sum(protein_days.values()) / len(protein_days)) if protein_days else None,
        'protein_target_g': round(protein_target) if protein_target else None,
        'water_today_ml': round(water_today), 'water_goal_ml': goal,
    }
