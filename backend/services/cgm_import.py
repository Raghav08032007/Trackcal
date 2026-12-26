"""Reading glucose exports from sensor apps (Phase 19): LibreView (FreeStyle Libre), Dexcom Clarity, and any CSV with a time
column and a glucose column. Values in mmol/L are converted to mg/dL (x 18.016). Times in these files are the sensor's local time.

LibreView: two title lines, then "Device, Serial Number, Device Timestamp, Record Type, Historic Glucose mg/dL, Scan Glucose mg/dL,
..." (or "... mmol/L"). Record type 0 is the automatic reading every 15 minutes, 1 a scan. Dates are day-first or month-first
depending on the account's country, so both are tried and the one that gives a sensible run of dates is kept.
Dexcom Clarity: "Index, Timestamp (YYYY-MM-DDThh:mm:ss), Event Type, ..., Glucose Value (mg/dL), ..."; only EGV rows are
readings; "Low" and "High" stand for under 40 and over 400 mg/dL (2.2 and 22.2 mmol/L), whatever the file's unit.
LibreView files also carry a "Ketone mmol/L" column even when glucose is in mg/dL, so the unit is read from the glucose columns only,
and record type 2 (a finger-prick strip reading) counts as a reading too."""
from __future__ import annotations

import csv
import io
import re
from datetime import datetime

from services.i18n import msg

MMOL = 18.016
FORMATS_DAY_FIRST = ('%d-%m-%Y %H:%M', '%d/%m/%Y %H:%M', '%d.%m.%Y %H:%M', '%d-%m-%Y %I:%M %p', '%d/%m/%Y %I:%M %p')
FORMATS_MONTH_FIRST = ('%m-%d-%Y %H:%M', '%m/%d/%Y %H:%M', '%m-%d-%Y %I:%M %p', '%m/%d/%Y %I:%M %p')
FORMATS_ISO = ('%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M', '%Y/%m/%d %H:%M')


class ImportError_(ValueError):
    pass


def _rows(text: str) -> list[list[str]]:
    text = text.lstrip('﻿')
    sample = text[:4000]
    delimiter = max((',', ';', '\t'), key=sample.count)
    return [r for r in csv.reader(io.StringIO(text), delimiter=delimiter) if any(c.strip() for c in r)]


def _header(rows) -> tuple[int, list[str]]:
    """The first row that names a time column and a glucose column."""
    for i, row in enumerate(rows[:30]):
        low = [c.strip().lower() for c in row]
        if any(('time' in c or 'date' in c) for c in low) and any(('glucose' in c or 'mg/dl' in c or 'mmol' in c or 'reading' in c) for c in low):
            return i, low
    raise ImportError_(msg('No time and glucose columns found. Export the CSV from LibreView or Dexcom Clarity and try again.'))


def _parse_time(value: str, formats) -> datetime | None:
    value = re.sub(r'\s+', ' ', value.strip())
    for f in formats:
        try: return datetime.strptime(value, f)
        except ValueError: continue
    return None


LOW_HIGH_MG = {'low': 39.0, 'high': 401.0}   # already mg/dL, so never converted from mmol/L


def _number(value: str) -> float | None:
    v = value.strip().replace(',', '.')
    try: return float(v)
    except ValueError: return None


def _best_times(raw: list[str]):
    """Parse every time with the formats that read the most of them; between day-first and month-first, prefer the one whose
    times are in order and span the fewest days (an export is one continuous run)."""
    best, best_score = None, None
    for formats in (FORMATS_ISO, FORMATS_DAY_FIRST, FORMATS_MONTH_FIRST):
        parsed = [_parse_time(v, formats) for v in raw]
        ok = [p for p in parsed if p]
        if not ok: continue
        span = (max(ok) - min(ok)).days
        ordered = sum(1 for a, b in zip(ok, ok[1:]) if abs((b - a).days) <= 1)
        score = (len(ok), ordered, -span)
        if best_score is None or score > best_score: best, best_score = parsed, score
    return best or [None] * len(raw)


def read(text: str) -> dict:
    """{'source': 'libreview'|'dexcom'|'csv', 'unit': 'mg/dL'|'mmol/L', 'readings': [(local datetime, mg/dL)], 'skipped': n}"""
    rows = _rows(text)
    if not rows: raise ImportError_(msg('The file is empty.'))
    at, head = _header(rows)
    body = rows[at + 1:]
    joined = ' '.join(head)
    source = 'dexcom' if 'event type' in joined else 'libreview' if 'historic glucose' in joined or 'record type' in joined else 'csv'
    find = lambda *words: next((i for i, c in enumerate(head) if all(w in c for w in words)), None)
    time_col = find('timestamp') if find('timestamp') is not None else find('time') if find('time') is not None else find('date')
    # Not glucose, though their headers can say mmol/L or mg/dL: ketones, insulin, carbs, and how fast glucose is changing.
    other = ('ketone', 'insulin', 'carb', 'rate of change', 'trend')
    columns = [c for c in (find('historic glucose'), find('scan glucose'), find('strip glucose'), find('glucose value'), find('sensor glucose'),
                           find('glucose'), find('mg/dl'), find('mmol'), find('reading')) if c is not None and not any(w in head[c] for w in other)]
    value_cols = list(dict.fromkeys(columns))
    if not value_cols: raise ImportError_(msg('No time and glucose columns found. Export the CSV from LibreView or Dexcom Clarity and try again.'))
    type_col, kind_col = find('event type'), find('record type')
    named = ' '.join(head[c] for c in value_cols)
    unit = 'mmol/L' if 'mmol' in named and 'mg/dl' not in named else 'mg/dL'
    raw, values, skipped = [], [], 0      # values: (number, already in mg/dL)
    for row in body:
        cell = lambda i: row[i] if i is not None and i < len(row) else ''
        if source == 'dexcom' and cell(type_col).strip().upper() != 'EGV': continue
        if source == 'libreview' and cell(kind_col).strip() not in ('0', '1', '2'): continue
        texts = [cell(c).strip() for c in value_cols]
        value = next(((v, False) for v in map(_number, texts) if v is not None), None) \
            or next(((LOW_HIGH_MG[x.lower()], True) for x in texts if x.lower() in LOW_HIGH_MG), None)
        if value is None or not cell(time_col).strip(): skipped += 1; continue
        raw.append(cell(time_col)); values.append(value)
    if not values: raise ImportError_(msg('No glucose readings found in the file.'))
    plain = [v for v, mg in values if not mg]
    if unit == 'mg/dL' and plain and median_of(plain) < 35: unit = 'mmol/L'      # a file without units in its header
    times = _best_times(raw)
    out = []
    for t, (v, is_mg) in zip(times, values):
        mg = v if is_mg or unit == 'mg/dL' else v * MMOL
        if t is None or not 20 <= mg <= 600: skipped += 1; continue
        out.append((t, round(mg, 1)))
    if not out: raise ImportError_(msg('The times in the file could not be read.'))
    return {'source': source, 'unit': unit, 'readings': out, 'skipped': skipped}


def median_of(values):
    s = sorted(values); n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
