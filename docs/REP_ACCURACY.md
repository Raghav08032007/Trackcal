# Rep counting accuracy (simulated bench)

## 18 December 2026: 93% to 95% within one rep (target 95%, met)

Same bench, same reporting seeds (101-112). The four changes were tuned on other seeds (301-312) and only then run on the
reporting ones.

| | Before (today's code) | After |
|---|---|---|
| Sets counted exactly right | 79% | 83% |
| Sets within one rep | 93% | **95%** |
| Real reps counted | 95% | 96% |
| Half-rep sets with a count | 2% | 2% |
| Standing still with a count | 0% | 0% |

On the tuning seeds: within one rep 91% → 93%, exact 80% → 84%. (The 88% on the page until now was from 2 December; later
camera work had already lifted it to 93%.)

Why reps were missed, from logging every rejected rep, and what changed:

- **Clean and press** (50% → 92% within one rep): honest reps spend 840-990 ms away from the top, under the 1,000 ms
  "too fast" floor. The floor is now 700 ms.
- **Plank shoulder taps** (58% → 83%): counted on whichever arm moves, so as the side being read switches, one honest rep
  crosses the halfway line 8-10 times, and more than 6 was treated as bobbing. Exercises counted on either side now allow 10.
- **Pull-ups** (58% → 100%): the shoulders must travel to tell a pull-up from bending the arms while hanging. Reps at 65-80%
  depth travel 0.21-0.25 torso lengths, against a bar of 0.25; it is now 0.20.
- **Side bends** (58% → 100%): the same, 0.16-0.19 against 0.20; now 0.14.

Nothing got worse on the reporting seeds. One pull-up half-rep set in 12 now gets a count (it had none); the overall
half-rep rate is unchanged at 2%.

Then, the same day:

- **Side leg raises** (67% → 83%) and **front raises** (75% → 92%): honest reps touch the bottom angle and turn straight
  back, too quickly for the 100 ms the bottom must be held, and were refused as too shallow. For these two, a rep that
  touches the bottom now counts. Tried for every exercise first: real reps gained, but half reps counted rose from 3% to 5%
  of sets on the tuning seeds (kickbacks 8% → 42%), because where a quarter rep can touch the target the hold time is what
  keeps it out. So it is on only where half reps stayed at 0%.
- Exact count 82% → 83%; within one rep stays 95%; half reps 2%, standing still 0%.

Still weakest: reverse flyes (50%; the same change would help, but lets half reps through), good mornings and push-ups (83%).
Simulated, so real recordings (`npm run rep-eval`) are still the final judge.

```
exercise        exact  ±1   reps counted   half-rep sets counted   still counted
revfly            33%   50%    68/87           0%                   0%
goodmorning       25%   83%    75/87           0%                   0%
sideleg           42%   83%    73/84           0%                   0%
pushup            50%   83%    78/87           0%                   0%
shouldertap       58%   83%    77/87           0%                   0%
nordic            58%   83%    79/87           0%                   0%
donkey            75%   83%    81/87           0%                   0%
row               75%   83%    76/83           8%                   0%
buttkick          83%   83%    78/86           0%                   0%
decline           83%   83%    79/84           0%                   0%
wallpush          58%   92%    80/86           8%                   0%
bridge            58%   92%    80/87           0%                   0%
burpee            58%   92%    81/87           0%                   0%
hipthrust         58%   92%    81/87           0%                   0%
cleanpress        58%   92%    78/84           0%                   0%
raise             67%   92%    71/76           0%                   0%
front             67%   92%    71/76           0%                   0%
dip               67%   92%    76/83           0%                   0%
pullover          67%   92%    77/86           0%                   0%
kbswing           67%   92%    79/84           0%                   0%
wcalf             75%   92%    69/76           0%                   0%
inclinebench      75%   92%    77/80           8%                   0%
kneepush          83%   92%    81/86           0%                   0%
superman          83%   92%    82/86          17%                   0%
deadlift          83%   92%    83/86           0%                   0%
hspu              83%   92%    77/81           0%                   0%
incline           92%   92%    82/84           0%                   0%
pikepush          92%   92%    84/86           8%                   8%
seatrow           58%  100%    79/84           0%                   0%
pullup            67%  100%    83/87           8%                   0%
uprow             75%  100%    73/76           0%                   0%
rdl               75%  100%    80/83           8%                   0%
latpull           75%  100%    81/84          17%                   0%
legext            75%  100%    84/87           0%                   0%
knee              83%  100%    79/81           0%                   0%
kickback          83%  100%    84/86           0%                   0%
crunch            83%  100%    85/87          17%                   0%
revcrunch         83%  100%    85/87           0%                   0%
bulgarian         83%  100%    85/87           0%                   0%
hangleg           83%  100%    82/84           0%                   0%
overhead          92%  100%    85/86          17%                   8%
hammer            92%  100%    86/87           0%                   0%
highknee          92%  100%    85/86           0%                   0%
bench             92%  100%    75/76           8%                   0%
conccurl          92%  100%    85/86           8%                   0%
birddog           92%  100%    83/84           0%                   0%
bicycle           92%  100%    83/84           0%                   0%
punch             92%  100%    75/76           0%                   0%
squat            100%  100%    76/76           0%                   0%
curl             100%  100%    81/81           0%                   0%
press            100%  100%    76/76           8%                   0%
situp            100%  100%    76/76           0%                   0%
lunge            100%  100%    76/76           0%                   0%
jack             100%  100%    81/81           0%                   0%
sumo             100%  100%    81/81           0%                   0%
calf             100%  100%    81/81           0%                   0%
legraise         100%  100%    86/86           0%                   0%
sidebend         100%  100%    86/86           0%                   0%
climber          100%  100%    84/84           0%                   0%
wsquat           100%  100%    87/87           0%                   0%
ohsquat          100%  100%    84/84           0%                   0%
wlunge           100%  100%    87/87           0%                   0%
sidelunge        100%  100%    87/87           0%                   0%
squatjump        100%  100%    87/87           0%                   0%
skull            100%  100%    76/76           8%                   0%
thruster         100%  100%    86/86           0%                   0%
flutter          100%  100%    84/84           8%                   8%
vup              100%  100%    83/83           0%                   0%
pistol           100%  100%    87/87           0%                   0%
legcurl          100%  100%    84/84           0%                   0%
jumplunge        100%  100%    87/87           0%                   0%
tuckjump         100%  100%    86/86           0%                   0%
snatch           100%  100%    87/87           0%                   0%
```

## Earlier: 2 December 2026
Measured with `SIM_BENCH=1 npx vitest run tests/rep-bench.test.ts` (frontend/web): every camera exercise filmed 12 times by the
simulated body (tests/sim) on laptops and phones, from angles near the recommended one, with tracking noise and dropped
frames; each rep goes to 65-100% of the full movement. Half reps (12-28% of the movement) and standing still must not count.
Seeds 101-112, which were not used for tuning. Real volunteers' recordings (`npm run rep-eval`) remain the final judge.

| | Before (G3) | After |
|---|---|---|
| Sets counted exactly right | 60% | 73% |
| Sets within one rep | 82% | 88% |
| Real reps counted | 89% | 93% |
| Half-rep sets with a count | 1% | 1% |
| Standing still with a count | 0% | 0% |

What changed: the depth a rep must reach ('down') was calibrated per exercise so a rep to about 60% of the full movement
counts while a quarter rep stays clear of it, as squats already did. 32 exercises changed; changes that made an exercise worse
on the bench were undone. Known weak spots: Superman lifts (a 7-degree movement, too small for one joint angle; needs a
lift-height signal), side bends, pull-ups, reverse flyes on some angles and plank shoulder taps.

## Per exercise (after)

```
exercise        exact  ±1   reps counted   half-rep sets counted   still counted
sidebend           8%   33%    62/86           0%                   0%
superman          25%   42%    66/86           0%                   0%
revfly            25%   50%    67/87           0%                   0%
cleanpress        33%   50%    60/84           0%                   0%
pullup            17%   58%    68/87           0%                   0%
shouldertap       25%   58%    70/87           0%                   0%
sideleg           25%   67%    66/84           0%                   0%
goodmorning       42%   67%    70/87           0%                   0%
front             50%   67%    66/76           0%                   0%
wallpush          33%   75%    74/86           0%                   0%
pushup            42%   75%    74/87           0%                   0%
crunch            42%   75%    74/87           0%                   0%
row               58%   75%    71/83           0%                   0%
decline           58%   75%    76/84           0%                   0%
seatrow           42%   83%    74/84           0%                   0%
dip               42%   83%    72/83           0%                   0%
hammer            50%   83%    78/87           0%                   0%
nordic            50%   83%    78/87           0%                   0%
donkey            58%   83%    80/87           0%                   0%
flutter           58%   83%    77/84           0%                   0%
legext            58%   83%    79/87           0%                   0%
bench             67%   83%    70/76           8%                   0%
kneepush          75%   83%    80/86           0%                   0%
burpee            75%   83%    81/87           0%                   0%
buttkick          75%   83%    76/86           0%                   0%
hspu              75%   83%    72/81           0%                   0%
rdl               58%   92%    77/83           0%                   0%
hipthrust         58%   92%    81/87           0%                   0%
raise             67%   92%    71/76           0%                   0%
bridge            67%   92%    81/87           0%                   0%
overhead          67%   92%    80/86           8%                   8%
conccurl          67%   92%    81/86           0%                   0%
pullover          67%   92%    77/86           0%                   0%
hangleg           67%   92%    78/84           0%                   0%
wcalf             75%   92%    69/76           0%                   0%
kbswing           75%   92%    80/84           0%                   0%
deadlift          83%   92%    83/86           0%                   0%
pikepush          83%   92%    83/86           0%                   0%
incline           92%   92%    82/84           0%                   0%
knee              67%  100%    77/81           0%                   0%
latpull           67%  100%    80/84           8%                   0%
uprow             75%  100%    73/76           0%                   0%
inclinebench      75%  100%    77/80           8%                   0%
kickback          83%  100%    84/86           0%                   0%
skull             83%  100%    74/76           0%                   0%
revcrunch         83%  100%    85/87           0%                   0%
bulgarian         83%  100%    85/87           0%                   0%
highknee          92%  100%    85/86           0%                   0%
climber           92%  100%    83/84           0%                   0%
thruster          92%  100%    85/86           0%                   0%
birddog           92%  100%    83/84           0%                   0%
bicycle           92%  100%    83/84           0%                   0%
punch             92%  100%    75/76           0%                   0%
squat            100%  100%    76/76           0%                   0%
curl             100%  100%    81/81           0%                   0%
press            100%  100%    76/76           8%                   0%
situp            100%  100%    76/76           0%                   0%
lunge            100%  100%    76/76           0%                   0%
jack             100%  100%    81/81           0%                   0%
sumo             100%  100%    81/81           0%                   0%
calf             100%  100%    81/81           0%                   0%
legraise         100%  100%    86/86           0%                   0%
wsquat           100%  100%    87/87           0%                   0%
ohsquat          100%  100%    84/84           0%                   0%
wlunge           100%  100%    87/87           0%                   0%
sidelunge        100%  100%    87/87           0%                   0%
squatjump        100%  100%    87/87           0%                   0%
vup              100%  100%    83/83           0%                   0%
pistol           100%  100%    87/87           0%                   0%
legcurl          100%  100%    84/84           0%                   0%
jumplunge        100%  100%    87/87           0%                   0%
tuckjump         100%  100%    86/86           0%                   0%
snatch           100%  100%    87/87           0%                   0%
```
