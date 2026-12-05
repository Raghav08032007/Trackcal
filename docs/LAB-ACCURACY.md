# How accurately TrackCal reads blood reports

Measured 5 December 2026 (Phase 18). Re-run any time:

```
cd backend
python scripts/lab_report_bench.py                # PDFs, read on our own server (free, no network)
python scripts/lab_report_bench.py --photo        # also photos of the same pages through the AI reader
```

`tests/test_lab_parse.py` runs the PDF half on every test run and fails below 98% or on any wrong value.

## The 20 sample reports

Each report is a real one-page PDF (and a photo of it) laid out the way lab software prints it:

| Layout | What it tests |
|---|---|
| Table, table with H/L flags | The usual Indian lab report; flags between the value and the unit |
| Colon list, value on the next line | Older and smaller labs |
| Range before the result, unit before the value | Labs that reorder the columns |
| SI units (mmol/L, µmol/L, g/L, 10^9/L, mmol/mol) | Reports from outside India, converted to the units the app uses |
| Indian counts (2,50,000 /cumm, 2.5 lakh), European decimal commas (5,4) | Number formats |
| Traps | Look-alike tests that must **not** be read: TIBC, ionised calcium, direct bilirubin, estimated average glucose, A/G ratio, an interpretation table printed before the result, eGFR formula years |

There are 126 true values in total, written by hand in each test's standard unit. A value counts as correct within 1% (or 0.05).
A wrong number counts against the score, and so does a value read for a test that isn't on the report. A missed value only
means the person types it.

## Results

| Input | Correct | Missed | Wrong |
|---|---|---|---|
| PDF (our own reader, no AI) | **126 / 126 (100%)** | 0 | 0 |
| Photo (AI reader: free Gemini backup) | **125 / 126 (99.2%)** | 1 | 0 |

The one photo miss (report 13) came from the AI's run-to-run variation: three later runs of the same photo read it fully.

Every value is shown to the person to check before it is saved, whichever way it was read.

## Limits

- The sample reports were written by us. They copy real layouts, but 20 real reports from the owner (names blacked out) are
  the independent check.
- The sample date isn't read from the report; the person sets it on the check screen.
- Photo reading needs an AI provider. OpenRouter is out of credits, so photos go through the free Gemini backup, which allows
  only a few photos a minute.
- The explanations, foods and questions need review by a doctor before launch. They never diagnose: a test checks them for
  diagnosing words.
