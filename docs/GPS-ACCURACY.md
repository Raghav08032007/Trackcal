# GPS distance: what is measured, and slow drift

Measured 18 December 2026. The saved distance is worked out on the server from every fix (`backend/services/activity_stats.py`);
the live number while recording follows the same ideas (`frontend/web/src/lib/gps.ts`). All of this is simulated. The plan's
real test, 5 runs against a reference watch within ±3%, still needs real runs outdoors.

## The tests until now

`backend/tests/test_activity_stats.py` simulates phone tracks whose true answers are known: a steady 5 km (within 1%), standing
still, a coffee stop, glitches, and a winding city route with right-angle turns (7 speeds and noise levels, 3 seeds each).

On the city route, 20 of 21 are within 3%; the median error is 1.7% and the worst 3.1% (a walk at 1.4 m/s with only 3 m of
noise). Distances come out a little short (−1.3% on average) because the smoothing rounds right-angle corners, as people do.

## What those tests missed: slow drift

In those tests every fix's error is independent of the last. Real phones aren't like that: much of the error drifts slowly, over
tens of seconds, especially when standing still. A new simulation adds that (an error with a 8-30 second time constant and 4-8 m
spread, plus 1.5 m of quick scatter):

| | Before | After, when the phone gives its measured speed |
|---|---|---|
| Standing still for 15 minutes | **323 m** counted on average (worst 514 m) | **0 m** |
| Slow walk (0.8 m/s), within 3% | 2 of 30 (+9.4% on average) | 29 of 30 (+0.0%) |
| Walk (1.3 m/s), within 3% | 22 of 30 (+1.6%, worst 9.3%) | 23 of 30 (+0.9%, worst 4.0%) |
| Winding city route (independent noise) | 20 of 21, worst 3.1% | 20 of 21, worst 3.3% |

(Fresh seeds 60-69; the settings were chosen on seeds 40-49.)

Why: the app decides whether someone is moving by comparing where the fixes cluster in the 15 seconds before and after. It
measures the phone's noise from the quick scatter between fixes, which sees only the 1.5 m part and misses the slow drift, so
half of a stationary track looked like movement. Tighter settings don't fix it: over 15 seconds, drift and a very slow walk look
the same in the positions, and every setting that stopped the drift also paused real slow walks.

## The fix: the speed the phone measures

Phones measure speed from the GPS signal itself (the Doppler shift), separately from the position. It doesn't drift: standing
still reads near zero however far the position wanders. Browsers give it as `coords.speed`.

- The recorder now sends it with each fix, as an optional sixth value (`[lat, lon, time, accuracy, altitude, speed]`).
- Where at least 60% of the fixes around a moment carry it, that moment counts as moving only if their median speed is also at
  least the sport's slowest moving pace.
- The total distance never passes what that speed covered while moving, plus 5%. (10% left slow walks 4% long; 3% made them 2%
  short.)
- Without it (older phones, browsers that don't give it, recordings made before this change) everything works exactly as before.
- Speeds that aren't numbers, are negative or faster than the sport allows are ignored. Raw fixes are not stored, so nothing new
  is kept.

## Weak spots

- **Simulated.** The drift model is a reasonable shape, not measured from real phones. Real runs and walks against a watch are
  still the test.
- **Phones that give no speed** still count slow drift while standing still. Many browsers on Android give it; some don't.
- **A phone whose measured speed reads low** would make distances short, by at most what it reads low.
- **Winding city streets** stay at a worst case of about 3.3%: corners are rounded, and drift while walking still adds up to 4%.
