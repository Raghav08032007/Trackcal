# How accurately TrackCal measures meals from glucose readings

Measured 11 December 2026 (Phase 19). Re-run any time:

```
cd backend
python scripts/glucose_bench.py --seeds 5 --out <folder>   # also writes the LibreView and Dexcom files it reads back
```

`tests/test_glucose.py` runs one seed of the benchmark on every test run. It fails if:

- fewer than 95% of rises are within 15 mg/dL;
- fewer than 85% of clear meals get the right result;
- fewer than 80% of late-logged meals get a time within 15 minutes;
- more than 4 on-time meals are moved;
- any food is put on the wrong list.

## The test

A simulated person wears a sensor for 14 days and eats 3 or 4 Indian meals a day: poha and chai, rice and dal, roti and sabzi, idli, millet khichdi, oats and so on. TrackCal is given what a real person would give it: the readings and the diary. It is never shown the true answers.

- **The truth is known.** Each meal has a set rise and a time to its peak, on a baseline that drifts through the day.
- **Readings are noisy.** Sensor noise is ±4 mg/dL (one standard deviation).
- **Some meals are logged late.** 40% are logged 20 to 75 minutes after they were eaten, as people do.
- **Some snacks are never logged.** One every 4 days.
- **Two sensors.** FreeStyle Libre (a reading every 15 minutes) and Dexcom (every 5 minutes).
- **Five people per sensor.** 5 random seeds, about 250 meals per sensor.

A meal's result is **Steady** if glucose rose less than 30 mg/dL. It is **Moderate** if it rose 30–49, and a **Spike** if it rose 50 or more, or went above the top of the person's target range.

## Results

| Measure | FreeStyle Libre | Dexcom |
|---|---|---|
| Meals measured | 255 | 252 |
| **Rise within 15 mg/dL of the truth** | **98.8%** | **98.4%** |
| Same result as the truth, all meals | 80.0% | 80.2% |
| Same result, meals not within 5 mg/dL of a cut-off | 92.0% | 91.8% |
| Late-logged meals given a suggested time | 97.7% | 96.5% |
| Suggested time within 15 minutes of when they ate | 90.7% | 96.5% |
| On-time meals wrongly offered a new time (of about 170) | 8 | 4 |
| Unlogged snacks found | 12 of 15 | 11 of 15 |
| Rises flagged as unlogged that were not | 2 | 0 |
| Foods that really spike this person, found | 27 of 29 | 25 of 29 |
| Foods wrongly listed as spiking | 1 | 0 |
| Spiking foods wrongly listed as steady | 0 | 0 |
| LibreView (mg/dL and mmol/L) and Dexcom files read back exactly | yes (1,344 of 1,344) | yes |

**The rise is the main number, and it is right within 15 mg/dL 98–99% of the time.** The result label agrees about 80% of the time overall. Most of the gap comes from meals that sit right on a cut-off: a true rise of 53 read as 49 changes "Spike" to "Moderate". Meals that are clearly in one band get the same result 92% of the time. The meal card always shows the number next to the label, so the person can see when a meal is borderline.

## In the browser

On the production build, a person:

- logged 9 meals over 3 days, including one lunch logged 45 minutes late;
- imported a LibreView export of 288 readings.

What the page showed:

- **The late lunch.** It first read as +12 mg/dL, because it was measured from when it was logged. The page then said "Your glucose began rising as if you ate at 12:55" (the true time was 13:00). After the person accepted that time, the lunch read **+58** (true rise: 60), and white rice joined the foods that spike them.
- **The foods.** Poha, chai and white rice were listed as spiking. Oats, paneer and roti were listed as steady.
- **Importing the same file again** added nothing: "0 new readings, 288 already here".

## What it cannot do yet

- **The data is simulated.** The sensors' file formats follow their published exports. The real check is one person wearing a FreeStyle Libre or Dexcom for two weeks while logging meals.
- **Foods in the same meal can't be told apart.** If poha and chai are always eaten together, both are named. TrackCal names a food only when meals with it rose clearly more than meals without it, at least twice; foods seen only twice are marked "early pattern".
- **Time in range needs a sensor.** With a finger-prick meter, TrackCal shows the average and the lows, not time in range or variability.
- **It never diagnoses or advises on medicine.** The wording around lows and highs should be reviewed by a doctor before launch.
