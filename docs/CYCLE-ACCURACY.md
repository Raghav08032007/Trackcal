# How accurately TrackCal predicts periods

Measured 12 December 2026 (Phase 21). Re-run any time:

```
cd backend
python scripts/cycle_bench.py --people 1000 --seed 21 --json <file>
```

`tests/test_cycle.py` runs a smaller version (150 people) on every test run. It fails if TrackCal does no better than a fixed 28-day calendar, or than "same as the last cycle", or if fewer than 80% of regular cycles are within ±3 days.

## The result

**Target, set before the run:** from 3 months of history, the next period predicted within ±2 days for 85% of people with regular cycles.

**Result: 75%. This is below the target.**

| History | Cycles | Within ±2 days | Within ±3 days | Average error | Inside the range shown | Ovulation within ±2 days (with LH tests) | "Same as last cycle" within ±2 | Fixed 28 days within ±2 |
|---|---|---|---|---|---|---|---|---|
| 3 months | regular | **75.0%** | 88.9% | 2.0 days | 75.4% | 73.6% (81.2%) | 61.6% | 54.1% |
| 6 months | regular | **78.6%** | 90.3% | 1.8 days | 79.1% | 76.1% (88.7%) | 64.4% | 51.7% |
| 3 months | irregular | 30.3% | 42.3% | 5.7 days | 44.0% | 31.0% | 28.0% | 25.3% |
| 6 months | irregular | 28.7% | 39.7% | 5.5 days | 54.0% | 31.7% | 23.0% | 29.0% |

1,000 simulated people: 700 with regular cycles and 300 with irregular ones. TrackCal calls 95% of the regular group "regular" and 13–36% of the irregular group.

## Why the target is out of reach in this test

Even a perfect predictor misses sometimes, because a body does not repeat itself exactly. In this simulated group, the follicular phase varies by 0.8–2.2 days from one cycle to the next (one standard deviation), and the luteal phase by 0.8 days.

- **Knowing each person's true average cycle exactly** gets 85% within ±2 days. That is the absolute ceiling.
- **An average worked out from 3 real cycles** cannot do better than about 80%, because 3 cycles is a small sample.
- **TrackCal gets 75%.** The remaining gap comes from how people really log: late entries, spotting, and missed periods.

So 85% from 3 months would need either more history, or a signal that moves with each cycle. LH tests and a waking temperature both do that, and both are already used to place ovulation. LH tests lift ovulation from 74% to 81%.

**We are keeping the 85% target for real data.** This simulated group's spread comes from the largest published study (see below), but it may be wider than for people who choose to track. The real 3-month volunteer test is what counts.

## The test

The simulated group follows Bull et al. 2019 (npj Digital Medicine), a study of 612,613 ovulatory cycles: average cycle 29.3 days, luteal phase 12.4 days, with most of the variation in the follicular phase.

- **Each person:** a usual cycle of N(29.3, 2.5) days (kept between 22 and 38), a luteal phase of N(12.4, 1.2) days (kept between 9 and 16), and a period of 3–7 days.
- **Regular cycles:** the follicular phase varies by 0.8–2.2 days (SD). **Irregular cycles:** by 4–8 days.
- **Logging, as people really do it:**
  - the first bleeding day is logged on the day 80% of the time, 1 day late 15% of the time, and 2 days late 5% of the time;
  - a spotting day before a period in 25% of cycles;
  - 4% of periods not logged at all;
  - one person in five logs positive LH tests in most cycles.
- **Prediction:** TrackCal is given only what was logged and predicts the next period and ovulation. It never sees the true values.

## How TrackCal predicts

From `services/cycle.py`:

1. **Period starts.** A start is the first bleeding day after more than 10 days without bleeding. Spotting alone never starts a period.
2. **Cycle lengths:**
   - only lengths of 15–90 days are used;
   - a cycle about twice the usual length (1.7–2.3×) is counted as two cycles, since a period was probably not logged;
   - once 3 normal cycles are known, other cycles 1.6 times longer or more are left out of the estimate. The "long cycles" notice still sees them.
3. **The estimate:**
   - it uses the last 6 cycles: half their median, half the average of the newest 3;
   - with one cycle, it averages that cycle with the length the person typed in at set-up;
   - the range shown is ±2 days for regular cycles (variation up to 3 days), otherwise ±3 to ±7 days.
4. **Ovulation:**
   - placed about 14 days before the next period;
   - after 2 or more cycles with a positive LH test, TrackCal uses the person's own luteal length instead;
   - the fertile window runs from 5 days before ovulation to the day after.

## Limits

- **The data is simulated.** The real test (3 months, volunteers with regular cycles) is still to do, and so is a check against FedCycleData. That dataset's licence must be confirmed before using it.
- **Not contraception.** Predictions are a guide. With hormonal contraception, no fertile window is shown.
- **Irregular cycles are hard to predict for every method.** TrackCal says when cycles look irregular and widens the range it shows.
- **Not yet checked by a doctor.** The health notices (short or long cycles, no period for 90 days, heavy bleeding, bleeding after menopause, warning signs in pregnancy and after birth) still need medical review of their wording.
