"""Calories for a workout recorded on the watch (Phase 13), best source first:

1. The watch's own figure (Health Services' total calories, which uses the profile set on the watch), when it is believable:
   more than 0 and at most 20 kcal a minute (about the most a trained athlete burns flat out).
2. From heart rate, Keytel et al. 2005 (J Sports Sci 23:289-297), "prediction of energy expenditure from heart rate monitoring
   during submaximal exercise", the version without VO2max:
     men:   kcal/min = (-55.0969 + 0.6309·HR + 0.1988·weight kg + 0.2017·age) / 4.184
     women: kcal/min = (-20.4022 + 0.4472·HR - 0.1263·weight kg + 0.074·age)  / 4.184
   It was fitted on exercise heart rates, so it is used only for an average of 90-200 bpm and when age, weight and sex are
   known; below 90 bpm it is unreliable (it can even go negative).
3. Otherwise METs x weight x hours, with the workout kind's MET from the Compendium of Physical Activities (Ainsworth 2011),
   the same table the training load uses (services/training_load.py), and 70 kg when no weight is known.
"""
from __future__ import annotations

KIND_MET = {'run': 8.3, 'walk': 3.5, 'ride': 6.8, 'strength': 5.0, 'hiit': 8.0, 'yoga': 2.5, 'other': 4.0}
MAX_KCAL_PER_MIN = 20.0
DEFAULT_KG = 70.0


def keytel(avg_hr: float, kg: float, age: float, sex: str) -> float | None:
    """kcal per minute from heart rate, or None outside what the formula was made for."""
    if not (90 <= avg_hr <= 200) or not kg or not age or sex not in ('male', 'female'):
        return None
    if sex == 'male':
        per_min = (-55.0969 + 0.6309 * avg_hr + 0.1988 * kg + 0.2017 * age) / 4.184
    else:
        per_min = (-20.4022 + 0.4472 * avg_hr - 0.1263 * kg + 0.074 * age) / 4.184
    return per_min if per_min > 0 else None


def workout_kcal(kind: str, seconds: int, watch_kcal: float | None, avg_hr: int | None,
                 kg: float | None, age: float | None, sex: str | None) -> tuple[float, str]:
    """(kcal, source) where source is 'watch', 'heart_rate' or 'estimate'."""
    minutes = max(0.0, seconds / 60)
    if not minutes:
        return 0.0, 'estimate'
    if watch_kcal and 0 < watch_kcal <= MAX_KCAL_PER_MIN * minutes:
        return round(watch_kcal, 1), 'watch'
    if avg_hr:
        per_min = keytel(avg_hr, kg or 0, age or 0, sex or '')
        if per_min:
            return round(min(per_min, MAX_KCAL_PER_MIN) * minutes, 1), 'heart_rate'
    met = KIND_MET.get(kind, KIND_MET['other'])
    return round(met * (kg or DEFAULT_KG) * minutes / 60, 1), 'estimate'
