"""Blood tests TrackCal understands: what labs call them, their units, adult reference ranges, safety limits, and which plan rules
they trigger. A lab's own printed range is used before these defaults whenever the report has one.

Ranges are common adult reference intervals (ADA for glucose and HbA1c, NCEP ATP III for lipids, typical Indian lab intervals for
the rest). Safety limits are deliberately conservative. This is guidance for lifestyle planning, not a diagnosis; review by a
clinician before launch is recommended.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Test:
    code: str
    name: str
    unit: str
    aliases: tuple[str, ...]             # regular expressions, matched case-insensitively at a word boundary
    plausible: tuple[float, float]       # anything outside is a misread, not a result
    normal: dict                         # {'any': (low, high)} or per sex {'female': (...), 'male': (...)}; None = no bound
    convert: dict = field(default_factory=dict)   # other unit (lower case) -> factor to the canonical unit
    urgent: tuple[float | None, float | None] = (None, None)    # see a doctor today
    soon: tuple[float | None, float | None] = (None, None)      # see a doctor this week
    high_rule: str | None = None
    low_rule: str | None = None
    exclude: tuple[str, ...] = ()        # phrases that look like this test but are not (e.g. "estimated average glucose")
    explain_high: str = ''
    explain_low: str = ''
    source: str = ''                     # the guideline the range and limits come from, shown to the person
    about: str = ''                      # what the test measures, in plain words
    foods: tuple[str, ...] = ()          # foods that help bring it back into range (searchable in the food library)
    counts: bool = False                 # a blood count: a value printed without a unit in cells per µL (7500) is read as thousands


TESTS: tuple[Test, ...] = (
    Test('hba1c', 'HbA1c', '%', (r'hba1c', r'hb\s*a1c', r'glycated\s+ha?emoglobin', r'glycosylated\s+ha?emoglobin', r'a1c'), (3, 20),
         {'any': (None, 5.6)}, convert={'mmol/mol': (0.09148, 2.152)}, soon=(None, 10), high_rule='sugar',
         explain_high='Your average blood sugar over the last 3 months is above normal (5.7-6.4% is prediabetes, 6.5% or more is the diabetes range).', about='Your average blood sugar over the last 2 to 3 months.', foods=('oats', 'rajma', 'chana', 'brown rice', 'salad'), 
         source='ADA Standards of Care in Diabetes 2025'),
    Test('glucose_fasting', 'Fasting glucose', 'mg/dL', (r'(fasting|fbs|f\.?b\.?s|glucose[\s,-]*fasting|fasting\s+(blood\s+)?(sugar|glucose))',), (20, 1000),
         {'any': (70, 99)}, convert={'mmol/l': 18.0}, urgent=(54, 300), soon=(None, 200), high_rule='sugar', low_rule='glucose_low',
         exclude=(r'post', r'pp', r'random', r'average', r'insulin', r'triglycer', r'cholesterol', r'lipid', r'\bhdl', r'\bldl', r'sample', r'collect'),
         explain_high='Your fasting sugar is above normal (100-125 is prediabetes, 126 or more is the diabetes range).', explain_low='Your fasting sugar is low.', about='The sugar in your blood after not eating for 8 to 12 hours.', foods=('oats', 'moong dal', 'chana', 'salad'), 
         source='ADA Standards of Care in Diabetes 2025'),
    Test('glucose_pp', 'Post-meal glucose', 'mg/dL', (r'post\s*prandial', r'\bpp(bs)?\b', r'2\s*h(ou)?rs?\s+(post|after)'), (20, 1000),
         {'any': (None, 139)}, convert={'mmol/l': 18.0}, urgent=(54, 300), high_rule='sugar', exclude=(r'average',),
         explain_high='Your sugar 2 hours after a meal is above normal.', about='The sugar in your blood 2 hours after a meal: how well your body handles food.', foods=('rajma', 'chana', 'curd', 'salad'), 
         source='ADA Standards of Care in Diabetes 2025'),
    Test('cholesterol', 'Total cholesterol', 'mg/dL', (r'(total\s+)?cholesterol(,|\s)*(total|serum)?(?!.*(ldl|hdl|vldl|ratio))',), (50, 800),
         {'any': (None, 199)}, convert={'mmol/l': 38.67}, high_rule='cholesterol', exclude=(r'ldl', r'hdl', r'vldl', r'ratio', r'non'),
         explain_high='Your total cholesterol is above the desirable level of under 200.', about='All the cholesterol in your blood, the good and the bad together.', foods=('oats', 'almonds', 'walnuts', 'flaxseed'), 
         source='NCEP ATP III; ACC/AHA 2018 cholesterol guideline'),
    Test('ldl', 'LDL cholesterol', 'mg/dL', (r'ldl', r'low\s+density\s+lipoprotein'), (10, 500),
         {'any': (None, 129)}, convert={'mmol/l': 38.67}, soon=(None, 190), high_rule='cholesterol', exclude=(r'vldl', r'ratio', r'hdl\s*/'),
         explain_high='Your LDL ("bad" cholesterol, which can clog arteries) is above the healthy level.', about='The "bad" cholesterol that can build up in the walls of your arteries.', foods=('oats', 'almonds', 'flaxseed', 'rajma'), 
         source='NCEP ATP III; ACC/AHA 2018 cholesterol guideline'),
    Test('hdl', 'HDL cholesterol', 'mg/dL', (r'hdl', r'high\s+density\s+lipoprotein'), (5, 200),
         {'female': (50, None), 'male': (40, None), 'any': (40, None)}, convert={'mmol/l': 38.67}, low_rule='hdl_low', exclude=(r'ratio', r'/\s*hdl', r'non'),
         explain_low='Your HDL ("good" cholesterol, which protects the heart) is lower than ideal.', about='The "good" cholesterol that carries extra cholesterol away from your arteries.', foods=('almonds', 'walnuts', 'flaxseed', 'fish'), 
         source='NCEP ATP III'),
    Test('triglycerides', 'Triglycerides', 'mg/dL', (r'triglycerides?', r'\btg\b'), (20, 5000),
         {'any': (None, 149)}, convert={'mmol/l': 88.57}, urgent=(None, 1000), soon=(None, 500), high_rule='triglycerides', exclude=(r'ratio',),
         explain_high='Your triglycerides (fat in the blood, raised by sugar, refined carbs and alcohol) are above normal.', about='Fat carried in your blood, raised by sugar, refined carbs and alcohol.', foods=('walnuts', 'flaxseed', 'fish', 'salad'), 
         source='NCEP ATP III; Endocrine Society 2012'),
    Test('hemoglobin', 'Haemoglobin', 'g/dL', (r'ha?emoglobin(?!\s*a1c)', r'hämoglobin(?!\s*a1c)', r'\bhb\b(?!\s*a1c)', r'\bhgb\b'), (2, 25),
         {'female': (12.0, 15.5), 'male': (13.0, 17.0), 'any': (12.0, 17.0)}, convert={'g/l': 0.1}, urgent=(7, 20), soon=(9, None), low_rule='iron',
         exclude=(r'glyc', r'a1c', r'mean\s+corpuscular', r'mch'),
         explain_low='Your haemoglobin is low (anaemia), so your blood carries less oxygen. This often causes tiredness.', explain_high='Your haemoglobin is above normal. Not drinking enough water, smoking or living at altitude can raise it; ask your doctor.', 
         about='The protein in red blood cells that carries oxygen around your body.', foods=('spinach', 'rajma', 'chana', 'ragi', 'dates'), 
         source='WHO haemoglobin thresholds for anaemia (2024)'),
    Test('ferritin', 'Ferritin', 'ng/mL', (r'ferritin',), (1, 5000),
         {'female': (15, 150), 'male': (30, 400), 'any': (15, 400)}, convert={'ug/l': 1.0, 'µg/l': 1.0}, low_rule='iron',
         explain_low='Your iron stores (ferritin) are low.', explain_high='Your ferritin is high. This can have several causes; ask your doctor.', about='How much iron your body has stored for later.', foods=('spinach', 'rajma', 'chana', 'ragi', 'egg'), 
         source='WHO ferritin guideline (2020)'),
    Test('vitamin_d', 'Vitamin D', 'ng/mL', (r'vitamin\s*d', r'25[\s-]*(\(oh\)|oh|hydroxy)', r'cholecalciferol', r'calcidiol'), (2, 300),
         {'any': (30, 100)}, convert={'nmol/l': 0.4}, soon=(None, 150), low_rule='vitamin_d',
         explain_low='Your vitamin D is low (under 20 is deficient, 20-29 insufficient). It matters for bones, muscles and immunity.', explain_high='Your vitamin D is above the usual range, which mostly comes from supplements. Ask your doctor before taking more.', 
         about='The sunshine vitamin: it helps you absorb calcium for strong bones and muscles.', foods=('milk', 'egg', 'mushroom', 'fish'), 
         source='Endocrine Society clinical practice guideline (2011)'),
    Test('vitamin_b12', 'Vitamin B12', 'pg/mL', (r'(vitamin\s*)?b\s*-?\s*12', r'cobalamin', r'cyanocobalamin'), (20, 5000),
         {'any': (200, 900)}, convert={'pmol/l': 1.355}, low_rule='b12',
         explain_low='Your vitamin B12 is low. It is common in vegetarians and matters for nerves and energy.', explain_high='Your vitamin B12 is above the usual range, which mostly comes from supplements or injections. It is rarely a concern on its own.', 
         about='A vitamin your nerves and blood cells need. It comes mainly from milk, eggs, fish and meat.', foods=('milk', 'curd', 'paneer', 'egg'), 
         source='Common laboratory reference interval; NIH Office of Dietary Supplements'),
    Test('tsh', 'TSH (thyroid)', 'mIU/L', (r'\btsh\b', r'thyroid\s+stimulating\s+hormone'), (0.001, 200),
         {'any': (0.4, 4.5)}, convert={'uiu/ml': 1.0, 'µiu/ml': 1.0, 'miu/ml': 1.0}, soon=(0.1, 10), high_rule='thyroid_low', low_rule='thyroid_high',
         explain_high='Your TSH is high, which usually means an underactive thyroid. It can slow metabolism and cause tiredness.',
         explain_low='Your TSH is low, which can mean an overactive thyroid. Please discuss it with your doctor.', about='A signal from your brain telling the thyroid how hard to work. High usually means the thyroid is slow.', 
         source='American Thyroid Association'),
    Test('creatinine', 'Creatinine (kidney)', 'mg/dL', (r'creatinine(?!\s*(clearance|kinase|ratio))', r's\.?\s*creat', r'kreatinin'), (0.1, 20),
         {'female': (0.5, 1.1), 'male': (0.7, 1.3), 'any': (0.5, 1.3)}, convert={'umol/l': 1 / 88.4, 'µmol/l': 1 / 88.4}, urgent=(None, 4), soon=(None, 2), high_rule='kidney',
         exclude=(r'urine', r'ratio', r'clearance', r'kinase'),
         explain_high='Your creatinine is above normal, which can mean your kidneys are under strain. Your doctor should review this.', explain_low='Your creatinine is a little low, which usually just means less muscle. It is rarely a concern.', 
         about='A waste product from your muscles that healthy kidneys filter out.', 
         source='KDIGO 2024 chronic kidney disease guideline'),
    Test('uric_acid', 'Uric acid', 'mg/dL', (r'uric\s+acid', r'urate'), (0.5, 25),
         {'female': (2.4, 6.0), 'male': (3.4, 7.0), 'any': (2.4, 7.0)}, convert={'umol/l': 1 / 59.48, 'µmol/l': 1 / 59.48}, soon=(None, 10), high_rule='uric_acid',
         explain_high='Your uric acid is high, which can cause gout (painful joints) and kidney stones.', explain_low='Your uric acid is a little low, which is rarely a concern.', 
         about='A waste product from breaking down purines (found in red meat, some seafood and alcohol).', foods=('cherries', 'curd', 'cucumber'), 
         source='ACR 2020 gout guideline'),
    Test('alt', 'ALT (liver)', 'U/L', (r'\balt\b', r'sgpt', r'alanine\s+(amino)?transaminase', r'alanine\s+aminotransferase'), (1, 5000),
         {'female': (None, 25), 'male': (None, 33), 'any': (None, 33)}, soon=(None, 200), high_rule='liver',
         explain_high='Your ALT (a liver enzyme) is raised. The most common cause is a fatty liver, which improves with weight loss and activity.', about='A liver enzyme. When the liver is irritated, for example by fat building up in it, more of it leaks into the blood.', foods=('oats', 'salad', 'green tea'), 
         source='ACG clinical guideline on abnormal liver tests (2017)'),
    Test('ast', 'AST (liver)', 'U/L', (r'\bast\b', r'sgot', r'aspartate\s+(amino)?transaminase', r'aspartate\s+aminotransferase'), (1, 5000),
         {'any': (None, 40)}, soon=(None, 200), high_rule='liver', exclude=(r'ratio', r'alt\s*/'),
         explain_high='Your AST (a liver enzyme) is raised.', about='An enzyme found in the liver and muscles. Hard exercise can raise it for a day or two.', 
         source='Common laboratory reference interval'),
    Test('potassium', 'Potassium', 'mmol/L', (r'potassium', r'\bk\+?(?![\w/+])(?!\s*/)'), (1, 10),
         {'any': (3.5, 5.1)}, convert={'meq/l': 1.0}, urgent=(3.0, 6.0),
         explain_high='Your potassium is outside the normal range.', explain_low='Your potassium is outside the normal range.', about='A salt your heart, nerves and muscles need to work properly.', 
         source='Common laboratory reference interval'),
    Test('sodium', 'Sodium', 'mmol/L', (r'sodium', r'\bna\+?(?![\w/+])(?!\s*/)'), (90, 200),
         {'any': (135, 145)}, convert={'meq/l': 1.0}, urgent=(125, 155),
         explain_high='Your sodium is outside the normal range.', explain_low='Your sodium is outside the normal range.', about="The main salt in your blood, which keeps your body's water in balance.", 
         source='Common laboratory reference interval'),
    Test('egfr', 'eGFR (kidney filtering)', 'mL/min/1.73m²', (r'\begfr\b', r'estimated\s+(glomerular\s+filtration\s+rate|gfr)'), (2, 200),
         {'any': (60, None)}, convert={'ml/min/1.73m2': 1.0, 'ml/min/1.73 m2': 1.0, 'ml/min/1.73 m²': 1.0, 'ml/min/1.73m': 1.0, 'ml/min': 1.0},
         urgent=(15, None), soon=(30, None), low_rule='kidney', exclude=(r'ratio',),
         explain_low='Your eGFR, how well your kidneys filter, is below 60. Your doctor should review this, and your plan keeps protein and salt moderate.',
         about='An estimate of how well your kidneys filter your blood, worked out from your creatinine, age and sex.', 
         source='KDIGO 2024 chronic kidney disease guideline'),
    # ---- Phase 18: a full blood count, the rest of the liver, kidney, thyroid and mineral panels, iron, folate and CRP ------------
    Test('glucose_random', 'Random glucose', 'mg/dL', (r'random\s+(blood\s+)?(sugar|glucose)', r'\brbs\b', r'glucose[\s,-]*random'), (20, 1000),
         {'any': (70, 139)}, convert={'mmol/l': 18.0}, urgent=(54, 300), soon=(None, 200), high_rule='sugar', low_rule='glucose_low', exclude=(r'average',),
         explain_high='Your sugar at a random time of day is above normal. A fasting test or HbA1c tells more.', explain_low='Your sugar is low.',
         about='The sugar in your blood at whatever time the sample was taken, whether or not you had eaten.', foods=('oats', 'chana', 'curd', 'salad'),
         source='ADA Standards of Care in Diabetes 2025'),
    Test('vldl', 'VLDL cholesterol', 'mg/dL', (r'\bvldl\b', r'very\s+low\s+density\s+lipoprotein'), (1, 1000),
         {'any': (None, 30)}, convert={'mmol/l': 38.67}, high_rule='triglycerides', exclude=(r'ratio',),
         explain_high='Your VLDL is above normal. It rises and falls with your triglycerides.',
         about='A carrier of fat (mostly triglycerides) in your blood, usually worked out from your triglycerides.', foods=('walnuts', 'flaxseed', 'fish'),
         source='NCEP ATP III'),
    Test('non_hdl', 'Non-HDL cholesterol', 'mg/dL', (r'non[\s-]*hdl',), (20, 800),
         {'any': (None, 129)}, convert={'mmol/l': 38.67}, high_rule='cholesterol', exclude=(r'ratio',),
         explain_high='Your non-HDL cholesterol, all the cholesterol that can clog arteries, is above the healthy level.',
         about='Your total cholesterol minus the good HDL: all the kinds that can clog arteries.', foods=('oats', 'almonds', 'flaxseed'),
         source='NCEP ATP III; ACC/AHA 2018 cholesterol guideline'),
    Test('wbc', 'White blood cells', '10³/µL', (r'total\s+(leu[ck]ocyte|wbc|w\.b\.c\.?)\s*(count)?', r'\btlc\b', r'\bwbc\b(\s*count)?', r'white\s+(blood\s+)?cells?(\s+count)?', r'leu[ck]ocytes?(\s+count)?'),
         (0.1, 500), {'any': (4.0, 11.0)}, convert={'/ul': 0.001, '10^9/l': 1.0}, urgent=(1.0, 30), soon=(3.0, 20), counts=True, exclude=(r'urine', r'/hpf', r'differential', r'esterase'),
         explain_high='Your white blood cells are raised. This is most often a sign that your body is fighting an infection.',
         explain_low='Your white blood cells are low, so you may catch infections more easily. Your doctor should review this.',
         about='The cells that fight infection.', source='Common laboratory reference interval'),
    Test('rbc', 'Red blood cells', '10⁶/µL', (r'total\s+rbc(\s+count)?', r'\brbc\b(\s*count)?', r'red\s+(blood\s+)?cells?\s+count', r'erythrocyte\s+count', r'\brbc\s+count'),
         (0.5, 10), {'female': (3.8, 5.2), 'male': (4.5, 5.9), 'any': (3.8, 5.9)}, convert={'10^12/l': 1.0, '/ul': 0.000001}, counts=True,
         exclude=(r'nucleated', r'distribution', r'morpholog', r'urine', r'/hpf', r'\brdw'),
         explain_high='Your red cell count is above normal. This can happen when you are short of water; ask your doctor.',
         explain_low='Your red cell count is low, which often goes with low haemoglobin.',
         about='How many red blood cells, which carry oxygen, are in your blood.', foods=('spinach', 'rajma', 'chana', 'ragi'),
         source='Common laboratory reference interval'),
    Test('hematocrit', 'Haematocrit (PCV)', '%', (r'ha?ematocrit', r'\bpcv\b', r'packed\s+cell\s+volume', r'\bhct\b'), (10, 75),
         {'female': (36, 46), 'male': (40, 50), 'any': (36, 50)}, exclude=(r'urine',),
         explain_high='Your haematocrit is above normal. Being short of water can raise it.', explain_low='Your haematocrit is low, which often goes with low haemoglobin.',
         about='How much of your blood is made of red blood cells.', foods=('spinach', 'rajma', 'ragi'), source='Common laboratory reference interval'),
    Test('mcv', 'MCV (red cell size)', 'fL', (r'\bmcv\b', r'mean\s+(corpuscular|cell)\s+volume'), (40, 160),
         {'any': (80, 100)},
         explain_high='Your red cells are larger than usual, which can happen when vitamin B12 or folate is low.',
         explain_low='Your red cells are smaller than usual, which most often happens when iron is low.',
         about='The average size of your red blood cells. It hints at why haemoglobin might be low.', source='Common laboratory reference interval'),
    Test('platelets', 'Platelets', '10³/µL', (r'platelets?\s*count', r'platelets?', r'\bplt\b', r'thrombocytes?(\s+count)?'), (1, 3000),
         {'any': (150, 450)}, convert={'/ul': 0.001, 'lakh/ul': 100.0, '10^9/l': 1.0}, urgent=(20, 1000), soon=(100, 600), counts=True,
         exclude=(r'mean\s+platelet', r'\bmpv\b', r'\bpdw\b', r'plateletcrit', r'\bpct\b', r'distribution', r'large', r'aggregat', r'adequate'),
         explain_high='Your platelets are raised. Infection, inflammation or low iron can do this; ask your doctor.',
         explain_low='Your platelets are low, so you may bruise or bleed more easily. Your doctor should review this.',
         about='Tiny cells that help your blood clot when you are cut.', source='Common laboratory reference interval'),
    Test('bilirubin', 'Bilirubin (total)', 'mg/dL', (r'(total\s+)?bilirubin(\s*[,(-]?\s*total\)?)?', r'\bt\.?\s*bil\b'), (0.05, 40),
         {'any': (None, 1.2)}, convert={'umol/l': 1 / 17.1, 'µmol/l': 1 / 17.1}, urgent=(None, 15), soon=(None, 3),
         exclude=(r'direct', r'indirect', r'conjugated', r'unconjugated', r'urine', r'neonatal'),
         explain_high='Your bilirubin is raised. A small rise is common and often harmless (Gilbert syndrome), but your doctor should look at it with your other liver tests.',
         about='A yellow pigment made when old red blood cells break down. The liver clears it.', source='ACG clinical guideline on abnormal liver tests (2017)'),
    Test('albumin', 'Albumin', 'g/dL', (r'(serum\s+)?albumin',), (0.5, 8),
         {'any': (3.5, 5.0)}, convert={'g/l': 0.1}, soon=(2.5, None),
         exclude=(r'micro', r'ratio', r'a\s*/\s*g', r'urine', r'creatinine'),
         explain_low='Your albumin is low. It can come from not eating enough protein, or from liver or kidney problems; ask your doctor.',
         explain_high='Your albumin is a little high, which usually means you were short of water.',
         about='The main protein in your blood, made by the liver. It shows how well nourished you are.', foods=('dal', 'paneer', 'egg', 'curd'),
         source='Common laboratory reference interval'),
    Test('total_protein', 'Total protein', 'g/dL', (r'total\s+proteins?', r'proteins?\s*,?\s*total', r'serum\s+proteins?'), (2, 15),
         {'any': (6.0, 8.3)}, convert={'g/l': 0.1}, exclude=(r'urine', r'24\s*h', r'ratio', r'creatinine'),
         explain_low='Your total protein is low. Eating enough protein matters; your doctor may check your liver and kidneys.',
         explain_high='Your total protein is above normal; ask your doctor.',
         about='All the protein in your blood: albumin plus the globulins that help fight infection.', foods=('dal', 'paneer', 'egg'),
         source='Common laboratory reference interval'),
    Test('alp', 'Alkaline phosphatase (ALP)', 'U/L', (r'alkaline\s+phosphatase', r'\balp\b', r'\bs\.?\s*alk'), (5, 5000),
         {'any': (40, 130)}, soon=(None, 500),
         explain_high='Your ALP is raised. It comes from the liver and bones; growing teenagers and pregnant women have more.',
         explain_low='Your ALP is a little low, which is rarely a concern on its own.', 
         about='An enzyme from the liver and bones.', source='Common laboratory reference interval'),
    Test('ggt', 'GGT (liver)', 'U/L', (r'\bggt\b', r'\bggtp\b', r'gamma[\s-]*(glutamyl|gt\b)'), (1, 3000),
         {'female': (None, 38), 'male': (None, 55), 'any': (None, 55)}, soon=(None, 300), high_rule='liver',
         explain_high='Your GGT, a liver enzyme, is raised. Alcohol and a fatty liver are the most common causes.',
         about='A liver enzyme that rises with alcohol and a fatty liver.', foods=('oats', 'salad', 'green tea'),
         source='ACG clinical guideline on abnormal liver tests (2017)'),
    Test('urea', 'Urea', 'mg/dL', (r'(blood\s+|serum\s+)?urea(?!\s*nitrogen)',), (2, 500),
         {'any': (15, 45)}, convert={'mmol/l': 6.006}, soon=(None, 100), exclude=(r'nitrogen', r'\bbun\b', r'ratio', r'urine', r'breath'),
         explain_high='Your urea is above normal. Not drinking enough water or a lot of protein can raise it; your doctor will look at it with your creatinine.',
         explain_low='Your urea is a little low, which is usually not a concern.',
         about='A waste product from breaking down protein, filtered out by your kidneys.', source='Common laboratory reference interval'),
    Test('bun', 'Blood urea nitrogen (BUN)', 'mg/dL', (r'\bbun\b', r'(blood\s+)?urea\s+nitrogen'), (1, 250),
         {'any': (7, 20)}, convert={'mmol/l': 2.801}, soon=(None, 50), exclude=(r'ratio', r'/\s*creat'),
         explain_high='Your BUN is above normal. Not drinking enough water or a lot of protein can raise it; your doctor will look at it with your creatinine.',
         explain_low='Your BUN is a little low, which is usually not a concern.',
         about='The nitrogen part of urea, a waste product your kidneys filter out.', source='Common laboratory reference interval'),
    Test('t3', 'T3 (thyroid)', 'ng/dL', (r'(total\s+)?\bt3\b', r'(total\s+)?tri[\s-]*iodothyronine'), (10, 1000),
         {'any': (80, 200)}, convert={'nmol/l': 65.1}, exclude=(r'free', r'\bft3\b', r'uptake', r'reverse'),
         explain_high='Your T3 is above normal; your doctor will read it together with your TSH.', explain_low='Your T3 is below normal; your doctor will read it together with your TSH.',
         about='One of the two thyroid hormones that set how fast your body uses energy.', source='American Thyroid Association'),
    Test('t4', 'T4 (thyroid)', 'µg/dL', (r'(total\s+)?\bt4\b', r'(total\s+)?thyroxine'), (0.5, 30),
         {'any': (5.0, 12.0)}, convert={'nmol/l': 0.0777}, exclude=(r'free', r'\bft4\b'),
         explain_high='Your T4 is above normal; your doctor will read it together with your TSH.', explain_low='Your T4 is below normal; your doctor will read it together with your TSH.',
         about='The main hormone your thyroid makes.', source='American Thyroid Association'),
    Test('free_t4', 'Free T4 (thyroid)', 'ng/dL', (r'\bft4\b', r'free\s+t4', r'free\s+thyroxine'), (0.1, 10),
         {'any': (0.8, 1.8)}, convert={'pmol/l': 0.0777},
         explain_high='Your free T4 is above normal; your doctor will read it together with your TSH.', explain_low='Your free T4 is below normal; your doctor will read it together with your TSH.',
         about='The part of T4 that is free to work in your body.', source='American Thyroid Association'),
    Test('calcium', 'Calcium', 'mg/dL', (r'(total\s+|serum\s+)?calcium',), (2, 20),
         {'any': (8.5, 10.5)}, convert={'mmol/l': 4.008}, urgent=(6.5, 13), soon=(7.5, 12), exclude=(r'ionis', r'ioniz', r'urine', r'24\s*h', r'score'),
         explain_high='Your calcium is above normal. Your doctor should review this.', explain_low='Your calcium is below normal. Your doctor will check it with your vitamin D and albumin.',
         about='The mineral for bones and teeth. It also helps muscles and nerves work.', source='Common laboratory reference interval'),
    Test('magnesium', 'Magnesium', 'mg/dL', (r'magnesium',), (0.3, 10),
         {'any': (1.7, 2.4)}, convert={'mmol/l': 2.431}, soon=(1.2, 4), exclude=(r'urine',),
         explain_high='Your magnesium is above normal; ask your doctor.', explain_low='Your magnesium is low. Nuts, seeds, whole grains and green vegetables have plenty.',
         about='A mineral your muscles, nerves and heart rhythm need.', foods=('almonds', 'pumpkin seeds', 'spinach', 'banana'),
         source='Common laboratory reference interval'),
    Test('phosphorus', 'Phosphorus', 'mg/dL', (r'(inorganic\s+)?phosph(orus|ate)(?!\s*ase)', r'\bphos\b'), (0.3, 20),
         {'any': (2.5, 4.5)}, convert={'mmol/l': 3.097}, exclude=(r'alkaline', r'phosphatase', r'urine'),
         explain_high='Your phosphorus is above normal; your doctor will look at it with your kidney tests.', explain_low='Your phosphorus is below normal; ask your doctor.',
         about='A mineral that works with calcium to build bones.', source='Common laboratory reference interval'),
    Test('chloride', 'Chloride', 'mmol/L', (r'chlorides?', r'\bcl-'), (50, 160),
         {'any': (98, 107)}, convert={'meq/l': 1.0}, exclude=(r'urine', r'sweat'),
         explain_high='Your chloride is outside the normal range.', explain_low='Your chloride is outside the normal range.',
         about='A salt that works with sodium to keep your body\'s water and acid in balance.', source='Common laboratory reference interval'),
    Test('iron', 'Iron (serum)', 'µg/dL', (r'(serum\s+)?iron(?!\s*(binding|saturation|deficiency|studies|profile))',), (5, 1000),
         {'female': (50, 170), 'male': (65, 175), 'any': (50, 175)}, convert={'umol/l': 5.585, 'µmol/l': 5.585}, low_rule='iron',
         exclude=(r'binding', r'tibc', r'uibc', r'saturation', r'deficiency', r'studies', r'profile'),
         explain_low='Your blood iron is low. Your doctor will read it with your ferritin and haemoglobin.', explain_high='Your blood iron is above normal; ask your doctor.',
         about='The iron moving around in your blood right now. It changes through the day, so ferritin tells more.', foods=('spinach', 'rajma', 'chana', 'ragi', 'egg'),
         source='Common laboratory reference interval'),
    Test('folate', 'Folate', 'ng/mL', (r'folate', r'folic\s+acid', r'vitamin\s*b\s*-?\s*9\b'), (0.3, 50),
         {'any': (4.0, None)}, convert={'nmol/l': 0.4413}, exclude=(r'red\s+cell', r'\brbc\b'),
         explain_low='Your folate is low. Dal, chana, rajma and green leafy vegetables are rich in it; pregnant women need more.',
         about='A B vitamin you need to make new cells, especially in pregnancy.', foods=('spinach', 'moong dal', 'chana', 'rajma'),
         source='WHO serum folate guideline (2015)'),
    Test('crp', 'CRP (inflammation)', 'mg/L', (r'\bhs[\s-]*crp\b', r'\bcrp\b', r'c[\s-]*reactive\s+protein'), (0.01, 500),
         {'any': (None, 5)}, convert={'mg/dl': 10.0}, soon=(None, 50),
         explain_high='Your CRP is raised, which means there is inflammation somewhere in your body, for example from an infection. Your doctor will look for the cause.',
         about='A protein your liver makes when there is inflammation in the body.', source='Common laboratory reference interval'),
)
BY_CODE = {t.code: t for t in TESTS}


def normal_range(test: Test, sex: str):
    return test.normal.get(sex) or test.normal.get('any') or next(iter(test.normal.values()))


COUNT_PREFIX = (('thousands', '10^3'), ('thousand', '10^3'), ('thou', '10^3'), ('k', '10^3'), ('lakhs', 'lakh'), ('lacs', 'lakh'), ('lac', 'lakh'),
                ('millions', '10^6'), ('million', '10^6'), ('mill', '10^6'), ('mil', '10^6'), ('cells', ''), ('cell', ''))


def unit_key(unit: str) -> str:
    """One spelling per unit: 'x 10³ / cu mm' and '10^3/µL' are the same thing, as are mcg and µg."""
    u = re.sub(r'\s+', '', unit.lower()).replace('μ', 'µ').replace('mcg', 'ug').replace('µ', 'u').replace('×', 'x')
    u = u.replace('³', '^3').replace('⁶', '^6').replace('⁹', '^9').replace('¹²', '^12').replace('²', '2')
    u = re.sub(r'^x', '', u)
    u = re.sub(r'^10[*e^]?(12|9|6|3)/', r'10^\1/', u)
    for word, short in COUNT_PREFIX:
        if u.startswith(word + '/'):
            u = short + u[len(word):]
            break
    return re.sub(r'/(cumm|cu\.?mm|cmm|mm3|mm\^3)$', '/ul', u)


def to_canonical(test: Test, value: float, unit: str | None):
    """The value in the test's own unit, or None when the unit can't be converted."""
    if not unit:
        return value
    u = unit_key(unit)
    if u == unit_key(test.unit):
        return value
    for other, factor in test.convert.items():
        if u == unit_key(other):
            if isinstance(factor, tuple):   # a change of scale, not only of unit (HbA1c in mmol/mol to %)
                return tidy(value * factor[0] + factor[1])
            return tidy(value * factor)
    return None


def tidy(x: float) -> float:
    """A converted value as a lab would print it: 3 significant figures under 100 (6.177 -> 6.18), one decimal above (216.55 -> 216.6)."""
    if x == 0 or abs(x) >= 100:
        return round(x, 1)
    from math import floor, log10
    return round(x, 2 - floor(log10(abs(x))))
