"""Weight-loss medicine companion (Phase 5): GLP-1 and similar medicines a doctor prescribed.

TrackCal records what the person's doctor prescribed and when they take it, reminds them, logs side effects, keeps protein,
water and strength up so the weight lost is fat rather than muscle, and makes a report for the doctor. It never chooses,
changes or times a dose, never says what to do about a missed dose (that is in the medicine's leaflet, or for the
pharmacist), and never diagnoses. Everything here is pure: the router reads the database and passes plain values in.
Texts live in the web app (lib/medicine.ts); this module returns codes and numbers.

Sources for the facts used here (the products' prescribing information, US FDA / EMA labels):
  - schedules: semaglutide injection and tirzepatide and dulaglutide weekly; liraglutide and oral semaglutide daily;
  - usual dose steps, only to catch a typing mistake ("0.25" typed as "25"), never to suggest a dose;
  - rotate injection sites (abdomen, thigh, upper arm);
  - warning signs that need a doctor: severe stomach pain that won't go away, sometimes to the back (pancreatitis);
    vomiting or diarrhoea with no fluids kept down (dehydration, kidney injury); pain in the upper right belly, yellow skin
    or eyes, fever (gallbladder); swelling of the face or throat, trouble breathing (allergy); shaking, sweating,
    confusion (low blood sugar, mostly with insulin or a sulfonylurea); a lump or swelling in the neck, trouble
    swallowing (thyroid); sudden changes in vision.
Protein of at least 1.2 g per kg of body weight a day and regular strength training are the usual advice to keep muscle
while losing weight on these medicines (e.g. the 2025 joint advisory of the American College of Lifestyle Medicine,
American Society for Nutrition, Obesity Medicine Association and The Obesity Society).
"""
from __future__ import annotations

from datetime import date, timedelta

DRUGS = {
    'semaglutide_weekly': {'name': 'Semaglutide injection', 'brands': 'Ozempic, Wegovy', 'every_days': 7, 'injection': True,
                           'doses': (0.25, 0.5, 1.0, 1.7, 2.0, 2.4, 7.2)},
    'tirzepatide': {'name': 'Tirzepatide injection', 'brands': 'Mounjaro, Zepbound', 'every_days': 7, 'injection': True,
                    'doses': (2.5, 5.0, 7.5, 10.0, 12.5, 15.0)},
    'dulaglutide': {'name': 'Dulaglutide injection', 'brands': 'Trulicity', 'every_days': 7, 'injection': True, 'doses': (0.75, 1.5, 3.0, 4.5)},
    'liraglutide': {'name': 'Liraglutide injection', 'brands': 'Saxenda, Victoza', 'every_days': 1, 'injection': True,
                    'doses': (0.6, 1.2, 1.8, 2.4, 3.0)},
    'semaglutide_oral': {'name': 'Semaglutide tablet', 'brands': 'Rybelsus, Wegovy tablet', 'every_days': 1, 'injection': False,
                         'doses': (1.5, 3.0, 4.0, 7.0, 9.0, 14.0, 25.0)},
    'other_weekly': {'name': 'Other weekly medicine', 'brands': '', 'every_days': 7, 'injection': True, 'doses': ()},
    'other_daily': {'name': 'Other daily medicine', 'brands': '', 'every_days': 1, 'injection': False, 'doses': ()},
}
SITES = ('abdomen_left', 'abdomen_right', 'thigh_left', 'thigh_right', 'arm_left', 'arm_right')

# Common side effects with self-care tips in the app; red flags send the person to a doctor.
COMMON = ('nausea', 'vomiting', 'diarrhoea', 'constipation', 'heartburn', 'bloating', 'tiredness', 'dizziness', 'headache',
          'low_appetite', 'injection_site', 'hair_loss')
URGENT = ('allergic', 'severe_belly_pain', 'no_fluids', 'low_sugar', 'mood')   # get help now (labels: stop if suicidal thoughts appear)
DOCTOR = ('gallbladder', 'neck_lump', 'vision')                               # tell the doctor today
SYMPTOMS = COMMON + URGENT + DOCTOR


def usual_dose(drug: str, dose: float) -> bool:
    """True when the dose is one of the medicine's usual steps (or the medicine has no list). Only used to ask "is that right?"."""
    steps = DRUGS[drug]['doses']
    return not steps or any(abs(dose - s) < 1e-6 for s in steps)


def _day(value) -> date:
    return value if isinstance(value, date) else date.fromisoformat(value)


def due_days(start, every: int, first, last):
    """The due days from `first` to `last` inclusive, on the course's rhythm from its start day."""
    start, first, last = _day(start), _day(first), _day(last)
    if last < start: return []
    gap = (max(first, start) - start).days
    day = start + timedelta(days=-(-gap // every) * every)
    out = []
    while day <= last:
        out.append(day); day += timedelta(days=every)
    return out


def covered(due, every: int, logged: set) -> bool:
    """A due day counts as done when a dose (taken or skipped on purpose) is logged that day, or for a weekly medicine one
    day early or up to 5 days late (people shift their injection day)."""
    due = _day(due)
    window = range(-1, 6) if every > 1 else range(0, 1)
    return any((due + timedelta(days=d)).isoformat() in logged for d in window)


def schedule(course: dict, doses: list[dict], today) -> dict:
    """Where the person is: the current due day, whether it is done, the next due day, and missed doses in the last 12 weeks.
    course: {start_date, every_days, ended_on}; doses: [{day, status}]."""
    today, every = _day(today), course['every_days']
    logged = {d['day'] for d in doses}
    taken = {d['day'] for d in doses if d.get('status', 'taken') == 'taken'}
    end = min(today, _day(course['ended_on'])) if course.get('ended_on') else today
    past = due_days(course['start_date'], every, today - timedelta(days=84), end)
    current = past[-1] if past else None
    done = bool(current) and covered(current, every, logged)
    # A weekly dose is not "missed" until its 5-day window has passed.
    missed = [d.isoformat() for d in past if not covered(d, every, logged) and (today - d).days > (5 if every > 1 else 0)]
    upcoming = due_days(course['start_date'], every, today + timedelta(days=1 if done or not current else 0), today + timedelta(days=every + 7))
    nxt = upcoming[0] if upcoming else None
    if current and not done: nxt = current
    return {'due_today': bool(current) and current == today and not done, 'current_due': current.isoformat() if current else None,
            'current_done': done, 'overdue_days': (today - current).days if current and not done and current < today else 0,
            'next_due': nxt.isoformat() if nxt else None, 'missed': missed, 'taken_count': len(taken),
            'adherence': round(100 * sum(covered(d, every, logged) for d in past) / len(past)) if past else None}


def next_site(sites: list[str]) -> str | None:
    """The next injection site in the rotation after the last one used."""
    used = [s for s in sites if s in SITES]
    return SITES[(SITES.index(used[-1]) + 1) % len(SITES)] if used else SITES[0]


def side_effect_advice(symptom: str, severity: int, recent: list[dict]) -> str:
    """'urgent' (get help now), 'doctor' (tell your doctor today), 'watch' (self-care; tell the doctor if it goes on), or 'ok'.
    recent: [{day, symptom, severity}] from the last week, to notice a severe symptom that keeps coming back."""
    if symptom in URGENT: return 'urgent'
    if symptom in DOCTOR: return 'doctor'
    severe_days = {r['day'] for r in recent if r['symptom'] == symptom and r['severity'] >= 3}
    if severity >= 3 and len(severe_days) >= 2: return 'doctor'   # severe on two or more days in a week
    if symptom in ('vomiting', 'diarrhoea') and severity >= 3: return 'doctor'
    return 'watch' if severity >= 2 else 'ok'


def targets(weight_kg: float | None, conditions: list[str]) -> dict:
    """Daily protein and water while on the medicine. Kidney disease: the doctor sets protein, so none is given."""
    kidney = any('kidney' in c.lower() or 'ckd' in c.lower() for c in conditions)
    if not weight_kg: return {'protein_g': None, 'water_ml': 2500, 'kidney': kidney}
    return {'protein_g': None if kidney else round(1.2 * weight_kg), 'protein_per_kg': None if kidney else 1.2,
            'water_ml': int(min(3500, max(2000, round(35 * weight_kg / 100) * 100))), 'kidney': kidney}


def loss_rate(weights: list[tuple[str, float]], today, days: int = 28) -> dict | None:
    """kg and % of body weight lost per week over the last `days`, from at least two weigh-ins a week or more apart."""
    today = _day(today)
    recent = sorted((_day(d), kg) for d, kg in weights if 0 <= (today - _day(d)).days <= days)
    if len(recent) < 2 or (recent[-1][0] - recent[0][0]).days < 7: return None
    weeks = (recent[-1][0] - recent[0][0]).days / 7
    per_week = (recent[0][1] - recent[-1][1]) / weeks
    return {'kg_per_week': round(per_week, 2), 'pct_per_week': round(100 * per_week / recent[0][1], 2), 'from_kg': recent[0][1], 'to_kg': recent[-1][1]}


def muscle_guard(rate: dict | None, protein_days: list[float], protein_target: float | None, strength_7d: int) -> dict:
    """A 0-100 score for how well muscle is protected this week, and what to do. Protein 40 (average of the days logged
    against target), strength 40 (two or more sessions a week), pace 20 (losing at most 1 % of body weight a week)."""
    nudges = []
    if protein_target and protein_days:
        ratio = min(1.0, (sum(protein_days) / len(protein_days)) / protein_target)
        protein = 40 * ratio
        if ratio < .9: nudges.append('protein')
    else:
        protein = 20; nudges.append('log_food')
    strength = 40 * min(1.0, strength_7d / 2)
    if strength_7d < 2: nudges.append('strength')
    if rate is None: pace = 10; nudges.append('weigh')
    elif rate['pct_per_week'] > 1.0: pace = 0; nudges.append('fast_loss')
    else: pace = 20
    return {'score': round(protein + strength + pace), 'nudges': nudges, 'strength_7d': strength_7d,
            'protein_avg': round(sum(protein_days) / len(protein_days)) if protein_days else None}


def doctor_report(course: dict, doses: list[dict], effects: list[dict], weights: list[tuple[str, float]], protein_days: dict,
                  strength_days: list[str], today, weeks: int = 12) -> dict:
    """Week by week for the doctor: doses taken with the dose, side effects, weight, protein and strength sessions.
    protein_days: {day: grams} for days with food logged."""
    today = _day(today)
    first = max(_day(course['start_date']), today - timedelta(days=7 * weeks - 1))
    rows, start = [], first
    while start <= today:
        end = min(today, start + timedelta(days=6))
        inside = lambda d: start <= _day(d) <= end
        week_doses = [d for d in doses if inside(d['day'])]
        week_effects = [e for e in effects if inside(e['day'])]
        week_weights = [kg for d, kg in sorted(weights) if inside(d)]
        week_protein = [g for d, g in protein_days.items() if inside(d)]
        due = due_days(course['start_date'], course['every_days'], start, end)
        logged = {d['day'] for d in doses}
        # Missed only once its window has closed (a weekly dose may be up to 5 days late), never a dose still due today.
        missed = sum(not covered(d, course['every_days'], logged) and (today - d).days > (5 if course['every_days'] > 1 else 0) for d in due)
        rows.append({'from': start.isoformat(), 'to': end.isoformat(), 'due': len(due),
                     'taken': [{'day': d['day'], 'dose': d['dose']} for d in week_doses if d.get('status', 'taken') == 'taken'],
                     'skipped': sum(d.get('status') == 'skipped' for d in week_doses),
                     'missed': missed,
                     'effects': sorted({(e['symptom'], max(x['severity'] for x in week_effects if x['symptom'] == e['symptom'])) for e in week_effects}),
                     'weight_kg': week_weights[-1] if week_weights else None,
                     'protein_avg_g': round(sum(week_protein) / len(week_protein)) if week_protein else None,
                     'strength_sessions': sum(inside(d) for d in strength_days)})
        start = end + timedelta(days=1)
    weighed = sorted((d, kg) for d, kg in weights if first <= _day(d) <= today)
    change = None
    if len(weighed) >= 2:
        change = {'from_kg': weighed[0][1], 'to_kg': weighed[-1][1], 'kg': round(weighed[-1][1] - weighed[0][1], 1),
                  'pct': round(100 * (weighed[-1][1] - weighed[0][1]) / weighed[0][1], 1)}
    urgent = sorted({(e['day'], e['symptom']) for e in effects if e['symptom'] in URGENT + DOCTOR and first <= _day(e['day']) <= today})
    return {'drug': course['drug'], 'dose_now': course['dose'], 'from': first.isoformat(), 'to': today.isoformat(), 'weeks': rows,
            'weight_change': change, 'warning_signs': [{'day': d, 'symptom': s} for d, s in urgent]}
