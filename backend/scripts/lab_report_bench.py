"""How accurately TrackCal reads blood reports (Phase 18).

20 sample reports in the layouts labs really print: Indian tables, colon lists, values on the next line, the range before the result,
the unit before the value, H/L flags, SI units (mmol/L, µmol/L, g/L, 10^9/L), Indian counts (2,50,000 /cumm, lakhs), European
decimal commas, interpretation tables printed before the result, and look-alike tests that must not be read (TIBC, ionised calcium,
direct bilirubin, eAG, A/G ratio). Every value's true result is written by hand in the test's standard unit.

  python scripts/lab_report_bench.py            PDFs, read on our own server (free, no network)
  python scripts/lab_report_bench.py --photo    also photos of the same pages through the AI reader (OPENROUTER_API_KEY; a few cents)
  --out DIR                                     where to write the PDFs, photos and results (default: a temporary folder)

A value is correct when it is read within 1% (or 0.05) of the truth. A value read for a test that is not on the report, or read
wrongly, counts against the score: a wrong number is worse than a missing one, which the person simply types.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services import lab_parse  # noqa: E402

PATIENT = ['Patient: SAMPLE PATIENT          Age/Sex: 41 Y / {sex}', 'Ref. by: SELF          Sample collected: 12/11/2026 08:10',
           'Lab ID: 0000{n}          Reported: 12/11/2026 17:42']

# (label, value as printed, unit, range as printed, code, true value in the standard unit). code None: must not be read.
R = tuple


def table(rows):
    return [[a, b, c, d] for a, b, c, d, *_ in rows]


REPORTS = [
    dict(title='Complete blood count', style='table', sex='F', rows=[
        R(('Haemoglobin', '10.6', 'g/dL', '12.0 - 15.5', 'hemoglobin', 10.6)),
        R(('Total Leucocyte Count (TLC)', '7,800', '/cumm', '4,000 - 11,000', 'wbc', 7.8)),
        R(('RBC Count', '4.12', 'million/cumm', '3.8 - 4.8', 'rbc', 4.12)),
        R(('Packed Cell Volume (PCV)', '33.9', '%', '36 - 46', 'hematocrit', 33.9)),
        R(('MCV', '78.4', 'fL', '83 - 101', 'mcv', 78.4)),
        R(('MCH', '25.7', 'pg', '27 - 32', None, None)),
        R(('MCHC', '31.3', 'g/dL', '31.5 - 34.5', None, None)),
        R(('RDW-CV', '15.8', '%', '11.6 - 14.0', None, None)),
        R(('Platelet Count', '2,85,000', '/cumm', '1,50,000 - 4,10,000', 'platelets', 285)),
        R(('Mean Platelet Volume (MPV)', '9.6', 'fL', '6.5 - 12.0', None, None)),
        R(('Neutrophils', '62', '%', '40 - 80', None, None)),
        R(('Lymphocytes', '30', '%', '20 - 40', None, None))]),
    dict(title='Lipid profile', style='table', sex='M', rows=[
        R(('Cholesterol, Total', '232', 'mg/dL', '< 200', 'cholesterol', 232)),
        R(('Triglycerides', '212', 'mg/dL', '< 150', 'triglycerides', 212)),
        R(('HDL Cholesterol', '36', 'mg/dL', '> 40', 'hdl', 36)),
        R(('LDL Cholesterol (Calculated)', '153.6', 'mg/dL', '< 100', 'ldl', 153.6)),
        R(('VLDL Cholesterol', '42.4', 'mg/dL', '< 30', 'vldl', 42.4)),
        R(('Non-HDL Cholesterol', '196', 'mg/dL', '< 130', 'non_hdl', 196)),
        R(('Chol / HDL Ratio', '6.4', '', '3.5 - 5.0', None, None)),
        R(('LDL / HDL Ratio', '4.3', '', '1.5 - 3.5', None, None))]),
    dict(title='Liver function test', style='colon', sex='M', rows=[
        R(('Bilirubin, Total', '1.6', 'mg/dL', '0.3 - 1.2', 'bilirubin', 1.6)),
        R(('Bilirubin, Direct', '0.4', 'mg/dL', '0.0 - 0.3', None, None)),
        R(('Bilirubin, Indirect', '1.2', 'mg/dL', '0.2 - 0.8', None, None)),
        R(('SGOT (AST)', '48', 'U/L', '5 - 40', 'ast', 48)),
        R(('SGPT (ALT)', '71', 'U/L', '7 - 45', 'alt', 71)),
        R(('SGOT / SGPT Ratio', '0.68', '', '', None, None)),
        R(('Alkaline Phosphatase', '96', 'U/L', '40 - 129', 'alp', 96)),
        R(('GGTP', '88', 'U/L', '8 - 61', 'ggt', 88)),
        R(('Total Protein', '7.2', 'g/dL', '6.4 - 8.3', 'total_protein', 7.2)),
        R(('Albumin', '4.3', 'g/dL', '3.5 - 5.2', 'albumin', 4.3)),
        R(('Globulin', '2.9', 'g/dL', '2.0 - 3.5', None, None)),
        R(('A/G Ratio', '1.48', '', '1.1 - 2.2', None, None))]),
    dict(title='Kidney function test', style='nextline', sex='F', rows=[
        R(('Urea', '38', 'mg/dL', '17 - 43', 'urea', 38)),
        R(('Blood Urea Nitrogen (BUN)', '17.8', 'mg/dL', '7 - 20', 'bun', 17.8)),
        R(('Creatinine', '0.92', 'mg/dL', '0.55 - 1.02', 'creatinine', 0.92)),
        R(('eGFR (CKD-EPI 2021)', '78', 'mL/min/1.73m²', '> 60', 'egfr', 78)),
        R(('BUN / Creatinine Ratio', '19.3', '', '10 - 20', None, None)),
        R(('Uric Acid', '6.8', 'mg/dL', '2.6 - 6.0', 'uric_acid', 6.8)),
        R(('Sodium (Na+)', '139', 'mmol/L', '136 - 145', 'sodium', 139)),
        R(('Potassium (K+)', '4.6', 'mmol/L', '3.5 - 5.1', 'potassium', 4.6)),
        R(('Chloride (Cl-)', '103', 'mmol/L', '98 - 107', 'chloride', 103))]),
    dict(title='Thyroid profile', style='range_first', sex='F', rows=[
        R(('T3, Total', '96', 'ng/dL', '80 - 200', 't3', 96)),
        R(('T4, Total', '6.1', 'µg/dL', '5.1 - 14.1', 't4', 6.1)),
        R(('TSH (3rd generation)', '7.85', 'µIU/mL', '0.27 - 4.20', 'tsh', 7.85)),
        R(('Free T4', '0.92', 'ng/dL', '0.93 - 1.70', 'free_t4', 0.92))]),
    dict(title='Diabetes panel', style='table_flag', sex='M', rows=[
        R(('Glucose, Fasting (Plasma)', '134', 'mg/dL', '70 - 100', 'glucose_fasting', 134)),
        R(('Glucose, Post Prandial (2 hrs)', '212', 'mg/dL', '70 - 140', 'glucose_pp', 212)),
        R(('HbA1c (Glycated Haemoglobin)', '7.4', '%', '4.0 - 5.6', 'hba1c', 7.4)),
        R(('Estimated Average Glucose (eAG)', '166', 'mg/dL', '', None, None)),
        R(('Insulin, Fasting', '14.2', 'µIU/mL', '2.6 - 24.9', None, None)),
        R(('Urine Glucose (Fasting)', 'Nil', '', 'Nil', None, None))]),
    dict(title='Vitamins and iron', style='table', sex='F', rows=[
        R(('Iron, Serum', '42', 'µg/dL', '50 - 170', 'iron', 42)),
        R(('TIBC', '412', 'µg/dL', '250 - 450', None, None)),
        R(('Transferrin Saturation', '10.2', '%', '15 - 50', None, None)),
        R(('Ferritin', '9.8', 'ng/mL', '13 - 150', 'ferritin', 9.8)),
        R(('Vitamin B12', '168', 'pg/mL', '211 - 911', 'vitamin_b12', 168)),
        R(('Folate (Folic acid), Serum', '3.1', 'ng/mL', '> 3.9', 'folate', 3.1)),
        R(('25-OH Vitamin D3 (Total)', '17.4', 'ng/mL', '30 - 100', 'vitamin_d', 17.4))]),
    dict(title='Bone and minerals', style='colon', sex='F', rows=[
        R(('Calcium, Total', '8.9', 'mg/dL', '8.6 - 10.3', 'calcium', 8.9)),
        R(('Calcium, Ionised', '1.18', 'mmol/L', '1.12 - 1.32', None, None)),
        R(('Phosphorus, Inorganic', '3.4', 'mg/dL', '2.5 - 4.5', 'phosphorus', 3.4)),
        R(('Magnesium', '1.6', 'mg/dL', '1.7 - 2.4', 'magnesium', 1.6)),
        R(('Alkaline Phosphatase', '142', 'U/L', '35 - 104', 'alp', 142))]),
    dict(title='Laboratory report (SI units)', style='table', sex='M', rows=[
        R(('Haemoglobin', '148', 'g/L', '130 - 170', 'hemoglobin', 14.8)),
        R(('White cell count', '6.2', 'x10^9/L', '4.0 - 11.0', 'wbc', 6.2)),
        R(('Red cell count', '4.95', 'x10^12/L', '4.50 - 5.90', 'rbc', 4.95)),
        R(('Platelets', '231', 'x10^9/L', '150 - 400', 'platelets', 231)),
        R(('Fasting glucose', '6.1', 'mmol/L', '3.9 - 5.5', 'glucose_fasting', 109.8)),
        R(('HbA1c', '44', 'mmol/mol', '20 - 41', 'hba1c', 6.177)),
        R(('Total cholesterol', '5.6', 'mmol/L', '< 5.2', 'cholesterol', 216.6)),
        R(('Creatinine', '88', 'µmol/L', '62 - 106', 'creatinine', 0.995)),
        R(('Total bilirubin', '12', 'µmol/L', '< 21', 'bilirubin', 0.702)),
        R(('Albumin', '43', 'g/L', '35 - 50', 'albumin', 4.3)),
        R(('Adjusted calcium', '2.35', 'mmol/L', '2.20 - 2.60', 'calcium', 9.419)),
        R(('Vitamin D (25-OH)', '48', 'nmol/L', '75 - 200', 'vitamin_d', 19.2)),
        R(('Vitamin B12', '310', 'pmol/L', '145 - 569', 'vitamin_b12', 420.05))]),
    dict(title='Health check: interpretation first', style='colon', sex='M', pre=[
        'HbA1c interpretation: Non-diabetic < 5.7 %, Prediabetes 5.7 - 6.4 %, Diabetes >= 6.5 %',
        'LDL cholesterol targets: Optimal < 100, Near optimal 100 - 129, Borderline high 130 - 159, High 160 - 189',
        'Vitamin D status: Deficiency < 20, Insufficiency 20 - 29, Sufficiency 30 - 100 ng/mL'], rows=[
        R(('HbA1c', '5.9', '%', '4.0 - 5.6', 'hba1c', 5.9)),
        R(('LDL Cholesterol, Direct', '141', 'mg/dL', '< 100', 'ldl', 141)),
        R(('Vitamin D, 25 Hydroxy', '22.6', 'ng/mL', '30 - 100', 'vitamin_d', 22.6)),
        R(('TSH', '2.14', 'mIU/L', '0.4 - 4.5', 'tsh', 2.14))]),
    dict(title='Abbreviations', style='unit_first', sex='M', rows=[
        R(('FBS', '98', 'mg/dl', '70-110', 'glucose_fasting', 98)),
        R(('PPBS', '156', 'mg/dl', '80-140', 'glucose_pp', 156)),
        R(('TG', '168', 'mg/dl', '<150', 'triglycerides', 168)),
        R(('SGPT', '29', 'U/L', '<45', 'alt', 29)),
        R(('SGOT', '24', 'U/L', '<35', 'ast', 24)),
        R(('S. Creatinine', '1.08', 'mg/dl', '0.7-1.3', 'creatinine', 1.08)),
        R(('Vit B12', '402', 'pg/ml', '211-911', 'vitamin_b12', 402)),
        R(('Hb', '14.9', 'gm/dl', '13-17', 'hemoglobin', 14.9))]),
    dict(title='Fever panel', style='table_flag', sex='F', rows=[
        R(('Haemoglobin', '11.9', 'g/dL', '12.0 - 15.0', 'hemoglobin', 11.9)),
        R(('Total WBC Count', '13,600', 'cells/cumm', '4,000 - 10,000', 'wbc', 13.6)),
        R(('Platelet Count', '1.12', 'lakhs/cumm', '1.5 - 4.1', 'platelets', 112)),
        R(('ESR', '38', 'mm/hr', '0 - 20', None, None)),
        R(('C-Reactive Protein (CRP)', '46.5', 'mg/L', '< 5.0', 'crp', 46.5)),
        R(('Widal Test', 'Negative', '', '', None, None))]),
    dict(title='European laboratory', style='colon', sex='F', rows=[
        R(('Hämoglobin / Haemoglobin', '13,5', 'g/dl', '12,0 - 16,0', 'hemoglobin', 13.5)),
        R(('Glucose (nüchtern) fasting', '5,4', 'mmol/l', '3,9 - 5,5', 'glucose_fasting', 97.2)),
        R(('Cholesterol total', '6,1', 'mmol/l', '< 5,2', 'cholesterol', 235.9)),
        R(('HDL-Cholesterol', '1,4', 'mmol/l', '> 1,0', 'hdl', 54.1)),
        R(('Kreatinin / Creatinine', '71', 'µmol/l', '45 - 84', 'creatinine', 0.803)),
        R(('TSH', '1,85', 'mU/l', '0,4 - 4,0', 'tsh', 1.85))]),
    dict(title='Lab with flags and limits', style='table_flag', sex='M', rows=[
        R(('Cholesterol', '188', 'mg/dL', 'Desirable: <200', 'cholesterol', 188)),
        R(('HDL', '44', 'mg/dL', '>40', 'hdl', 44)),
        R(('LDL', '118', 'mg/dL', 'Upto 130', 'ldl', 118)),
        R(('Triglyceride', '131', 'mg/dL', 'Less than 150', 'triglycerides', 131)),
        R(('ALT (SGPT)', '52', 'U/L', 'Up to 41', 'alt', 52)),
        R(('GGT', '41', 'U/L', '10 - 71', 'ggt', 41)),
        R(('Uric Acid', '8.4', 'mg/dL', '3.5 - 7.2', 'uric_acid', 8.4))]),
    dict(title='Senior citizen panel', style='nextline', sex='M', rows=[
        R(('Haemoglobin', '12.4', 'g/dL', '13.0 - 17.0', 'hemoglobin', 12.4)),
        R(('Random Blood Sugar', '182', 'mg/dL', '70 - 140', 'glucose_random', 182)),
        R(('Serum Creatinine', '1.52', 'mg/dL', '0.70 - 1.30', 'creatinine', 1.52)),
        R(('eGFR', '47', 'mL/min/1.73 m2', '> 60', 'egfr', 47)),
        R(('Serum Sodium', '133', 'mEq/L', '136 - 145', 'sodium', 133)),
        R(('Serum Potassium', '5.3', 'mEq/L', '3.5 - 5.1', 'potassium', 5.3)),
        R(('Vitamin D', '24', 'ng/mL', '30 - 100', 'vitamin_d', 24)),
        R(('PSA, Total', '1.9', 'ng/mL', '< 4.0', None, None))]),
    dict(title='Pregnancy profile', style='table', sex='F', rows=[
        R(('Hemoglobin (Hb)', '10.9', 'g/dL', '11.0 - 14.0', 'hemoglobin', 10.9)),
        R(('Platelet count', '198', 'x10^3/µL', '150 - 410', 'platelets', 198)),
        R(('TSH', '3.42', 'µIU/mL', '0.1 - 2.5', 'tsh', 3.42)),
        R(('Fasting Blood Sugar', '88', 'mg/dL', '70 - 92', 'glucose_fasting', 88)),
        R(('Ferritin', '18.6', 'ng/mL', '13 - 150', 'ferritin', 18.6)),
        R(('Folic Acid', '12.8', 'ng/mL', '> 3.9', 'folate', 12.8)),
        R(('Calcium', '8.7', 'mg/dL', '8.5 - 10.5', 'calcium', 8.7))]),
    dict(title='Heart risk panel', style='range_first', sex='M', rows=[
        R(('hs-CRP', '3.8', 'mg/L', '< 1.0 low risk', 'crp', 3.8)),
        R(('Total Cholesterol', '214', 'mg/dL', '< 200', 'cholesterol', 214)),
        R(('LDL-C', '142', 'mg/dL', '< 100', 'ldl', 142)),
        R(('HDL-C', '41', 'mg/dL', '> 40', 'hdl', 41)),
        R(('Triglycerides', '156', 'mg/dL', '< 150', 'triglycerides', 156)),
        R(('Lipoprotein (a)', '32', 'mg/dL', '< 30', None, None)),
        R(('Apolipoprotein B', '118', 'mg/dL', '< 100', None, None))]),
    dict(title='Full body check-up (page 1 of 2)', style='table', sex='F', post=['--- page 2 ---', 'Patient: SAMPLE PATIENT          Age/Sex: 29 Y / F',
                                                                            'TEST NAME   RESULT   UNIT   BIOLOGICAL REF. INTERVAL'], rows=[
        R(('Glucose Fasting', '91', 'mg/dL', '70 - 100', 'glucose_fasting', 91)),
        R(('HbA1c', '5.3', '%', '4.0 - 5.6', 'hba1c', 5.3)),
        R(('Haemoglobin', '12.8', 'g/dL', '12.0 - 15.5', 'hemoglobin', 12.8)),
        R(('WBC Count', '6.4', '10^3/µL', '4.0 - 10.0', 'wbc', 6.4)),
        R(('Platelets', '312', '10^3/µL', '150 - 410', 'platelets', 312)),
        R(('TSH', '1.62', 'µIU/mL', '0.27 - 4.20', 'tsh', 1.62)),
        R(('Vitamin B12', '286', 'pg/mL', '211 - 911', 'vitamin_b12', 286)),
        R(('Vitamin D (25-OH)', '31.5', 'ng/mL', '30 - 100', 'vitamin_d', 31.5)),
        R(('Creatinine', '0.71', 'mg/dL', '0.55 - 1.02', 'creatinine', 0.71)),
        R(('Uric Acid', '4.2', 'mg/dL', '2.6 - 6.0', 'uric_acid', 4.2))]),
    dict(title='Electrolytes and kidney (mixed units)', style='unit_first', sex='F', rows=[
        R(('Sodium', '141', 'mmol/L', '135-145', 'sodium', 141)),
        R(('Potassium', '3.3', 'mmol/L', '3.5-5.1', 'potassium', 3.3)),
        R(('Chloride', '101', 'mmol/L', '98-107', 'chloride', 101)),
        R(('Urea', '6.2', 'mmol/L', '2.5-7.8', 'urea', 37.2)),
        R(('Magnesium', '0.82', 'mmol/L', '0.70-1.00', 'magnesium', 1.993)),
        R(('Phosphate', '1.1', 'mmol/L', '0.8-1.5', 'phosphorus', 3.407))]),
    dict(title='Anaemia work-up', style='nextline', sex='F', rows=[
        R(('Hemoglobin', '8.4', 'g/dL', '12.0 - 15.5', 'hemoglobin', 8.4)),
        R(('Hematocrit', '27.1', '%', '36 - 46', 'hematocrit', 27.1)),
        R(('MCV', '69.8', 'fL', '80 - 100', 'mcv', 69.8)),
        R(('RBC', '3.88', 'x10^6/µL', '3.8 - 5.2', 'rbc', 3.88)),
        R(('Serum Iron', '28', 'mcg/dL', '50 - 170', 'iron', 28)),
        R(('Ferritin', '4.6', 'ng/mL', '15 - 150', 'ferritin', 4.6)),
        R(('Reticulocyte count', '1.1', '%', '0.5 - 2.5', None, None))]),
]


# ---- rendering: text lines, a PDF and a photo of each report -------------------------------------------------------------------

def lines_of(report):
    out = [f'SAMPLE DIAGNOSTICS - {report["title"].upper()}'] + [p.format(sex=report['sex'], n=REPORTS.index(report)) for p in PATIENT]
    out += report.get('pre', [])
    style = report['style']
    head = {'table': ['TEST NAME', 'RESULT', 'UNIT', 'BIOLOGICAL REF. INTERVAL'], 'table_flag': ['TEST', 'RESULT', 'FLAG', 'UNITS', 'REFERENCE'],
            'range_first': ['INVESTIGATION', 'REFERENCE RANGE', 'OBSERVED VALUE', 'UNIT'], 'unit_first': ['TEST', 'UNIT', 'RESULT', 'NORMAL RANGE']}
    rows = []
    if style in head:
        rows.append(head[style])
    half = len(report['rows']) // 2
    for n, (label, value, unit, ref, code, truth) in enumerate(report['rows']):
        if style == 'table':
            rows.append([label, value, unit, ref])
        elif style == 'table_flag':
            flag = ''
            try:
                v, parts = float(value.replace(',', '')), [float(x) for x in ref.replace('<', '').replace('>', '').split('-')] if ref and any(c.isdigit() for c in ref) else []
                if len(parts) == 2:
                    flag = 'H' if v > parts[1] else 'L' if v < parts[0] else ''
            except ValueError:
                pass
            rows.append([label, value, flag, unit, ref])
        elif style == 'range_first':
            rows.append([label, ref, value, unit])
        elif style == 'unit_first':
            rows.append([label, unit, value, ref])
        elif style == 'colon':
            rows.append(f'{label} : {value} {unit}' + (f' ({ref})' if ref else ''))
        elif style == 'nextline':
            rows.append([label])
            rows.append(['', value, unit, ref])
        if report.get('post') and n == half:
            rows += report['post']
    rows.append('Method notes: results relate only to the sample received. Please correlate clinically.')
    rows.append('*** End of report ***')
    return out, rows


COLUMNS = (40, 300, 395, 455, 520)


def text_of(report):
    head, rows = lines_of(report)
    return '\n'.join(head + [r if isinstance(r, str) else '   '.join(c for c in r if c) for r in rows])


def _pdf_escape(s):
    return s.encode('cp1252', 'replace').replace(b'\\', b'\\\\').replace(b'(', b'\\(').replace(b')', b'\\)')


def pdf_of(report) -> bytes:
    """A real one-page PDF with the cells placed in columns, as a lab's software prints them (no extra libraries)."""
    head, rows = lines_of(report)
    ops, y = [b'BT /F1 10 Tf'], 800
    def put(x, y, s, size=10):
        ops.append(b'/F1 %d Tf 1 0 0 1 %d %d Tm (' % (size, x, y) + _pdf_escape(s) + b') Tj')
    for n, h in enumerate(head):
        put(40, y, h, 12 if n == 0 else 9); y -= 16
    y -= 6
    for r in rows:
        if isinstance(r, str):
            put(40, y, r, 9)
        else:
            columns = COLUMNS if len(r) == 5 else (40, 300, 395, 470) if len(r) == 4 else (40,)
            for x, cell in zip(columns, r):
                if cell:
                    put(x, y, cell, 9)
        y -= 15
    ops.append(b'ET')
    content = b'\n'.join(ops)
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
               b'<< /Length %d >>\nstream\n' % len(content) + content + b'\nendstream']
    out, offsets = io.BytesIO(), []
    out.write(b'%PDF-1.4\n')
    for n, body in enumerate(objects, 1):
        offsets.append(out.tell()); out.write(b'%d 0 obj\n' % n + body + b'\nendobj\n')
    xref = out.tell()
    out.write(b'xref\n0 %d\n0000000000 65535 f \n' % (len(objects) + 1) + b''.join(b'%010d 00000 n \n' % o for o in offsets))
    out.write(b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objects) + 1, xref))
    return out.getvalue()


def photo_of(report) -> bytes:
    """The same page as a phone photo would see it: printed text on paper, slightly off-white."""
    from PIL import Image, ImageDraw, ImageFont
    head, rows = lines_of(report)
    font = ImageFont.truetype('arial.ttf', 22) if os.name == 'nt' else ImageFont.load_default(size=22)
    bold = ImageFont.truetype('arialbd.ttf', 26) if os.name == 'nt' else font
    img = Image.new('RGB', (1240, 140 + 34 * (len(head) + len(rows))), (250, 249, 244))
    d, y = ImageDraw.Draw(img), 40
    for n, h in enumerate(head):
        d.text((60, y), h, fill=(25, 25, 30), font=bold if n == 0 else font); y += 34
    y += 10
    for r in rows:
        if isinstance(r, str):
            d.text((60, y), r, fill=(25, 25, 30), font=font)
        else:
            columns = (60, 560, 720, 830, 960) if len(r) == 5 else (60, 560, 720, 870) if len(r) == 4 else (60,)
            for x, cell in zip(columns, r):
                if cell:
                    d.text((x, y), cell, fill=(25, 25, 30), font=font)
        y += 34
    buf = io.BytesIO(); img.save(buf, 'JPEG', quality=88)
    return buf.getvalue()


# ---- reading and scoring -------------------------------------------------------------------------------------------------------

def read_photo(jpeg: bytes) -> str:
    """The AI photo reader exactly as the app uses it (the same providers, prompt and row format), then the same rules as a PDF."""
    from flask_app.web_gateway import lab_photo_text
    return lab_photo_text('data:image/jpeg;base64,' + base64.b64encode(jpeg).decode())


def score(report, readings):
    truth = {}
    for label, value, unit, ref, code, true in report['rows']:
        if code and code not in truth:
            truth[code] = (label, true)
    got = {r['code']: r['value'] for r in readings}
    out = {'correct': 0, 'missed': [], 'wrong': [], 'extra': []}
    for code, (label, true) in truth.items():
        if code not in got:
            out['missed'].append(label)
        elif abs(got[code] - true) <= max(0.05, abs(true) * 0.01):
            out['correct'] += 1
        else:
            out['wrong'].append(f'{label}: read {got[code]}, true {true}')
    out['extra'] = [f'{c}={v}' for c, v in got.items() if c not in truth]
    out['values'] = len(truth)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--photo', action='store_true')
    ap.add_argument('--out', default=None)
    ap.add_argument('--pause', type=float, default=8.0, help='seconds between photos (free AI tiers allow a few a minute)')
    args = ap.parse_args()
    out = Path(args.out or tempfile.mkdtemp(prefix='lab-bench-'))
    out.mkdir(parents=True, exist_ok=True)
    if args.photo:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).resolve().parents[1] / '.env')
    results = {'reports': len(REPORTS), 'modes': {}}
    for mode in (['pdf', 'photo'] if args.photo else ['pdf']):
        total = {'values': 0, 'correct': 0, 'missed': 0, 'wrong': 0, 'extra': 0, 'unavailable': 0}
        per = []
        for n, report in enumerate(REPORTS, 1):
            if mode == 'pdf':
                data = pdf_of(report)
                (out / f'report-{n:02}.pdf').write_bytes(data)
                text = lab_parse.pdf_text(data)
            else:
                jpeg = photo_of(report)
                (out / f'report-{n:02}.jpg').write_bytes(jpeg)
                if n > 1:
                    time.sleep(args.pause)
                try:
                    text = read_photo(jpeg)
                    (out / f'report-{n:02}-read.txt').write_text(text, encoding='utf-8')
                except Exception as failure:   # the AI did not answer: counted as all missed, and listed apart from misreads
                    print(f'  photo {n}: no AI answer ({failure})', file=sys.stderr); text = ''; total['unavailable'] += 1
            s = score(report, lab_parse.parse_text(text))
            per.append({'report': n, 'title': report['title'], 'style': report['style'], **s})
            for k in ('values', 'correct'):
                total[k] += s[k]
            for k in ('missed', 'wrong', 'extra'):
                total[k] += len(s[k])
            flags = '; '.join(s['missed'] and ['missed ' + ', '.join(s['missed'])] or []) + ('; ' if s['missed'] and (s['wrong'] or s['extra']) else '') \
                + '; '.join((['WRONG ' + ' | '.join(s['wrong'])] if s['wrong'] else []) + (['EXTRA ' + ', '.join(s['extra'])] if s['extra'] else []))
            print(f'{mode} {n:2} {report["title"][:38]:38} {s["correct"]:2}/{s["values"]:2} {flags}')
        total['accuracy'] = round(100 * total['correct'] / total['values'], 1)
        total['wrong_rate'] = round(100 * (total['wrong'] + total['extra']) / total['values'], 1)
        results['modes'][mode] = {'total': total, 'reports': per}
        print(f'== {mode}: {total["correct"]} of {total["values"]} values read correctly ({total["accuracy"]}%), {total["missed"]} missed, '
              f'{total["wrong"]} wrong, {total["extra"]} read from a line that was not that test, {total["unavailable"]} reports with no AI answer')
    (out / 'results.json').write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding='utf-8')
    print('files:', out)


if __name__ == '__main__':
    main()
