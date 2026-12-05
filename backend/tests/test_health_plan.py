"""From confirmed report values to a safe diet and exercise plan."""
from services import health_plan
from services.lab_parse import parse_text
from tests.test_lab_parse import TABULAR


def r(code, value, low=None, high=None):
    return {'code': code, 'value': value, 'ref_low': low, 'ref_high': high}


def test_a_typical_report_gives_a_combined_plan():
    out = health_plan.assess(parse_text(TABULAR), sex='female', diet='vegetarian')
    status = {f['code']: f['status'] for f in out['findings']}
    assert status['hba1c'] == 'high' and status['ldl'] == 'high' and status['hdl'] == 'low' and status['hemoglobin'] == 'low'
    assert status['vitamin_d'] == 'low' and status['vitamin_b12'] == 'low' and status['tsh'] == 'high'
    assert out['safety'] == 'ok' and out['plan']
    plan = out['plan']
    assert plan['targets']['fibre_g'] == 30 and plan['targets']['added_sugar_g'] == 20 and plan['targets']['sat_fat_pct'] == 7
    ex = plan['exercise']
    assert ex['post_meal_walk'] and ex['strength_days'] == 3 and ex['cardio_min'] == 200
    assert ex['intensity'] == 'moderate' and 'intervals_per_week' not in ex   # low haemoglobin caps intensity, so no intervals
    assert not any('interval' in line.lower() for line in plan['move'])     # nor any advice that contradicts it
    assert plan['retest_days'] == 60                                          # thyroid is rechecked soonest
    text = ' '.join(plan['diet'])
    assert 'ragi' in text and 'chicken' not in text and 'fish' not in text   # vegetarian
    assert out['findings'][0]['range_from'] == 'your lab'


def test_non_vegetarian_advice_includes_fish_and_eggs():
    text = ' '.join(health_plan.assess([r('triglycerides', 230), r('hemoglobin', 11)], sex='male', diet='non_veg')['plan']['diet'])
    assert 'fatty fish' in text and 'chicken' in text


def test_dangerous_values_stop_the_plan():
    out = health_plan.assess([r('glucose_fasting', 340), r('ldl', 170)])
    assert out['safety'] == 'today' and out['plan'] is None and 'today' in out['safety_message']
    assert health_plan.assess([r('hemoglobin', 6.4)], sex='female')['plan'] is None
    assert health_plan.assess([r('potassium', 6.4)])['safety'] == 'today'


def test_clearly_abnormal_values_ask_for_a_doctor_this_week_but_keep_the_plan():
    out = health_plan.assess([r('hba1c', 10.8)])
    assert out['safety'] == 'soon' and out['plan'] and 'this week' in out['safety_message']


def test_sex_specific_ranges_and_lab_ranges():
    assert health_plan.judge(r('hemoglobin', 12.5), 'male')['status'] == 'low'
    assert health_plan.judge(r('hemoglobin', 12.5), 'female')['status'] == 'normal'
    assert health_plan.judge(r('tsh', 4.4, 0.27, 4.2), 'female')['status'] == 'high'      # the lab's own range wins
    assert health_plan.judge(r('hdl', 45), 'female')['status'] == 'low' and health_plan.judge(r('hdl', 45), 'male')['status'] == 'normal'


def test_kidney_caps_protein_and_all_normal_is_reassuring():
    plan = health_plan.assess([r('creatinine', 1.6)], sex='male')['plan']
    assert plan['targets']['protein_g_per_kg'] == 0.8 and plan['exercise']['no_high_protein']
    normal = health_plan.assess([r('hba1c', 5.2), r('ldl', 90)])
    assert normal['plan']['rules'] == [] and normal['plan']['retest_days'] == 365


def test_under_18s_get_explanations_not_a_plan():
    out = health_plan.assess([r('hba1c', 6.0)], age_group='under18')
    assert out['plan'] is None and out['findings'][0]['status'] == 'high' and 'Under 18' in out['plan_note']


# ---- Phase 18: every value in plain words, foods that help, questions for the doctor, never a diagnosis ---------------------------

def test_every_test_says_what_it_measures_and_what_a_high_or_low_result_means():
    from services.lab_reference import TESTS
    assert len(TESTS) >= 44
    for t in TESTS:
        assert t.about and t.source, t.code
        low, high = t.normal.get('any') or next(iter(t.normal.values()))
        assert (high is None or t.explain_high) and (low is None or t.explain_low), t.code


def test_foods_that_help_fit_the_persons_diet_and_link_to_the_food_library():
    out = health_plan.assess([r('ferritin', 6), r('ldl', 168)], sex='female', diet='vegetarian')
    foods = {f['code']: f['foods'] for f in out['findings']}
    assert foods['ferritin'] and all(x['query'] not in ('egg', 'fish') for x in foods['ferritin'])
    assert {'name': 'spinach', 'query': 'spinach'} in foods['ferritin'] and len(foods['ferritin']) <= 4
    vegan = health_plan.assess([r('vitamin_b12', 150)], diet='vegan')['findings'][0]['foods']
    assert not {x['query'] for x in vegan} & {'milk', 'curd', 'paneer', 'egg'}
    assert health_plan.assess([r('ldl', 90)])['findings'][0]['foods'] == []      # in range: nothing to change
    assert 'arteries' in out['findings'][1]['about']


def test_questions_for_the_doctor_cover_the_results_out_of_range_most_urgent_first():
    out = health_plan.assess([r('ldl', 168), r('hba1c', 10.8), r('tsh', 2.0)])
    q = out['questions']
    assert q[0] == 'What could be making my HbA1c high?' and 'What could be making my LDL cholesterol high?' in q
    assert not any('TSH' in x for x in q) and len(q) <= 5 and any('medicines' in x for x in q)
    assert health_plan.assess([r('ldl', 90)])['questions'] == []
    assert health_plan.assess([r('potassium', 6.6)])['questions']                # even when the plan waits for a doctor


def test_no_text_ever_reads_as_a_diagnosis():
    import re
    from services.lab_reference import TESTS
    texts = [x for t in TESTS for x in (t.about, t.explain_high, t.explain_low)]
    texts += [x for rule in health_plan.RULES.values() for x in rule['diet'] + rule['move']]
    texts += [health_plan.ASK_HIGH, health_plan.ASK_LOW, *health_plan.ASK_GENERAL]
    banned = re.compile(r"\byou have\b|\byou are (diabetic|anaemic|anemic)\b|\bdiagnos(ed|e)\b|\byou suffer\b|\bstop (taking|your) (medicine|tablets)", re.I)
    assert not [x for x in texts if banned.search(x)]
