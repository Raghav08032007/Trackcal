"""Reading values from lab report text in the layouts Indian labs print, and from a real PDF."""
import pytest

from services import lab_parse

TABULAR = """
PATIENT NAME : XXXXX            AGE/SEX : 34 Y / F
Sample Type : Fasting Blood     Collected : 02/11/2026
TEST NAME                         RESULT     UNIT      BIOLOGICAL REF. INTERVAL
GLYCOSYLATED HAEMOGLOBIN (HbA1c)  6.2        %         4.0 - 5.6
Estimated Average Glucose (eAG)   131        mg/dL
GLUCOSE, FASTING (F)              112        mg/dL     70 - 100
LIPID PROFILE
CHOLESTEROL, TOTAL                228        mg/dL     < 200
TRIGLYCERIDES                     190        mg/dL     < 150
HDL CHOLESTEROL                   38         mg/dL     > 40
LDL CHOLESTEROL, DIRECT           158        mg/dL     < 100
VLDL                              38         mg/dL     < 30
LDL / HDL RATIO                   4.2               < 3.5
HAEMOGLOBIN                       10.8       g/dL      12.0 - 15.5
VITAMIN D, 25-HYDROXY             14.6       ng/mL     30 - 100
VITAMIN B12                       182        pg/mL     211 - 911
THYROID STIMULATING HORMONE (TSH) 5.82       µIU/mL    0.27 - 4.20
"""

COLON = """
Hemoglobin : 13.9 g/dl (13.0 - 17.0)
S. Creatinine : 1.1 mg/dl (0.7-1.3)
Uric Acid : 7.9 mg/dl (3.4 - 7.0)
SGPT (ALT) : 64 U/L (Upto 45)
SGOT (AST) : 41 U/L (Upto 40)
Ferritin : 22 ng/ml (30 - 400)
"""

SI_AND_SPLIT = """
Fasting Plasma Glucose
6.1 mmol/L 3.9 - 5.5
Total Cholesterol 5.9 mmol/L
Vitamin D (25-OH) 50 nmol/L 75 - 250
Potassium 4.2 mmol/L 3.5 - 5.1
"""

INTERPRETATION = """
LDL CHOLESTEROL  142 mg/dL
Interpretation:
Optimal < 100
Near optimal 100 - 129
HbA1c  5.4 %
Below 5.7 Normal
5.7 - 6.4 Prediabetes
"""


def by_code(text):
    return {r['code']: r for r in lab_parse.parse_text(text)}


def test_tabular_report():
    r = by_code(TABULAR)
    assert r['hba1c']['value'] == 6.2 and (r['hba1c']['ref_low'], r['hba1c']['ref_high']) == (4.0, 5.6)
    assert r['glucose_fasting']['value'] == 112 and r['glucose_fasting']['ref_high'] == 100
    assert r['cholesterol']['value'] == 228 and r['cholesterol']['ref_high'] == 200
    assert r['triglycerides']['value'] == 190
    assert r['hdl']['value'] == 38 and r['hdl']['ref_low'] == 40
    assert r['ldl']['value'] == 158 and r['ldl']['ref_high'] == 100       # not the VLDL or the ratio
    assert r['hemoglobin']['value'] == 10.8 and (r['hemoglobin']['ref_low'], r['hemoglobin']['ref_high']) == (12.0, 15.5)
    assert r['vitamin_d']['value'] == 14.6                                 # not the 25 in "25-HYDROXY"
    assert r['vitamin_b12']['value'] == 182 and r['vitamin_b12']['ref_low'] == 211
    assert r['tsh']['value'] == 5.82 and r['tsh']['ref_high'] == 4.2
    assert 'glucose_pp' not in r                                          # "Estimated Average Glucose" is not a glucose test


def test_colon_and_upto_layout():
    r = by_code(COLON)
    assert r['hemoglobin']['value'] == 13.9 and r['creatinine']['value'] == 1.1
    assert r['uric_acid']['value'] == 7.9 and r['uric_acid']['ref_high'] == 7.0
    assert r['alt']['value'] == 64 and r['alt']['ref_high'] == 45
    assert r['ast']['value'] == 41 and r['ferritin']['value'] == 22


def test_si_units_are_converted_and_values_on_the_next_line_are_found():
    r = by_code(SI_AND_SPLIT)
    assert r['glucose_fasting']['value'] == pytest.approx(109.8) and r['glucose_fasting']['ref_high'] == pytest.approx(99)
    assert r['cholesterol']['value'] == pytest.approx(228.2, abs=0.2)
    assert r['vitamin_d']['value'] == 20 and r['vitamin_d']['ref_low'] == 30
    assert r['potassium']['value'] == 4.2


def test_interpretation_tables_do_not_replace_the_result():
    r = by_code(INTERPRETATION)
    assert r['ldl']['value'] == 142 and r['hba1c']['value'] == 5.4


def test_misreads_and_non_results_are_dropped():
    r = by_code('Sample type: Fasting\nHaemoglobin 145 g/dL\nHbA1c pending\nTSH 3.1 mIU/L')
    assert 'hemoglobin' not in r and 'hba1c' not in r and 'glucose_fasting' not in r
    assert r['tsh']['value'] == 3.1
    assert lab_parse.parse_text('') == []


def _pdf(lines):
    """A small real PDF with text, built by hand so the test needs no PDF writer."""
    content = 'BT /F1 10 Tf 40 800 Td 14 TL ' + ' '.join(f'({l.replace("(", "[").replace(")", "]")}) Tj T*' for l in lines) + ' ET'
    objects = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
               f'<< /Length {len(content)} >>\nstream\n{content}\nendstream', '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    out, offsets = '%PDF-1.4\n', []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out.encode('latin-1')))
        out += f'{n} 0 obj\n{body}\nendobj\n'
    xref = len(out.encode('latin-1'))
    out += f'xref\n0 {len(objects) + 1}\n0000000000 65535 f \n' + ''.join(f'{o:010d} 00000 n \n' for o in offsets)
    out += f'trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'
    return out.encode('latin-1')


def test_a_real_pdf_is_read():
    text = lab_parse.pdf_text(_pdf(['HbA1c 6.8 % 4.0 - 5.6', 'LDL Cholesterol 171 mg/dL < 100', 'Hemoglobin 11.2 g/dL 12.0 - 15.5']))
    r = by_code(text)
    assert r['hba1c']['value'] == 6.8 and r['ldl']['value'] == 171 and r['hemoglobin']['value'] == 11.2


# ---- Phase 18: blood counts, the rest of the common panels, and the 20-report benchmark -----------------------------------------

COUNTS = """
Total Leucocyte Count (TLC)   7,500     /cumm          4,000 - 11,000
RBC Count                     4.85      million/cumm   4.5 - 5.5
Platelet Count                2,50,000  /cumm          1,50,000 - 4,10,000
WBC                           6.9       x10^3/uL       4.0 - 11.0
Mean Platelet Volume          9.8       fL             6.5 - 12.0
"""


def test_blood_counts_in_every_unit_labs_print():
    r = by_code(COUNTS)
    assert r['wbc']['value'] == 7.5 and (r['wbc']['ref_low'], r['wbc']['ref_high']) == (4.0, 11.0)   # the first white count wins
    assert r['rbc']['value'] == 4.85 and r['platelets']['value'] == 250 and r['platelets']['ref_low'] == 150
    assert by_code('Platelets 1.12 lakhs/cumm 1.5 - 4.1')['platelets']['value'] == 112
    assert by_code('Platelets 231 x10^9/L 150 - 400')['platelets']['value'] == 231
    assert by_code('Red cell count 4.95 x10^12/L')['rbc']['value'] == 4.95
    assert by_code('White cell count 6.2 x 10³/µL')['wbc']['value'] == 6.2    # not the 10 or the 3 of the unit


def test_a_count_without_a_unit_is_read_only_when_it_cannot_be_mistaken():
    assert by_code('WBC 7500')['wbc']['value'] == 7.5                     # only thousands per µL makes sense
    assert by_code('Platelets 2.5 1.5 - 4.5')['platelets']['value'] == 250    # the printed range says lakhs
    assert 'platelets' not in by_code('Platelet count 2.5')               # 2.5 lakh, or a dangerous 2.5 thousand: ask instead


def test_ifcc_hba1c_decimal_commas_and_the_year_in_an_equation_name():
    assert by_code('HbA1c 48 mmol/mol')['hba1c']['value'] == pytest.approx(6.5, abs=0.05)
    assert by_code('Hämoglobin 13,5 g/dl 12,0 - 16,0')['hemoglobin']['value'] == 13.5
    assert by_code('eGFR (CKD-EPI 2021)\n78 mL/min/1.73m² > 60')['egfr']['value'] == 78
    assert 'potassium' not in by_code('WBC 6.9 K/uL 4.0 - 11.0') and by_code('WBC 6.9 K/uL')['wbc']['value'] == 6.9


def test_look_alike_tests_are_not_read_as_the_real_one():
    r = by_code("""Bilirubin, Direct 0.4 mg/dL
Bilirubin, Total 1.6 mg/dL 0.3 - 1.2
TIBC 412 ug/dL 250 - 450
Iron, Serum 42 ug/dL 50 - 170
Calcium, Ionised 1.18 mmol/L
Calcium, Total 8.9 mg/dL 8.6 - 10.3
Alkaline Phosphatase 96 U/L 40 - 129
Phosphorus, Inorganic 3.4 mg/dL 2.5 - 4.5
Triglycerides (fasting) 150 mg/dL < 150
Free T4 1.1 ng/dL 0.8 - 1.8
T4, Total 7.2 ug/dL 5.0 - 12.0""")
    assert r['bilirubin']['value'] == 1.6 and r['iron']['value'] == 42 and r['calcium']['value'] == 8.9
    assert r['alp']['value'] == 96 and r['phosphorus']['value'] == 3.4 and 'glucose_fasting' not in r
    assert r['free_t4']['value'] == 1.1 and r['t4']['value'] == 7.2


def test_the_twenty_report_benchmark_reads_98_percent_and_never_a_wrong_number():
    from scripts.lab_report_bench import REPORTS, pdf_of, score
    correct = values = wrong = 0
    for report in REPORTS:
        s = score(report, lab_parse.parse_text(lab_parse.pdf_text(pdf_of(report))))
        correct, values, wrong = correct + s['correct'], values + s['values'], wrong + len(s['wrong']) + len(s['extra'])
    assert len(REPORTS) == 20 and values >= 120
    assert correct / values >= 0.98 and wrong == 0
