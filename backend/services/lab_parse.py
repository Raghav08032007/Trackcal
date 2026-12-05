"""Reading blood test values out of a report's text. Digital PDFs are read here on our own server; the file is not kept.

For each known test the first line naming it gives the value, the unit and, when printed, the lab's own normal range. Values are
converted to the test's standard unit, and anything outside the plausible range for that test is dropped as a misread. The person
confirms every value before any plan is built on it, so a reading that is merely missing is preferred over a guess.
"""
from __future__ import annotations

import io
import re

from services.lab_reference import TESTS, Test, normal_range, to_canonical
from services.i18n import msg

# Blood counts: '10^3/µL', 'x 10³/cumm', '10^9/L', '/cumm', 'cells/µL', 'lakhs/cumm', 'million/cumm', 'K/uL'.
SPACE = r'(?:cumm|cu\.?\s*mm|cmm|mm3|mm³|[uµ]l)'
COUNT = (r'(?:[x×]\s*)?(?:10\s*[\^*e]?\s*(?:12|9|6|3)(?![\d.])|10[³⁶⁹]|10¹²)\s*/\s*(?:' + SPACE[3:-1] + r'|l)\b'
         r'|(?:thousands?|thou|k|lakhs?|lacs?|millions?|mill?|cells?)?\s*/\s*' + SPACE + r'(?![a-z])')
UNITS = (r'(ml/min/1\.73\s*m(?:2|²)?|ml/min|mmol/mol|%|mg/dl|mg/l|g/dl|g/l|ng/ml|ng/dl|pg/ml|[uµ]g/dl|mcg/dl|[uµ]g/l|mcg/l|miu/l|miu/ml|[uµ]iu/ml'
         r'|u/l|iu/l|mmol/l|[uµ]mol/l|nmol/l|pmol/l|meq/l|fl(?![a-z])|' + COUNT + ')')
NUMBER = r'(\d+(?:\.\d+)?)'
# Text inside a test's name that contains digits but is not the result.
NOISE = (r'25[\s-]*\(?\s*(oh|hydroxy)\s*\)?\s*(d3?|vitamin\s*d)?', r'\bd3\b', r'\bd2\b', r'\b2\s*h(ou)?rs?\b', r'\(\s*hplc\s*\)', r'method\s*:?\s*[a-z /-]*', r'(ckd[\s-]*epi|mdrd|cockcroft[\s-]*gault)[\s-]*(\(?\s*(19|20)\d{2}\s*\)?)?')
MAX_PAGES = 30


def pdf_text(data: bytes) -> str:
    """All text of a digital PDF. Scanned PDFs have none; the caller then asks for a photo or manual entry."""
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        try:
            reader.decrypt('')
        except Exception:
            raise ValueError(msg('This PDF is password protected. Open it, save an unlocked copy and try again.'))
    return '\n'.join((page.extract_text() or '') for page in reader.pages[:MAX_PAGES])


def _clean(line: str) -> str:
    line = line.replace('\u00a0', ' ').replace('–', '-').replace('—', '-').replace('μ', 'µ')
    # Thousands separators, including Indian grouping: 7,500 and 2,50,000 are one number. A comma before one or two digits is a
    # decimal comma (13,5 g/dL), as European labs print it.
    line = re.sub(r'(?<![\d.,])\d{1,3}(?:,\d{2})*,\d{3}(?![\d,])', lambda m: m.group().replace(',', ''), line)
    line = re.sub(r'(?<=\d),(?=\d{1,2}(?![\d,]))', '.', line)
    return re.sub(r'\s+', ' ', line).strip()


def _find(test: Test, low: str):
    if any(re.search(x, low) for x in test.exclude):
        return None
    for alias in test.aliases:
        m = re.search(alias, low)
        if m:
            return m
    return None


RANGE = NUMBER + r'\s*(?:-|to)\s*' + NUMBER
LIMIT = r'(?:<=?|>=?|≤|≥|less\s+than|more\s+than|greater\s+than|upto|up\s+to)\s*' + NUMBER
FLAG = r'(?:\s*(?:\*|\(?[hl]\)?|high|low)(?![a-z]))?'


def _reading(rest: str):
    """(value, unit, ref_low, ref_high) from the text after a test's name, or None.
    The result is the first number that is not part of a reference range (a-b, a to b) or a limit (<a, >a, up to a): labs print
    the range before or after the result, so neither end of a range may ever be read as the result."""
    for noise in NOISE:
        rest = re.sub(noise, ' ', rest)
    taken = [m.span() for m in re.finditer(RANGE, rest)] + [m.span() for m in re.finditer(LIMIT, rest)]
    taken += [m.span() for m in re.finditer(UNITS, rest)]   # the 10 and 3 of "10^3/µL", the 1.73 of eGFR's unit
    value_match = next((m for m in re.finditer(r'(?<![\w.])' + NUMBER + r'(?![\w.])', rest)
                        if not any(a <= m.start() < b for a, b in taken)), None)
    if not value_match:
        return None
    value = float(value_match.group(1))
    after = rest[value_match.end():]
    unit_match = re.match(FLAG + r'\s*' + UNITS, after)   # a high/low flag may sit between the value and its unit
    unit = unit_match.group(1) if unit_match else None
    if not unit:  # some reports print the unit before the value
        before = re.search(UNITS + r'\s*$', rest[:value_match.start()].strip())
        unit = before.group(1) if before else None
    low = high = None
    span = re.search(RANGE, rest)
    if span:
        low, high = float(span.group(1)), float(span.group(2))
    else:
        below = re.search(r'(?:<=?|≤|less\s+than|upto|up\s+to)\s*' + NUMBER, rest)
        above = re.search(r'(?:>=?|≥|more\s+than|greater\s+than)\s*' + NUMBER, rest)
        high = float(below.group(1)) if below else None
        low = float(above.group(1)) if above else None
    return value, unit, low, high


def _count_scale(test, value, ref_low, ref_high):
    """A blood count printed without its unit: 7500 white cells means 7.5 thousand per µL, but 2.5 platelets could be 2.5 lakh or a
    dangerously low 2.5 thousand. The scale is taken only when one reading makes sense, or when the printed range settles it;
    otherwise the value is left out for the person to type, rather than guessed."""
    factors = [1.0] + sorted({f for f in test.convert.values() if not isinstance(f, tuple) and f != 1.0})
    fits = [f for f in factors if test.plausible[0] <= value * f <= test.plausible[1]]
    if len(fits) == 1:
        return fits[0]
    if ref_low is not None and ref_high is not None:
        low, high = normal_range(test, 'any')
        for f in fits:
            if low is not None and high is not None and 0.5 * low <= ref_low * f <= 2 * low and 0.5 * high <= ref_high * f <= 2 * high:
                return f
    return None


def parse_text(text: str) -> list[dict]:
    """One reading per known test, in report order: {'code', 'name', 'value', 'unit', 'ref_low', 'ref_high', 'source'}."""
    lines = [_clean(l) for l in text.splitlines()]
    lines = [l for l in lines if l]
    found: dict[str, dict] = {}
    for i, line in enumerate(lines):
        low = line.lower()
        for test in TESTS:
            if test.code in found:
                continue
            m = _find(test, low)
            if not m:
                continue
            rest = low[m.end():]
            if re.match(r'[23](?![\d.])', rest) and re.search(r'[a-z]$', low[:m.end()]):
                rest = rest[1:]  # "Vitamin D3", "D2": the digit names the form, it is not the result
            reading = _reading(rest)
            if reading is None and i + 1 < len(lines) and re.match(r'\s*[<>]?\s*\d', lines[i + 1]):  # tables put the value on the next line
                reading = _reading(lines[i + 1].lower())
            if reading is None:
                continue
            value, unit, ref_low, ref_high = reading
            if test.counts and not unit:
                factor = _count_scale(test, value, ref_low, ref_high)
                if factor is None:
                    continue
                to = lambda x, f=factor: x * f
            else:
                to = lambda x, t=test, u=unit: to_canonical(t, x, u)
            canonical = to(value)
            if canonical is None or not (test.plausible[0] <= canonical <= test.plausible[1]):
                continue
            def conv(x):
                if x is None:
                    return None
                c = to(x)
                return round(c, 3) if c is not None else None
            found[test.code] = {'code': test.code, 'name': test.name, 'value': round(canonical, 3), 'unit': test.unit,
                                'ref_low': conv(ref_low), 'ref_high': conv(ref_high), 'source': line[:160]}
    order = {t.code: n for n, t in enumerate(TESTS)}
    return sorted(found.values(), key=lambda r: order[r['code']])
