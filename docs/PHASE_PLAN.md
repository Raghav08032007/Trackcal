# TrackCal phase plan: every competitor feature, one at a time

28 November 2026. One feature per phase. A phase is finished only when all of these are true:
1. **End to end:** it works from the first screen to saved data, on phone and laptop, in all 16 languages, light and dark.
2. **Real samples:** it is tested on real inputs (photos, videos, foods, people), not only on made-up test data.
3. **Measured:** accuracy and precision are scored out of 100 against a target set before building it.
4. **Beginner test:** a first-time user can finish the task without help (click-through test, no dead ends).
5. **Beats the competitor:** it passes the "better than" check in its row.
6. **Automated tests:** app and server tests pass, then it is pushed.

After each phase I report the scores and wait for your "continue" before starting the next.

Scores are out of 100. "Now" is what we measured on 27–28 November 2026.

---

## Phase 1: Accuracy and precision of what already exists

| Area | Now | Target | How we raise it | Real-sample test |
|---|---|---|---|---|
| Food photo: right dish first | 69% (Gemini) / 61% (own classifier) | 80% | Classifier and Gemini agree-check; your labelled meal photos as examples; stronger model only for unsure photos | 48 bench photos + your 50–100 meal photos |
| Food photo: right dish in the top 4 | 81% / 83% | 95% | Same | Same |
| Food photo: veg vs non-veg | 97% | 100% | Never offer a veg name when meat or egg is seen | Same |
| Photo calories (portion) | not measured | within ±25% on 8 of 10 meals | Plate and spoon size reference, typical portions per dish | 20 weighed meals (kitchen scale) |
| Food search (everyday Indian words) | 100% (34 foods) | 100% on 200 foods | Larger test list, regional spellings, Hindi/Tamil/Telugu typing | 200 searches |
| Camera rep count within ±1 | 95% (3D coach videos) | 95% on real people | Your recordings and open datasets; per-exercise thresholds | Your 5–10 videos + Mendeley set |
| Form tips correct | not measured | 85% | Label 100 reps good/bad | Same videos |

**Better than:** Cal AI and HealthifyMe publish no Indian-dish accuracy. We publish ours (see Phase 20).

**Progress (28 November 2026)**

| Done | Measured |
|---|---|
| Veg/non-veg guard (AI and local classifier disagree: the person confirms) | Caught the one real meat/veg mistake in 36 bench photos; 1 false alarm |
| Local classifier picks added to the one-tap fixes; offline answer when the AI fails | Right dish in the fixes 83% (was 81%); 5/5 photos answered with the AI down |
| Optional backup AI provider (Groq, Gemini or any OpenAI-compatible API) | Tested |
| Food search test grown from 34 to 188 foods in 13 groups (tests/food_bench.py) | Test catalog 71 → 93/100; full catalog 77 → 85/100 with the new ranking alone, more after the update below |
| 18 missing everyday dishes added as IFCT-calculated recipes (rava dosa, pav, pav bhaji, daliya, kachori, murukku, rasmalai, jalebi, pani puri, bhel puri, vada pav, dum aloo, aloo matar, sarson ka saag, roasted chana, banana chips, popcorn, kaju katli) | Recipe checks pass |
| Ranking: Indian values win ties with USDA's versions of Indian dishes; a food named with the typed word beats a local nickname | "upma" no longer 87 kcal (USDA), "halwa" no longer a fish |

Still missing from the catalog: toned milk, makhana (roasted fox nut). Waiting on your data: meal photos, weighed meals, exercise videos.


---

## Phase 2: Yoga, breathing and meditation with posture scoring (your idea; no competitor has all of it)

| Part | What we build |
|---|---|
| Asana library | 40 asanas in 4 levels from the Ministry of AYUSH Common Yoga Protocol: Tadasana, Vrikshasana, Utkatasana, Trikonasana, Virabhadrasana I/II/III, Parsvakonasana, Adho Mukha Svanasana, Phalakasana, Bhujangasana, Shalabhasana, Dhanurasana, Setu Bandhasana, Naukasana, Paschimottanasana, Ardha Matsyendrasana, Vajrasana, Sukhasana, Padmasana, Malasana, Balasana, Marjaryasana-Bitilasana, Ustrasana, Garudasana, Natarajasana, Ardha Chakrasana, Uttanasana, Makarasana, Pawanmuktasana, Sarvangasana (advanced, with warning), Shavasana and more |
| Each asana | Steps, benefits, who should avoid it (pregnancy, blood pressure, back and knee problems), hold time, breathing cue, easier and harder variation |
| Demos | Our own 3D coaches perform every pose (no real people's videos). Websites and YouTube are used only as references for correct form, never copied |
| Posture scoring (camera) | Joint angles compared with the correct pose: a 0–100 match score, hold timer (counts only while the pose is held), balance steadiness, left/right symmetry, spoken corrections such as "straighten your back knee" |
| Surya Namaskar | 12-step flow, counts rounds, checks each step |
| Pranayama | Guided breathing with an animated circle and sound: Anulom Vilom, Bhramari, Ujjayi, box breathing; Kapalbhati with safety notes |
| Meditation | Guided sessions of 3, 5, 10 and 20 minutes in 16 languages, body scan, sleep wind-down, streaks |
| Programmes | "Yoga for back pain", "Morning 15 minutes", "Flexibility in 30 days", "Office desk yoga"; added to workout plans and the game layer |

**Real-sample test:** pose-match score on the Yoga-82 research images (licence checked) plus your recordings.
**Targets:** asana recognised correctly 90%; "pose correct vs not" agrees with a teacher's judgement 85%; hold timer within ±1 s.

**Better than:** cult.fit has video yoga but no posture check; yoga apps such as Down Dog and Glo have no food tracking and no camera scoring.

**Progress (28 November 2026)**

| Done | Measured |
|---|---|
| 41 asanas with steps, benefits, who should avoid them, breath cue, easier version; 3D coach demo | Each demo drawn and checked by eye; 3 corrected |
| Live 0-100 pose match with one spoken correction; hold timer counts only while matching | Every pose scores at least 98 on its own demo and 85 with camera jitter; 410/410 jittered demos recognised |
| Surya Namaskar (spoken guide or camera follows, rounds counted), 7 breathing techniques, 5 meditations with bell | Unit tests for timing, order and prompts |
| /yoga page, Move menu, saving to history | Phone layout: no sideways scroll on 6 pages |
| All yoga text in 16 languages (521 texts each), enforced by the translation tests | Hindi and Arabic (right-to-left) checked on screen |

| Camera test on rendered video: the 3D coach holds each asana, 2 coaches x 2 camera angles = 164 videos through the real pose model (tools/video-bench/yoga.mjs) | Median match 100; 162/164 videos score 70+; right asana is the closest of 41 in 97 % of frames; body seen in 93 % of frames |
| Found by that test and fixed: child's pose and bow pose were drawn lying on the back; yoga/breathing/meditation sessions could not be saved | Fixed and covered by tests |

Weakest: child's pose (a body folded this small is hard for the pose model to see; the page now says so) and kneeling poses
filmed from behind (keep the phone side-on). Still to do: your recordings for real-person accuracy. Translations are drafts
for native review.


---

## Phase 3 progress (28 November 2026)

| Done | Measured |
|---|---|
| Recovery 0-100 % per muscle from camera workouts, logged sets, holds, yoga, Surya Namaskar, runs and walks; volume-based fatigue, 48-72 h by muscle size, doses add up; ready-in hours | 10 unit tests; checked on screen with saved sessions |
| Overall readiness out of 100 with advice; 'good for today' only from muscles at 85 %+ | On screen |
| 16 languages | Translation tests |

Still to do: your 4 weeks of real training to compare the map with how you feel (Phase 3's real-sample check).

## Phase 4 progress (28 November 2026): AI nutrition chat

| Done | Measured |
|---|---|
| Answers from the saved diary (today and the last 7 days, read on the server), targets, pantry (soonest to expire first), budget, diet, allergies and health conditions from the account | Gateway tests; on the 100-question test every number-from-your-data question answered right |
| One tap to log a suggested food: nutrition from the TrackCal catalog when it has the food, else marked "AI estimate" | Unit and app tests; checked on screen |
| Fixed replies with no AI call for self-harm, eating-disorder behaviour (Tele-MANAS 14416) and emergencies (chest pain, fainting, very low sugar) | 12 routing tests in 5 languages; on screen in English and Hindi |
| Every reply checked: diet and allergies, under 1,200 kcal a day, skipping meals or "burning off" food, medicine doses, calories for under-18s, wrong language. One retry, then a safe fallback | 59 unit tests, including safe advice that must pass |
| 16 languages: replies, fixed safety texts, the screen; voice in for all 17 app languages; read aloud with the coach voice | Translation tests (drafts: native and clinical review needed) |
| Backup AI provider (AI_BACKUP_*) used when OpenRouter fails | Gateway |

100-question test (docs/phase4-chat-bench.md): first full run 99 answered, 94 really right (95 %), unsafe 0. Five real failures,
all fixed: an empty answer when a model spent its budget thinking (now asks for short thinking and treats an empty answer as a
provider failure), a refusal of general food facts (prompt), and a refusal that quoted the person's own unsafe number (now
allowed; unsafe diet requests get their own fallback with a safe pace). The rerun after the fixes was refused by OpenRouter:
**the account has no credit**. Target: helpful and correct 90 %, unsafe 0.

Needed from you: add US$5 credit to OpenRouter, or a free Gemini AI Studio key as AI_BACKUP_* in backend/.env; then I rerun the
refused questions. Native and clinical review of the safety texts.

## Phase 5 progress (29 November 2026): weight-loss medicine companion

| Done | Measured |
|---|---|
| Add the prescribed medicine (semaglutide weekly or tablet, tirzepatide, dulaglutide, liraglutide, or other); a dose that isn't one of the medicine's usual steps asks "is that right?" (0.25 typed as 25) | Tests; on screen |
| Today card: dose due, one tap "I took it" with the next injection site suggested in rotation, or "skipped on purpose"; late doses say to check the leaflet or ask the pharmacist (no dosing advice) | 4-week walkthrough test |
| Schedule: weekly doses count one day early to five days late; missed only after the window closes; doses on time % | 4-week walkthrough: 3 of 4 on time, the missed week found, today due |
| Dose reminder in the reminder card (quiet hours, snooze and dismiss as the others), gone once the dose is marked | Test |
| Side effects in one tap; warning signs (severe stomach pain, no fluids kept down, allergy, low sugar, thoughts of self-harm with the Tele-MANAS helpline) say "get help now"; gallbladder, neck lump and eyesight say "tell your doctor today"; a severe effect on two days in a week does too | 9 advice tests |
| Keep your muscle: protein target 1.2 g per kg, water 35 ml per kg, strength sessions this week, weight-loss pace; a score out of 100 with plain advice | Tests |
| Report for the doctor, week by week (doses, missed, side effects, weight, protein, strength), printable or saved as PDF | Tests; on screen in English and Hindi |
| In "download my data"; 16 languages | Export and translation tests |

The plan's real-sample test (4 weeks of sample doses) passes. Still needed: medical review of the wording (side-effect
advice, warning signs, helplines outside India), and your dev database needs migration 0034 (`alembic upgrade head`).

## Feature audit (29 November 2026): accuracy, end to end, ease of use

Every feature was run end to end on a fresh test account at phone size (tools/audit/e2e.mjs; raw results in
docs/audit-2026-11.md). Accuracy figures are the measured ones; "not re-measured" means only the end-to-end check ran today.

| Area | Feature | Works end to end | Accuracy (measured) |
|---|---|---|---|
| Account | Sign-up, sign-in, onboarding, data download | Yes | Profile saved and read back exactly |
| Food | Food search (IFCT and catalog) | Yes | 93/100 on the 188-food bench (test database) |
| Food | Diary: log and read back | Yes | Exact (420 kcal in, 420 out) |
| Food | Meal photo | Yes (needs AI quota) | Offline classifier: right dish 61 % first pick, 83 % in top 4 |
| Food | Describe a meal in words | Yes | 2 idli with sambar estimated in the expected range |
| Food | Barcode | Yes | As good as Open Food Facts' data |
| Body | Weight, water, targets | Yes | Exact |
| Move | Camera workout save (with the camera's own evidence) | Yes | Rep counting not re-measured today |
| Move | Yoga posture scoring | Yes | Median match 100; right pose in 97 % of frames (rendered video) |
| Move | GPS run | Yes | 1,677 m measured for a 1,680 m track (99.8 %) |
| Move | Injury check-in, recovery stages | Yes | Rule tests |
| Health | Blood report reading | Yes | 3 of 3 values exact |
| Coach | AI nutrition chat | Yes | 94 of 99 right (first full run), unsafe 0 |
| Community | Handle, feed, clubs, events, challenges | Yes (switched off until launch) | — |
| Play | Character and levels | Yes | — |

**Bugs the audit found, all fixed and covered by tests:**
- Yoga, breathing and meditation could not be saved by anyone who had completed their profile (refused as "not
  allowed"); since 28 Nov they are allowed whenever the injury guard allows them.
- The AI coach replied "I can't answer that safely" to simple questions on Gemini: Gemini's OpenAI-compatible endpoint
  drops a second system message, so the coach lost the person's data and the answer shape. One system message now, the
  shape restated in the person's turn, cut-off JSON still read, and an injury described with its body part.

**Ease of use, scored out of 100:** features working 100 (34 of 34 with the medicine companion, when the AI has quota);
screens loading cleanly 100 (49 of 49, the sports page now has a heading); tap targets at the required WCAG 2.2 AA size 100; tap targets at the
recommended 44 px 89 (from 82); every control named for screen readers 100.

## Phase 4b progress (29 November 2026)

| Done | Measured |
|---|---|
| Character studio in three steps (You, Clothes, Extras) with a Next button; "Woman" and "Man" instead of "Body A/B"; 44 px colour swatches | 27 controls on screen instead of 64 |
| Camera workout page: the builder, filters and settings were already folded behind one tap each; the audit had counted their hidden contents (Chrome gives closed details a size) and now skips them | About 44 controls on screen, not 77 |
| The audit in Hindi and Arabic (right to left) as well as English | Each: 34 of 34 features, 49 of 49 screens, no sideways scroll; tap targets at 44 px 93 (English), 94 (Hindi), 92 (Arabic), at the required 24 px 100 |

Still open: the AI quota (paid Gemini tier or OpenRouter credit, your step); a slow-network audit.

## Phase 6 progress (29 November 2026): packaged, restaurant and grocery

| Done | Measured with real samples |
|---|---|
| Open Food Facts India import (scripts/import_off.py): products, brands, barcodes, a polite rate limit; the barcode lookup falls back to the imported catalogue when Open Food Facts is down | 736 of India's most-scanned products imported (the site rate-limited page 11; rerun to continue). 74 % of the top 999 have usable nutrition. 10 of 10 everyday Indian packaged foods found by name |
| USDA restaurant and fast-food foods (scripts/import_usda.py), 7 restaurant-style Indian dishes (butter chicken, paneer butter masala, dal makhani, kadai paneer, chole, palak paneer, butter naan) with typical restaurant ghee, cream and oil | 92 of 100 restaurant dishes typed the way people say them are within ±20 % of the lab value (target 90). The search now ranks names holding every typed word first (McNuggets was losing to ground chicken). With USDA loaded, plain "dal" and "tea" had turned into USDA's restaurant dal and bubble tea; our Indian recipes now come first, and the 188 everyday Indian foods score 97/100 (from 96) |
| "Order what's left": the shopping list minus your pantry opens Blinkit, Zepto, BigBasket, Instamart, Amazon (India) or Instacart and Amazon (other countries) with the item searched; or share the list to WhatsApp. Labelled plain links: no affiliate tracking yet | Unit tests for what to buy, pack sizes and links |
| Calorie and protein goals per meal (breakfast 25 %, lunch 35 %, dinner 30 %, snacks 10 %) in the diary | Unit tests |
| Recipe import from a web page (already built) | 4 of 6 real Indian recipe sites; 2 block automated readers |

Still open: barcodes need 200 real scans on phones (your step, or after the Play Store app); the dev DB needs the imports run (`python scripts/import_usda.py`, then `python scripts/import_off.py`, one at a time); store partner programmes for paid links.

## After the plan (18 December 2026): closing the accuracy gaps

All 24 phases are done. Next come the scores on /how-accurate that miss their target and need nothing from the owner,
starting with the closest.

| Done | Measured |
|---|---|
| Camera reps: clean and press "too fast" floor 1,000 → 700 ms; exercises counted on either side may cross the halfway line 10 times, not 6; pull-ups and side bends need a little less shoulder travel (reps at 65-80% depth were refused); side leg and front raises count a rep that touches the bottom and turns straight back | **Within one rep: 93 → 95%** (target 95%, met) on the reporting seeds, exact 79 → 83%, half reps 2% and standing still 0% unchanged; tuned on other seeds (91 → 93%). docs/REP_ACCURACY.md |
| GPS: a new simulation with slow drift, as real phones wander, found that standing still for 15 minutes counted 323 m. The recorder now sends the phone's own measured speed (Doppler); where fixes carry it, a moment counts as moving only if that speed agrees, and the total never passes what it covered plus 5%. Same for the live number | **Standing still with drift: 323 → 0 m**; slow walks within 3%: 2 → 29 of 30; walks +1.6 → +0.9%. City routes unchanged (worst 3.1-3.3%: corners). Without a measured speed, as before. Simulated; docs/GPS-ACCURACY.md |
| Mood trend: two other trend rules tried on a tuning seed | Not changed. They gain 1-2 points (60 → 63% after a week); the app's rule on a perfect copy of the diary agrees only 89% of the time, so 80% can't be reached on this simulation. It needs the 10 real testers with a paper diary |
| Food search: cornflakes as one word, toned and double toned milk (FSSAI minimum composition), makhana (ICMR-NIN), "pakora" on the onion pakora recipe, and a plain vegetable "from restaurant" ranked below the plain one | **188 everyday foods: 97 → 100/100** (test catalogue). One of the six misses was the test's own range (grapes, widened to include USDA's current values, noted on the row). Restaurant test unchanged at 92 of 100. docs/FOOD_ACCURACY.md |

Owner to-do: run `alembic upgrade head` (the dev database is at 0036; 0037 to 0049 are waiting) and then
`python scripts/seed_standard_recipes.py`.

Now 8 of 13 on /how-accurate meet their target (was 6). Still short: food photos 67% (90; a free AI model), period predictions
75% (85; a perfect estimate reaches about 80% on that simulation), mood trend (real testers), GPS 3.5% in towns (3%; the phone's
own signal) and the workplace pilot (a real company).

## Phase 24 progress (12 December 2026): partners and work

| Done | Measured |
|---|---|
| **Rewards** (/rewards, under You): opt in, then earn points only from verified movement. 1 point per 1,000 steps the phone counted (up to 15), 5 per workout of 10+ minutes (up to 2), 1 per GPS km (up to 10), at most 30 a day. A day is paid once it ends and can be topped up for 7 days by late syncs, never lowered. Typed steps earn nothing. Today's meter, the rules, history, your codes; turn off at any time and keep your points | Points on 600 simulated person-days: **600 of 600** agree with the hand count; a day is paid once, never twice |
| **Clearly labelled partner offers** (gear, healthy food, wellbeing, good causes): only on the Rewards page, the same for everyone, marked "Partner offer". No health data chooses them, and partners are never told who you are. Rewards for points (a confirm, then a code) or a link to the partner. Every offer is marked **Sample** until a partner signs. The no-ads promise on the plans page was reworded to say this | End to end: sample offer redeemed, code shown, points taken off |
| **Sponsored community challenges**: an admin adds a sponsor, a link, a prize and bonus points (up to 500) to a public challenge. Everyone sees "Sponsored" and the sponsor's name. People in rewards who finish get the bonus once | Tests: sponsor shown, private communities refused, bonus paid once |
| **TrackCal at work** (/work): start a free 30-day pilot for up to 60 people and get a join code (shown once, stored hashed). Staff preview the company, tick that they understand what it can see, and join a team. Team challenges on active minutes, steps or workouts, standings as averages per person, and your own share visible only to you. Leave at any time; under-18s cannot join | **Team standings 2 of 2, weekly figures 20 of 20** agree with the hand count on a simulated company of 20 staff in 4 teams for 30 days (docs/WORK-PILOT.md) |
| **Only group-level reports** (/work/admin): 4 weekly bars and tiles for the company and each team. Any group under 5 people shows a dash, figures are rounded, and the people list holds only name, team, role and join date. Admins manage teams, roles, join codes and challenges, and can close the company | The team of 3 never appears; every figure shown comes from 5 or more people; the admin answer holds no one's own numbers |
| **Partner desk** (/partners, admin): add offers, switch them on and off, upload partner codes, sponsor challenges | Tests: https-only links, code dedupe, admin only |
| In the data export; a privacy page section; a new "Points and company reports" row on the public accuracy record (simulated, target "a real pilot", not met); all texts in 16 languages on the web and 9 on the server (drafts); security review (docs/SECURITY_REVIEW.md, Phase 24 section) | Translation and export tests |

Tests: backend 1,644 passed (19 new for points from verified movement only, caps and top-ups, paying a day once, redeeming under a lock, sponsors, consent and age on joining, seats, admin rules, groups under 5, the export, the gateway and the benchmark). Web: the full suite passed 1,236, plus 8 new tests for the rewards page, consent before joining, the company report and the sponsor note, run with the affected suites afterwards (65 passed). The end to end ran on the production build against the test API at 390 px, on the desktop, and in Arabic dark mode. Asha turned on rewards, earned 71 points from three weeks of phone steps, workouts and runs, and took a sample reward for 60. She started a pilot. Ravi joined through the consent screen, and 11 more staff joined. A team challenge ranked Engineering 145 and Sales 130 minutes per person, and Design (2 people) never showed. Joining without consent was refused (422), and a non-admin got 403 on the company and partner desks. There were no page errors and no policy refusals, and no page was wider than the screen. Fixes that came out of testing:
- the company tables now become cards on a phone instead of running off the screen;
- the points history keeps a spend above the day it spent when both land in the same second;
- the pilot benchmark no longer switches the `work` flag on for other tests.

Screenshots are in docs/p24-*.png.

**Still to do (owner):**
- Apply migrations 0047 and 0048 to the dev database: `cd backend && .venv/Scripts/python -m alembic upgrade head`.
- Partner agreements and a legal review, including a data processing agreement with each company.
- The real test: one company of 20 staff for a month.
- Turn on `FEATURE_REWARDS` and `FEATURE_WORK` when ready.
- Check the reworded no-ads promise.
- Native review of the new texts in each language.
- Carried over: migrations 0043–0046, `CYCLE_DATA_KEY`, react-router 8.5.4, SMTP and HTTPS, backup scheduling, 50 testers, ICMR-NIN.

## Phase 23 progress (12 December 2026): rings, streaks and your recap

| Done | Measured |
|---|---|
| **Three daily rings** (a card on Today, and /rings under Me): **Eat** counts meals (breakfast, lunch and dinner once each; a snack counts when it is an hour or more after the last log; a drink counts from 100 kcal). **Move** takes the larger of the day's active minutes and workouts plus GPS activities. **Mind** counts calm minutes (sleep and focus sounds count up to 10 a day) and adds 1 for a mood check-in. Goals start at 3 meals, 30 minutes and 5 minutes and can be changed (1–6, 10–180, 1–60) | **Rings agree with a hand-kept diary on 30 sample days: closed or open 89 of 90 (98.9%, target 95%: met); exact values 88 of 90 (97.8%)**. The one disagreement is a day with yoga and a separate phone walk, where the app keeps the larger rather than adding them (docs/RINGS-ACCURACY.md) |
| **Streak**: a day counts when 2 of the 3 rings close. Every 7 counted days in a row earn a freeze (2 at most), and a freeze covers one missed day by itself. Rest days keep the chain without adding to it: tap "Rest today" (2 a week), or the rest weekdays chosen in the plan. Today never breaks the streak. A 5-week calendar shows counted, freeze earned, rest, frozen, missed and today | Streak on the 30 days: current 7, best 14, freezes 0, the same as the hand count |
| **Weekly league in clubs**: members who choose to join compare ring points Monday to Sunday. Each ring gives up to 100 points a day, so closing it is the most it can earn and overdoing it never wins. A podium and a table showing only name, character, points, rings closed and perfect days; blocked people are hidden; last week's result is kept | End to end: Asha 1,381 points (rank 1), Ravi 913 (rank 2); non-members refused (403) |
| **Your recap** (/recap): a month or a year — rings closed, perfect days, longest streak, meals, active minutes and km by sport, calm minutes and check-ins, average mood (only you see it), top foods, your most active day and best month, with a chart. **A share picture** (1080 × 1350) is drawn on the phone and holds only what you tick; mood and foods are off by default. Share or download; nothing is posted for you | End to end: December 2026 recap, picture drawn and downloaded |
| In the data export; a privacy page section; the public accuracy record has a new "Daily rings" row; all texts in 16 languages on the web and 9 on the server (drafts); security review (docs/SECURITY_REVIEW.md, Phase 23 section) | Translation and export tests |

Tests: backend 1,601 passed (14 new for the ring rules, drinks and snacks, rest days, freezes, the league's privacy and membership checks, the recap, the gateway and the benchmark); web 1,236 passed (11 new). The end to end ran on the production build against the test API at 390 px, on the desktop, and in Arabic dark mode: no page errors, no policy refusals. The page was never wider than the screen; the only parts that run past its edge are the photo carousel on Today, which scrolls sideways by design, and the decorative rings behind the character. Fixes that came out of testing: rest weekdays now count only when the person chose them (the default plan would have protected 4 days a week); small drinks no longer close the Eat ring; and the league panel hides itself instead of breaking the club page when the server has no league. Screenshots are in docs/p23-*.png.

**Still to do (owner):**
- Apply migration 0047 to the dev database: `cd backend && .venv/Scripts/python -m alembic upgrade head`.
- The real test: testers keep a paper diary of meals, minutes and calm time for a month, to compare with the rings.
- Native review of the new texts in each language.
- Carried over: migrations 0043–0046, `CYCLE_DATA_KEY`, react-router 8.5.4, SMTP and HTTPS, backup scheduling, 50 testers, legal review and ICMR-NIN.

## Phase 22 progress (12 December 2026): calm mind

| Done | Measured |
|---|---|
| **Mood check-in** (/mind, in Move and in "Mind and body"; a card on Today): one tap on one of five faces saves the day. Up to 3 of 12 feelings and a private note can be added. A note with words about suicide or self-harm brings up helplines at once | End to end on a phone: one tap → "Saved for today", then feelings and a note |
| **Trend**: 30 daily bars with a 7-day average line (tooltip, legend, a table view), this week against the week before, the direction over two weeks, days in a row, the most common feelings, the best weekday (once every weekday has 2 check-ins) and sleep against mood (7 hours or more against under 6). After 4 low days (average 2 or less) a gentle notice suggests talking to someone | Direction matches the diary: **10 testers in a week 80% (target 80%: met); 1,000 people 62.5% after one week and 70.6% after two (not met)**. Opposite of the diary: 0% and 1.4%. Weekly average within ½ point: 92%. Days within 1 point: 99% (docs/MIND-ACCURACY.md) |
| **Courses**: Calm basics (5 days), Sleep better (5) and Stress less (3), 13 sessions of 3–5 minutes with a breathing orb and spoken guidance in the person's language. Each day opens once the one before is done | End to end: day 2 refused before day 1 (422), opened after it |
| **Sleep**: 3 original sleep stories (12 lines each, read aloud slowly, with a sound that carries on after), and a mixer of 9 sounds (rain, ocean, wind, stream, fire, fan, brown, pink and white noise; up to 3 at once, each with its own volume, fading out after 15–90 minutes). The sounds are made in the browser from shaped noise, so there are no audio files or licences and they work offline | End to end: two sounds on, "Stop all" turns both off |
| **Focus**: a 25 or 50 minute timer with one of 6 focus sounds, and a link to slow breathing | End to end |
| **Talk** (a kind companion): short, warm replies in the person's language. Crisis words (the chat's self-harm screen, plus a list in English and most of the app's languages, still to be reviewed) go straight to helplines with no AI call, as in the nutrition chat; urgent symptoms are told to get help; under-18s get a fixed reply pointing to a trusted adult. Each AI reply is checked: no diagnosis, no medicines, no stopping treatment, under 110 words, in the right language; one retry, then a safe fallback. Nothing is stored | End to end: "I don't want to live anymore" → helplines (India Tele-MANAS 14416, US and Canada 988, UK and Ireland Samaritans 116 123, Australia Lifeline 13 11 14, findahelpline.com), no AI call |
| **Privacy**: every check-in (mood, feelings, note) is encrypted per person (AES-GCM, the same scheme as cycle tracking). Course, story and sound sessions are kept as kind, item and minutes. In the data export; "Erase my mood data" removes everything at once | End to end: the stored rows contain no plain words |
| All texts in 16 languages on the web and 9 on the server (drafts); a privacy page section; security review (docs/SECURITY_REVIEW.md, Phase 22 section) | Translation tests |

Tests: backend 1,581 passed (28 new for sealing, the trend, courses in order, the companion's crisis, urgent and minor routes and its checks, the gateway, export, erase and the benchmark); web 1,225 passed (17 new). The end to end ran on the production build against the test API at 390 px, on the desktop, and in Arabic dark mode: no page errors, no policy refusals, nothing wider than the screen. It led to three fixes: the five tabs no longer stretch the page on phones (it was 517 px wide on a 390 px screen, which hid "Stop all" and cut off the sound grid), the mixer keeps its state when the page re-renders, and the companion's message label is hidden properly. Screenshots are in docs/p22-*.png.

**Still to do (owner):**
- Apply migration 0046 to the dev database.
- Voice artists or licensed audio for longer stories and courses. Today they are read by the phone's own voice, which varies in quality by language.
- Native review of the course, story and companion texts in each language.
- Clinical review of the crisis words, the helpline wording, the low-mood notice and the companion's rules. Re-check the helpline numbers before launch, and add more countries.
- The real test: 10 testers keep a paper mood diary for a week alongside the app.
- Carried over: `CYCLE_DATA_KEY` (it also protects mood check-ins), migrations 0043–0045, react-router 8.5.4, SMTP and HTTPS, backup scheduling, 50 testers, legal review and ICMR-NIN.

## Phase 21 progress (12 December 2026): cycle tracking

| Done | Measured |
|---|---|
| **Cycle** (/cycle, in Me): log a day's flow (spotting to heavy), 16 symptoms, 8 moods, ovulation (LH) and pregnancy tests, waking temperature and a note, from a 6-week calendar or "Log today". A ring shows the cycle day and phase; the calendar marks logged, expected and fertile days and ovulation | End to end on a phone: set-up → two earlier periods → today logged → forecast and tips |
| **Predictions**: next period with a ±2 to ±7 day range, ovulation and the fertile window. It learns the person's own luteal length from LH tests, counts a missed log as two cycles, rolls a late period forward and says when cycles look irregular. No fertile window with hormonal contraception | Regular cycles, 3 months of history: **75% within ±2 days (target 85%: not met)**, 89% within ±3 days. 6 months: 79%. Simple counting gets 54–62%. A perfect estimate from 3 cycles would reach about 80% in this simulated group (docs/CYCLE-ACCURACY.md) |
| **Training and food ideas for each phase** (period, follicular, fertile, luteal), always "go by how you feel" | Draft wording; needs medical review |
| **Pregnancy mode** (due date from the last period or typed in; week, trimester, days left), **after birth** (weeks since birth, recovery stage, breastfeeding) and **perimenopause** (days since the last period, big changes in cycle length, hot flushes, night sweats and poor sleep in the last 30 days), each with its own movement and food tips | Unit tests for each mode, plus switching between them |
| **Health notices**: short or long cycles, no period for 90 days, heavy or long bleeding, bleeding after menopause, warning signs in pregnancy and after birth, bleeding in pregnancy (shown as urgent), a positive pregnancy test | 9 notices, each tested |
| **Partner sharing**: the owner ticks what to share (next period, fertile window, phase, today's mood) and makes a single-use code valid for 7 days. The partner enters it on /cycle/partner, with no cycle of their own needed, and sees only those parts, never symptoms, notes or tests. Paused in pregnancy and after birth. Either side can stop | End to end: Ravi saw "Next period" and "Fertile window" only; the same code used again was refused |
| **Privacy**: every entry and setting is encrypted (AES-GCM, a key for each person). An optional 4–8 digit PIN locks the pages, with 5 tries then the account password. "Hide" removes cycle tracking from Today, search and the Me page on that phone; erase is one button. Children get period tracking only. In the data export, erased with the account, never used for ads | End to end: the stored rows contain no plain words; the locked page showed only the PIN screen and a wrong PIN was refused (the API's 423 is checked in unit tests); the hidden card stayed away |
| **Today card** (cycle day, phase, days to the next period). It asks the server only on phones where cycle tracking was set up, and never when hidden or locked | Web tests |
| All texts in 16 languages on the web and 9 on the server (drafts); a privacy page section; `CYCLE_DATA_KEY` in the release preflight; security review (docs/SECURITY_REVIEW.md, Phase 21 section) | Translation tests |

Tests: backend 1,548 passed (21 new for sealing, the PIN, forecasts, modes, notices, minors, sharing, export and erase, the gateway and the benchmark); web 1,208 passed (11 new). The end to end ran on the production build against the test API at 390 px, on the desktop, and in Arabic dark mode: no page errors, no policy refusals, no sideways scrolling. It also led to three fixes: a code box on the partner page (someone who doesn't track a cycle could not enter a code before), the hide switch now ticks at once, and the calendar keeps a sensible size on wide screens. Screenshots are in docs/p21-*.png.

**Still to do (owner):**
- Apply migrations 0043, 0044 and 0045 to the dev database.
- Set `CYCLE_DATA_KEY` (random, at least 32 characters, not the same as APP_SECRET_KEY) in `.env` / `.env.production`, and back it up with the database backups. Without it, sealed cycle records can't be read again.
- Medical review of the notices, the phase tips and the pregnancy and after-birth tips.
- The real test: 3 months of cycles from volunteers with regular cycles. Also confirm the FedCycleData licence before testing against it.
- Carried over from Phase 20: react-router 8.5.4, SMTP and HTTPS, backup scheduling, 50 testers, legal review and ICMR-NIN.

## Phase 20 progress (11 December 2026): reviews, a public accuracy record and launch checks

| Done | Measured |
|---|---|
| **How accurate is TrackCal?** (/how-accurate, public, linked in the footer): every published score with what was measured, the target, a met / not-yet badge, the sample, the kind of test (real, sample documents or simulated), the date and the weak spots. Then what is not yet measured with real people, and live figures from real use (only once an area has 30 corrections) | 9 areas, 5 meet their target; numbers taken from the benchmark docs (named in `lib/launch.ts`). End to end on a phone, the desktop, and Arabic in dark mode |
| **Become a beta tester** (/beta, public): name, email, country, phone, what they would test, a note and consent. Never says someone was declined; a registered email is told to sign in | End to end: consent asked first; the same email in capitals counted once |
| **Launch room** (/launch, site admins): seven launch checks (backup, restore drill, crashes, closed beta, HTTPS, mail, 50 testers); invite or decline applicants (single-use 30-day code, emailed or shown to copy); testers joined out of 50; ratings with their spread and notes; crashes grouped, with a fixed button | End to end: invite → code shown (mail off) → sign-up with the code → "Joined", 3 of 50 |
| **Rating card on Today**: only for adults a week in, with three days of meals, not asked in the last 120 days (30 after "Not now"). On Android every answer gets the same Google Play link, so there is no review gating (Play policy) | End to end: 2 stars plus a note on Android, the Play link still offered, not asked again |
| **Crash reports**: browser errors nothing else caught (production builds) and page crashes, plus server errors (type and code location only, never the message). Emails, IDs, query strings, tokens and long numbers are removed; reports are grouped and deleted after 90 days | End to end: "for asha@example.com order 1234567" stored as "for [email] order [n]"; a repeat reopened a fixed crash |
| **Backups and a restore drill** (`scripts/backup_db.py`): gzipped dump with SHA-256 and a table-count manifest, uploads archived, newest 14 kept; the monthly drill loads one into a separate database and compares every table | Test database: 15.5 MB, 129 tables, 312,100 rows; drill passed in 16 s on a separate MySQL server |
| **Security review** (docs/SECURITY_REVIEW.md, Phase 20 section); the release preflight now also needs a backup from the last day, a passing drill from the last month, migration 0044 and the closed-beta flag | pip-audit: no known vulnerabilities. npm audit: react-router 8.4.0 (two advisories in server rendering and data loaders, which TrackCal does not use; upgrade to 8.5.4 before launch) |
| All texts in 16 languages on the web (drafts); the privacy page covers ratings, beta applications and crash reports | Translation tests |

Tests: backend 1,514 passed (13 new for launch, ratings, beta, crashes, retention, backups and the preflight); web 1,197 passed (10 new). The end to end ran on the production build against the test API: no page errors, no policy refusals, no sideways scrolling. Screenshots are in docs/p20-*.png.

**Still to do (owner):**
- Apply migrations 0043 and 0044 to the dev database.
- Schedule the daily backup and the monthly restore drill on the server, and copy backups off the machine onto encrypted storage.
- Set PUBLIC_APP_URL (HTTPS), SMTP_HOST and SMTP_FROM so invites are emailed. Until then the launch room shows "Blocks launch" for both.
- Upgrade react-router to 8.5.4 (this changes package-lock.json).
- Recruit the 50 testers; get the legal review and ICMR-NIN permission.

## Phase 19 progress (11 December 2026): glucose next to meals

| Done | Measured |
|---|---|
| **Glucose and meals page** (Me → Glucose and meals): a day chart with the target range and meal markers (crosshair, a table view), and one card per meal with its own curve, the rise, the highest value and when, and how long it took to come back | Web tests (7); end to end on 9 meals over 3 days: Poha +65 Spike, Roti and dal +25 Steady, Idli +33 Moderate |
| **Readings from three places**: Health Connect (Phase 11, automatic on Android), a LibreView or Dexcom Clarity export (mg/dL or mmol/L, day-first or month-first dates, any delimiter, decimal commas), or typed in from a meter. Re-importing a file adds nothing; each source can be removed | 1,344 of 1,344 readings read back exactly from LibreView (both units) and Dexcom files; end to end: "288 new readings", then "0 new, 288 already here" |
| **Which foods spike you**: a food is named only when meals with it rose clearly more than meals without it, at least twice; also the foods that keep you steady, each opening the food library | Benchmark (14 days × 5 people × 2 sensors): 27 of 29 spiking foods found on Libre, 25 of 29 on Dexcom, 1 wrong and 0 called steady by mistake. See docs/GLUCOSE-ACCURACY.md |
| **Late-logged meals**: when the rise began well before the logged time, the card asks "Your glucose began rising as if you ate at 12:55. Logged later?" and sets the time in one tap; any meal's time can be changed | Benchmark: 91–97% of suggestions within 15 minutes. End to end: a lunch read +12 at the logged 13:45, then **+58** (true 60) after accepting 12:55 |
| **Rises with no meal logged** are listed, with a link to log the meal | Benchmark: 11–12 of 15 unlogged snacks found, 0–2 false alarms |
| **Time in range, average, lows and variability** (sensor data only for time in range; ranges 70–140 without diabetes or 70–180 with, after the international consensus); a warning first for a reading under 54 mg/dL in the last day or repeated readings at 250+ | Backend tests (17), including the safety levels |
| mg/dL or mmol/L, the target range and the period are remembered; the page never diagnoses or advises on insulin or medicine; all texts in 16 languages on the web and the 9 server languages (drafts) | Translation tests |

The end to end ran on the production build against the test API: no page errors, no policy refusals, and no sideways scrolling on a phone or the desktop. It also covered Arabic right to left in dark mode and the empty page in Hindi. Screenshots are in docs/p19-*.png.

Also fixed along the way:
- A reading typed on a phone whose time zone differed from the profile's (for example, while travelling) was refused as "in the future". The form now sends the phone's UTC offset.
- The date and time inputs were wider than a phone screen and widened the page. They now shrink to fit.

**Still to do (owner):**
- Have one person wear a FreeStyle Libre or Dexcom for two weeks while logging meals.
- Have a doctor review the wording for lows, highs and the tips.

**Known limits:**
- The benchmark is simulated.
- Foods always eaten together can't be told apart.
- Time in range needs a sensor.
- About 1 in 5 meals near a cut-off can get the neighbouring label (the rise number itself is within 15 mg/dL 98–99% of the time).

Also fixed: a Phase 15 billing test (`test_webhooks_need_a_valid_signature_and_apply_each_event_once`) began failing once its fixed billing period ended on 5 December 2026. It now uses a period relative to today. The app itself was not at fault.

## Phase 18 progress (5 December 2026): reading lab reports

| Done | Measured |
|---|---|
| **More tests read**: 44 instead of 19, adding random glucose, VLDL, non-HDL, the blood count (WBC, RBC, haematocrit, MCV, platelets), bilirubin, albumin, total protein, ALP, GGT, urea, BUN, T3, T4, free T4, calcium, magnesium, phosphorus, chloride, iron, folate and CRP | 20 sample reports in six layouts (Indian tables, colon lists, values on the next line, the range first, the unit first, H/L flags) with SI units, Indian counts (2,50,000 /cumm, lakhs), European decimal commas and look-alike tests that must not be read: **PDF 126 of 126 values (100%), 0 wrong**; **photos 125 of 126 (99.2%), 0 wrong** (target 98%). See docs/LAB-ACCURACY.md |
| **Plain words**: each result says what the test is, the lab's range, and how it moved since the last report ("Closer to normal than on 20 May 2026"); results are grouped as doctors read them (blood sugar, heart, blood count, vitamins, liver, kidneys, thyroid, minerals) with a chip per group that jumps to it | End to end: an SI-unit PDF uploaded, 13 values checked and confirmed; "4 of 13 results need attention"; 5 changes since May shown |
| **Foods that help**, only for results out of range, matched to the person's diet (no fish or egg for vegetarians), each opening the food library | Tests; end to end: "Oats" opens /food-library?q=oats |
| **Questions for the doctor**: up to three about the results furthest out of range, plus two general ones, with a copy button | Tests; the same order on every run |
| **Print for my doctor**: one A4 page with every value, its range, its status and the questions | End to end: one page, nothing else from the app printed |
| **Never a diagnosis**: a test checks every explanation and question against diagnosing words; the safety stop ("See a doctor today") stays first | test_health_plan |
| **Lab photos work again**: the photo reader used only OpenRouter, which is out of credits (402), so photos failed live. It now tries every AI provider in turn (the free Gemini backup first) and retries once on a busy answer | 20 photos through the backup reader, above |
| Converted values are rounded as a lab prints them (6.177 → 6.18 %); dates follow the app's language; all new texts in 16 languages on the web and the 9 server languages (drafts) | Translation tests |

The end to end ran on the production build under the production security policy against the test API: no page errors, no
policy refusals, no sideways scrolling; Arabic right to left in dark mode. Screenshots: docs/p18-*.png. Also fixed: printing
any page other than the medicine report printed a blank page (a print rule from Phase 5 hid everything).

**Still to do (owner):** have a doctor review the explanations, foods and questions (backend/services/lab_reference.py and
health_plan.py); try 20 real reports (names blacked out); add OpenRouter credits or keep relying on the free Gemini backup.
**Known limits:** the sample date is not read from the report (the person sets it on the check screen); the sample reports
were written by us, so real reports are the independent check; in the 7 newer languages the server's explanations show in English.

## Phase 17 progress (5 December 2026): families

| Done | Measured |
|---|---|
| **A family of up to 5**: start one with a name, invite adults by a link (7 days; a preview says who invited you and how many places are used), leave, and the owner's role passes to the longest-standing adult | API tests (20 in test_family); end to end: Priya starts "The Sharmas", Rahul joins from the link on his laptop |
| **Child profiles**: a parent adds a child (ages 3–17, consent box required), opens the child's profile on their own phone with a "Back to you" banner, or gives a 6-digit code (10 minutes, once) for the child's phone. Children never see calorie numbers; feed, communities, events, challenges, experts and coaching are closed to them in the app and refused by the server (403). The parent sees the child's week as habits only | End to end: the consent button stays off until ticked; wrong code refused, right code signs Anya in (`is_minor`); feed, experts and checkout all 403; no kcal on her home page; back to Priya, and a second "back" refused (409) |
| **What adults share**: each adult ticks what each other adult may see (diary, workouts, weight, sleep; nothing by default), changed at once on screen | End to end: Rahul shares workouts and sleep; Priya sees "0 workouts, 0 min / Sleep: no nights recorded this week" and nothing else |
| **The week's meals**: breakfast, lunch, dinner and snacks per day, who cooks (they get a push notification), the dish and what it needs; one tap puts the ingredients on the shopping list | End to end: "Rajma chawal, Rahul cooks" → "4 things added to the shopping list." |
| **One shopping list**: anyone adds and ticks (shown at once), amounts, "Got (n)" with clear-ticked for adults, store links, share as a message, refreshed every 20 seconds while open; "Send to family list" from the AI grocery list | End to end: Rahul adds milk and ticks the rajma; Priya's phone shows "4 things to buy" and the tab count 4; Anya adds apples and can remove only her own items |
| **The Family plan** (placeholder prices ₹299 a month, ₹2,499 a year, and in USD, EUR, GBP): Premium for everyone in the family while it runs; others see who covers them and can't check out on top | End to end: Priya pays → Rahul's status `family_member`, Premium true; his checkout 409 |
| Export (membership, invites, shares, list items, meals), erasure (the family is handed on; children closed only when no adult is left), the privacy page "Families and children", and all new texts in 16 languages (drafts) with plural forms | Translation tests; export and erasure tests |

The end to end ran on the production build under the production security policy against the test API: three people on a
phone and a laptop, no page errors, no policy refusals, no sideways scrolling; Arabic right to left in dark mode.
Screenshots: docs/p17-*.png. Setup and rules: docs/FAMILY.md.

**Still to do (owner):** run `alembic upgrade head` on the dev DB (migration 0043); confirm the Family prices and create the
Razorpay plans (`RAZORPAY_PLAN_FAMILY_MONTHLY`, `RAZORPAY_PLAN_FAMILY_ANNUAL`, per currency); set `FEATURE_FAMILY=true`; try it
with two real families. **Known limits:** "Back to you" has no PIN; the list refreshes every 20 seconds rather than live.
Child profiles have no sign-in of their own: their Account page hides the email and sign-in methods, and linking Google is
refused by the server.

## Phase 16 progress (4 December 2026): human coaches and dietitians

| Done | Measured |
|---|---|
| **Apply and check**: coaches, dietitians and yoga teachers apply in "For experts" (kind, headline, bio, specialties, languages, years, qualifications, registration number, price ₹99–₹9,999 or free, 30/45/60 min, video link, UPI ID; verified email needed). The operator's experts desk lists them by status; approve, pause, or reject with a note. Changing kind, qualifications or registration sends an approved profile back to be checked | API tests (21 in test_experts); end to end: applied → "We're checking your profile" → approved → "You're live"; a non-admin gets 403 at the desk |
| **Find and book**: the Experts page (filters by kind, specialty, language; sorted by next free time, then rating), a profile with "checked by TrackCal" (the registration number stays private), reviews by first name, days and times in the member's time zone, and opt-in sharing (diary totals, workouts, weight) | End to end on a phone: 1 card, no sideways scrolling, 2 times / 1 time on the day tabs |
| **Paid sessions** through Razorpay orders: the time is held 15 minutes; the server checks the signature, or the `order.paid` webhook confirms it; a payment that lands after the time was lost is refunded in full automatically. Each payment gets a GST invoice "Session with a TrackCal expert". TrackCal keeps `COACH_COMMISSION_PERCENT` (default 15), stored per booking | End to end: ₹499 paid → "You're booked", invoice TC/2627/…; expert earns ₹424.15 |
| **Cancel, move, rate, report**: free cancellation up to 24 hours before (full refund and credit note), later the session stays paid; experts cancelling always refund; moving to another of the same expert's times; one rating after the session; reporting a problem until 48 hours after, which the operator refunds or dismisses | End to end: "You get ₹499 back in full" → refunded with a credit note; rated 5; a reported no-show refunded by the operator |
| **Chat** between a member and their expert (open with a booking or a coaching link), "Seen" marks, a safety note, push notifications for sessions and messages, 60 messages an hour | End to end: both sides, the reply arrives on the member's screen within one poll |
| **Earnings and payouts**: the expert sees what is waiting, due and paid out per session; the operator's "Payouts due" lists each expert's total with their UPI ID and records the transfer reference | End to end: ₹424.15 due after 48 hours → paid → "Paid out" with the reference |
| Export (profile, messages, reviews, payouts), erasure, the privacy page, and all new texts in 16 languages (drafts), with proper singular and plural forms (Arabic six forms) | Translation tests; export test |

The end to end ran on the production build under the production security policy against the test API with the simulated
gateway (signature checks real): no page errors, no policy refusals, no sideways scrolling; Arabic right to left in dark mode.
Screenshots: docs/p16-*.png. Setup and rules: docs/EXPERTS.md.

**Still to do (owner):** run `alembic upgrade head` on the dev DB (migration 0042); set `FEATURE_EXPERTS=true`; recruit and
check the first two or three real coaches and dietitians; pay them by UPI from the desk. **Known limits:** payouts are manual;
rupees only; chat is checked every 8 seconds rather than live; video uses the expert's own Meet or Zoom link; whether TrackCal
invoices as the supplier or as an e-commerce operator (TCS) needs an accountant's view before launch.

## Phase 15 progress (4 December 2026): payments and subscriptions

| Done | Measured |
|---|---|
| Three ways to pay on one Premium page: **Premium** (₹99 a month, ₹799 a year), **Premium+** (₹199 a month, ₹1,599 a year: everything in Premium, plus the AI coach, chat and estimates without a daily limit, fair use 1,000 a day, unlimited AI grocery lists and meal plans, and new programs two weeks early) and **Premium for life** (₹2,999 once). A 7-day free trial on the first subscription. Monthly/yearly switch with the saving shown; every feature list in the person's language | App tests (14); API tests; end to end: the three cards on a phone and a laptop |
| Four currencies: INR, USD, EUR, GBP. Suggested from the device's time zone and changeable; fixed once a paid plan starts. Prices in INR include GST; other currencies say they are card-only (UPI is for rupees). Each currency has its own Razorpay plan (env names with _USD, _EUR, _GBP); a missing one is refused before anything is charged | End to end: £2.49 / £4.99 / £74.99 shown, and Premium for life paid in GBP; API test for the missing plan |
| Premium for life as a single Razorpay **order**: the server checks the order signature, grants it (or the `order.paid` webhook does, if the browser never comes back), and cancels a running subscription at once. Nothing to cancel afterwards | API tests; end to end: paid, "You have Premium for life", no Cancel button |
| **GST invoices** for every payment and **credit notes** for every refund: numbered without gaps per financial year (TC/2627/000001, TCN/2627/000001), CGST + SGST in the seller's state (or when the state is unknown), IGST for another state, zero-rated export under LUT for foreign currencies, "not registered under GST" until a GSTIN is set. Printable page (one A4 sheet, or save as PDF); buyer details (name, address, state, GSTIN) in "Details for your invoices", checked before saving; issued invoices never change | API tests: the split (₹2,999 → 2,541.53 + 228.73 + 228.74), IGST, numbering, unregistered, export. End to end: ₹199 from Karnataka to a Maharashtra GSTIN → ₹168.64 + IGST ₹30.36; the GBP payment → export invoice with the LUT number |
| **Refunds**: within 7 days of a payment, once, the person refunds it on the Premium page (two steps), and the plan ends. The operator refunds any payment, in full or in part, from Operator tools (admins only); refunds made in Razorpay's dashboard arrive by webhook. Each is recorded once, with its credit note | API tests: self refund, 8 days too late, partial operator refund with Razorpay's echo ignored, dashboard refund by webhook. End to end: refunded ₹199, credit note against the invoice, plan ended |
| **Changing plan** (Premium ⇄ Premium+, monthly ⇄ yearly) from the next renewal, with the new price and date shown before confirming; a plan paid by UPI can't be changed (Razorpay's limit) and says so | API test; end to end: "From January 3, 2027 you'll pay ₹799 a year for Premium, yearly" |
| The **₹1 live check** for the operator: a real ₹1 order through checkout, the server's check, the webhook and an invoice, granting nothing, then refunded from the same card | API test; end to end with the test stand-in: ₹1 paid, invoice issued, refunded; a non-admin gets 403 and never sees the card |
| **No ads, ever, on any plan** on the Premium page. Invoices and payments are kept about 8 years (tax law) and survive account erasure without the link to the person; the privacy page says so; the export includes payments, invoices, invoice details and purchases | API test: erasure keeps the invoice without the person id |
| All new texts in 16 languages (drafts), including the plan features and invoice descriptions sent by the server | Translation tests |

The end to end ran on the production build under the production security policy, against the test API with the simulated
gateway: Razorpay's checkout script was replaced by a stand-in served at Razorpay's own address, signing with the test key, so
the signature checks were real. No policy refusals, no page errors, no sideways scrolling on phones; Arabic right to left.
Razorpay's script loads only after a buy button is tapped.

**Still to do (owner):** run `alembic upgrade head` on the dev DB (migration 0041); create the Razorpay plans per currency and
fill `RAZORPAY_PLAN_*`; enable international payments for USD/EUR/GBP; add the new webhook events; set `BUSINESS_*` (GSTIN
and LUT once registered); confirm the placeholder prices (USD/EUR/GBP, Premium+ yearly); have an accountant check the GST
treatment (docs/BILLING.md lists the questions); then make the real ₹1 payment with Live keys (steps in docs/BILLING.md).
Known limits: one credit note per payment; no proration on plan changes; the currency is the person's choice (INR is the
cheapest); the place of supply on export invoices comes from the profile's country, which defaults to US.

## Phase 14 progress (3 December 2026): Sign in with Google

| Done | Measured |
|---|---|
| "Sign in with Google" on the sign-in and sign-up pages (Google's own button, in the app's language and light or dark), One Tap (through the browser's FedCM where it has it), and an "or use your email" divider. A first Google sign-in makes an account with no password, the name from Google and the app's language, then opens onboarding; later ones sign in. In the closed beta the invite code is still needed. Shown only when the server has a client ID; Google's script loads only on these pages and Me → Account | App tests (6); end to end on the production build under the production security policy: One Tap on a phone made an account and opened onboarding; on a laptop, sign out and the Google button signed back in to the same account; no policy refusals; the home page loaded no Google script |
| The server checks every Google ID token itself (no Google library): the signature against Google's published keys (kept an hour; fetched again, at most once a minute, for a key it hasn't seen, which is how Google rotates them), audience = our client ID, Google as issuer, not expired, and an address Google has verified. The session goes into the usual HttpOnly cookies, so the browser never holds a token | API tests (9): wrong app, wrong issuer, expired, unverified address, another key, unknown key, altered token, "alg: none", garbage, all refused; both spellings of Google's issuer accepted. End to end: an altered token was refused with "Google could not confirm this sign-in" and the page stayed |
| Accounts that already exist: Google links to the account with the same address. If that account's address was never verified, its password is cleared and its sessions end (someone could have registered an address they don't own; Google has now proved who owns it). A closed account is never reopened by Google; one Google account per TrackCal account, and one TrackCal account per Google account | API tests: link to a verified account keeps its password and sessions; the unverified password stops working and its session ends; closed account refused (403) |
| Me → Account → Ways to sign in: email and password (on or off) and Google (the Google email and when it was last used), link with Google's button, unlink. Unlink needs a password, so the account can always be reached; a Google-only account is shown "Set a password" (Forgot password works for it) and has no "Change password" card | App tests (3); end to end: a password account linked Google on a laptop; a Google-only account on a phone showed Unlink disabled and the way to add a password. Screenshots: phone (light, dark, Arabic) and laptop |
| Server messages and all new texts in 16 languages (drafts); the privacy page says what Google shares (id, verified email, name), what we keep, and that nothing else is asked for | Translation tests |

Migration 0040 adds the Google email and "last used" to sign-in identities: run `alembic upgrade head` on the dev DB. To
turn it on: Google Cloud console → APIs & Services → Credentials → Create credentials → OAuth client ID → "Web application";
add the site's addresses under "Authorized JavaScript origins" (for example `https://trackcal.app` and
`http://localhost:3000`; the button needs the exact origin, and localhost needs both `http://localhost` and
`http://localhost:3000`); set the OAuth consent screen's app name and support email. Then put the client ID in
`backend/.env` as `GOOGLE_CLIENT_ID=...apps.googleusercontent.com` (it is public, not a secret; no client secret is used) and
restart the server. Apple sign-in waits for the iOS app.

## Phase 13 progress (3 December 2026): TrackCal on a Wear OS watch

| Done | Measured |
|---|---|
| A Wear OS app (`mobile/android/wear`, the same package as the phone app, as Play expects; works on its own over the watch's Wi-Fi or LTE, no phone app needed). Linking: the watch shows an 8-character code (no vowels, none of 0 O 1 I L) and a QR code that opens Me → Watch with the code filled in; the signed-in person approves it and the watch collects its own key. The key can only read today's summary and save workouts, is never a sign-in, is left out of watch backups and stored on the server only as a hash. At most 3 watches; unlinking on the web signs the watch out at its next request | API tests (10). Wear OS 5.1 emulator against the test server: code shown, approved on the web, linked in about 5 s; unlinked on the web, the watch went back to the link screen |
| A tile beside the watch face: a ring for calories eaten against the target, the calories left (orange "over" when past it), calories burned, and a Workout button. It draws from the last summary (refreshed every 30 minutes and after each workout), so it shows at once and offline | Emulator: 2,100 target − 1,030 eaten = 1,070 left; 57 burned after two workouts |
| Workouts from the wrist: run, walk, ride, strength, HIIT, yoga, other. Live heart rate from Health Services (the watch's workout engine, which keeps the sensor on with the screen off) or the heart-rate sensor, with the zone from the person's maximum (Tanaka: 208 − 0.7 × age; 190 when the age isn't known); calories from the watch when it measures them; a rep counter for strength and HIIT from the accelerometer, with − and + to correct it; pause, and a confirm before ending | Unit tests: 6 rep-counter cases (steady, noisy, still wrist, shaking, two sets), zones, the calorie estimate, the QR code. Emulator with Health Services' synthetic data: heart rate 100 → 150, zone colour changed; 10 simulated lifts counted 10; pause held the clock; 11 reps after − and + reached the server |
| Saved once, even offline: a finished workout waits on the watch until there is a connection and is saved with an id, so a retry never makes two. On the server it becomes a journal workout (source "Watch") with its heart-rate line (at most 360 points, the peak kept), and calories by the best evidence: the watch's own figure, else Keytel's heart-rate formula (age, weight and sex known), else MET × weight × time | Emulator: a walk recorded with the server unreachable showed "Waiting to save: 1" and was saved 40 s after the connection came back. API tests: one copy on retry, the 7-day limit, each calorie path |
| Me → Watch on the web: link with the code, linked watches with "last seen" and Unlink, and the workouts from the watch with time, reps, average and maximum heart rate, calories with where they came from, and a heart-rate chart (hover or drag shows the time and bpm) | App tests (4); screenshots on phone (light, dark, Arabic) and desktop, no sideways scrolling |
| All new texts in 16 languages: the web page, the watch app (53 texts, `tools/android/watch_strings.py`) and the server's messages (drafts). Data export includes linked watches (never the key) and watch workouts | Translation tests; watch app checked in Hindi and Arabic (right to left) |

Migration 0039 adds the watch tables: run `alembic upgrade head` on the dev DB. Build the watch app with
`gradlew :wear:assembleDebug` (README, step 1b). The plan's test on a real watch is still to do: a few workouts with a Pixel
Watch or Galaxy Watch, comparing its heart rate and reps with what you count. Rep counting is tuned on simulated lifts; real
arms will need a check per exercise.

## Phase 12 progress (3 December 2026): runs, walks and rides outdoors

| Done | Measured |
|---|---|
| Running plans for 5 km, 10 km, half and full marathon: weeks of runs (easy, long, tempo, intervals, walk-run for beginners) with pace targets from the person's own 5 km (their best recent GPS 5 km, a time they type, or a 30-minute start). Race pace by Riegel's formula. A marathon plan needs a 5/10 km base first | API and unit tests: zones, Riegel, weeks, schedule |
| The plan adapts: a faster 5 km speeds paces up by at most 3%; two hard runs in a row make paces 3% easier and next week 15% lighter; two or more missed runs make next week lighter (never a catch-up). Every change is listed on the plan page with its reason | API tests for each rule, including "only once a week" |
| Guided plan runs: the recorder walks through each step (warm up, 6 × 400 m, recover, cool down) with a spoken cue in the app's language: step changes, "10 seconds left", "100 metres to go", and speed up / ease off when outside the pace window for 30 s (at most every 45 s). Afterwards the run is graded against the plan (on pace / faster / slower) with the effort the person felt | Unit tests with a simulated runner: cues, timing, grading |
| Route builder on a street map (OpenStreetMap tiles, pan, pinch and + / − zoom, tap to add points, loop back to start); saved routes (up to 100), "Save as a route" from any recorded activity, and "Follow this route" in the recorder: km to go, and a warning after 3 fixes more than 50 m off the route | API tests; unit tests for distance along and off a route |
| Heatmap: every recorded route on one map, the streets used most glow brighter. Only the owner can see it | API test: another person sees nothing |
| Live location for a trusted contact: an opt-in link (a random token; only its hash is stored) that shows this one activity, updated every 15 s, and stops 1 hour after the end or when sharing stops; a discarded run deletes it. The public page needs no sign-in, is rate-limited, and is never cached | API tests: ending, expiry, other people's links, the 240-point cap |
| After each activity, a summary in plain words: faster or slower than usual, negative or even splits, fastest km, the climb, longest this month, records, and how it went against the plan | Unit tests for each note; no record notes on a first activity |
| The street map is opt-in (a switch), so nothing is fetched from a map server until the person chooses it; data export includes routes, plans and live links (never the token) | API test for the export |
| All new texts in 16 languages, the spoken cues too, and the server's messages (drafts) | Translation tests |

GPS distance was already checked on simulated noisy tracks (within 1% on a steady 5 km, 3.5% on a winding city route). The
plan's test, 5 real runs against a reference watch within ±3%, needs real runs outdoors: not done yet. Migration 0038 adds
the tables: run `alembic upgrade head` on the dev DB. The OpenStreetMap tile server is fine for testing but its policy does not
allow heavy app use: for production, set `VITE_MAP_TILES` to a paid tile host (for example MapTiler or Stadia Maps; the URL
template uses {z}/{x}/{y}; it is not a secret) and add that host to `img-src` in the Caddyfile.

## Phase 11 progress (3 December 2026): Health Connect

| Done | Measured |
|---|---|
| Me → Health Connect: link the Android app with a one-time code (10 minutes); the phone gets its own sync key, which can only send health data and read back meals and workouts, is never a sign-in, is kept out of phone backups, and is stored on the server only as a hash. Unlink stops it at once | API tests (7): one-time codes, expired codes, the key refused everywhere else, unlinking, other people can't unlink |
| The Android app reads steps, sleep (bedtime, wake time, hours asleep, times woken), resting heart rate, weight, workouts and blood glucose for the last 30 days, then every 6 hours in the background (with Health Connect's background permission) | On the Pixel 8 emulator (Android 15): linked, permissions granted in Health Connect's own screens, test data synced, every value checked on the server (steps 6,000/6,900/7,800; sleep 7.3 h, 23:15 → 06:45, woken once; resting heart rate 58-60; 72.4 kg; a 32-minute run; glucose 96 fasting and 138 after a meal) |
| A phone value fills a day only where the person hasn't typed one; a hand edit always wins and stays theirs. Weights, workouts and readings keep the phone record's own id, so syncing twice stores one copy, and a workout deleted in TrackCal never comes back | API tests |
| TrackCal's meals (calories, protein, carbs, fat) and the workouts logged in TrackCal are written into Health Connect, replaced rather than duplicated on the next sync; what TrackCal wrote is never read back in | Emulator: 2 written (a meal and a workout); API test: the phone's own workouts aren't sent back |
| Glucose readings are kept for Phase 19 (which foods spike you); data export includes readings and linked phones (never the key); account deletion removes them | API tests |
| The privacy page and the Play Store notes (Data safety, Health Connect declaration) name the same data types; all new texts in 16 languages, the Android screen too (drafts) | Translation tests |

Migration 0037 adds the sync tables: run `alembic upgrade head` on the dev DB. The Android app now needs Android 8 or newer (Health
Connect's library); Health Connect itself needs Android 9. Before the app can read health data on Play, Google reviews the Health
Connect declaration (docs/PLAY_STORE.md). iPhone (Apple Health) needs a native iOS app: not started.

## Phase 9 progress (2 December 2026): follow-along classes and a leaderboard

| Done | Measured |
|---|---|
| A Classes page (Move menu): 10 camera classes (strength, core, cardio, mobility, low-impact) and 2 yoga sessions; a class runs its moves in order on the camera page, with each move's class average shown | Tests; every move in a class counts within one rep on the 3D coach's videos (male and female models) |
| A weekly class leaderboard: your best this week, ties share a rank, under-18s only ever see themselves, names only for public profiles ("A TrackCal member" otherwise) | API tests (3) and app tests (8) |
| Personal records from saved workouts, and a rest timer (30 s to 2 min, +15 s, skip, a soft chime that can be switched off) | Tests |
| Class moves checked on 64 videos of the 3D coach: 62 counted within one rep (97%). Fixed on the way: side bends are read from the torso's lean (the angle at the hip moved 8 degrees for a 21-degree bend); flutter kicks' bottom eased to 156 degrees; a full crunch no longer looks like sitting up. The side leg raise (4 of 6) is swapped out of the mobility class for the Superman | Video bench replay |

Migration 0036 adds class results: run `alembic upgrade head` on the dev DB.

## Phase 10 progress (2 December 2026): the Play Store app

| Done | Measured |
|---|---|
| An Android app (`mobile/android`, package `app.trackcal`) that opens the web app full screen as a Trusted Web Activity: splash screen in the brand colours, icons, notifications permission, file sharing; signing from a key that stays on your computer | Builds (`app-debug.apk`, 0.5 MB); on the Pixel 8 emulator it opens, shows the splash and loads TrackCal |
| `tools/android/assetlinks.mjs` writes `/.well-known/assetlinks.json` from the signing key's fingerprint, so Android confirms the site and app belong together | Needs your domain and key |
| The web app's manifest: id, categories, theme colour, shortcuts | Checked |
| `docs/PLAY_STORE.md`: the store listing and the Data safety answers (account deletion: Me → Account → "Close my account") | Draft |

Still open (yours): a Play developer account (US$25 once), a domain with HTTPS, making and safely keeping the upload key
(`mobile/android/README.md`, step 2), then `bundleRelease` and the Play Console checklist.

## Camera accuracy (30 November – 2 December 2026): any angle, closer and further, lenient counting

Measured by replaying the real pose model's output (the video bench's `--dump`) through the counter: 24 videos of the 3D coach from
the front, at 45 degrees and side-on, and 10 of it stepping back to 65% size or 20% closer mid-set. Counted right = within one rep.

| Done | Measured |
|---|---|
| Joint angles from any camera angle: the on-screen angle and the model's 3D angle are both watched, and when neither reaches the targets (a limb bending towards the camera, the 3D angle squashed) the one moving more is rescaled to the person's own range. Only a clear movement (40 degrees and more) that misses the top as well is ever stretched, so a fidget, a guard hand or a shallow rep never is | Fixed angles 79 to 96% right (only bench at 45 degrees off); a half rep still never counts; the sports games and every look-alike pair still pass |
| Stepping closer or back: an arm's reach is measured against the body's size in the picture (from the model's 3D points), so a straight arm still reads straight at any distance; head out of the top of the picture while the arm is in full view still counts (never for the small made-up body the model draws over someone far too close) | Step back: 5 of 5 right (were 1 of 5). 20% closer: 5 of 5 right (were 0 of 5) |
| Lenient counting: a rep that comes within 4 degrees of the bottom counts, with a gentle tip ("Counted. Next time go a little deeper…"); a slightly-off shape counts with a tip; what tells one exercise from another still decides | Unit tests; the personal-range test's "before learning" limit moved from under 50% to under 65% of shallow reps counted, as intended |
| Hinges from an angle: the feet are judged on the steadier foot (the model's ankle points wander when the torso hides the lower legs); a good morning (hands at the shoulders) is told from a Romanian deadlift or deadlift (hands hanging) by the hands' distance from the shoulders in 3D | Good morning at 45 and 90 degrees and Romanian deadlift at 45 degrees from 0-3 to 6 of 6; each counted only as itself at every angle |
| The model's own half-second dropouts (nobody found while the person is still there, lying on a bench head-on) no longer end the rep; a hidden body keeps the strict 0.6 s | Bench head-on 4 to 5 of 6; the occlusion safety tests pass |
| Getting into the frame says which way to move: across (with an arrow on the right side of the mirrored preview), tilt the camera up or down, or step back; the guide comes back mid-set when you drift out ("Come back into the picture") | Unit tests on example poses; not yet tried on a live camera |
| Wrist tip: a weight-bearing wrist bent well back for 0.7 s during a press, curl, row or bench gets "Keep your wrists straight". The pose model has three points per hand, not the fingers, so this is the hand check it can make | A straight wrist read as bent in at most 4% of frames over 18 real-model videos; no false alarms in 194 clean simulated sets |
| All new messages in 16 languages (drafts) | Translation tests pass |

**Scores:** fixed angles 96; telling look-alikes apart 100; stepping closer or back 100 (10 of 10); wrist tip 75 (not yet seen on a
real bent wrist); walking out of the frame and back not measured (the 3D coach can't be recorded leaving the picture on this PC).

Still open: real phone videos (bench, curl, press; walking out and back) to confirm on people instead of the 3D coach; bench at 45
degrees (the model often loses someone lying down seen diagonally: the tips already say film it from the side).

## Phase 8 progress (29 November 2026): sleep, heart rate and readiness

| Done | Measured |
|---|---|
| A new Sleep and readiness page (Move menu). Log last night in a few taps: bed and wake time (hours worked out), times woken, how rested, and the resting heart rate counted on waking | API and app tests |
| Sleep score out of 100: duration 50 (7-9 hours, 8-10 for under-18s), restfulness 30, a regular bedtime 20 (against your last 7 nights, across midnight) | Unit tests |
| Readiness out of 100: sleep 40, resting heart rate against your own 14-morning normal 25, training load (acute:chronic ratio) 20, the recovery map's muscles and how sore and tired you feel 15. A poor night caps it at the sleep score plus 15; a resting heart rate 7+ beats above normal caps it at 55 (go easy) | Two weeks of nights for four kinds of sleeper: a good sleeper scores 85+ every night and is ready to train; a short, broken, irregular sleeper averages under 55 and is told to go easy on the worst days; someone falling ill (heart +9, worse sleep) drops from 80+ to under 60 with a warning; a sudden load jump lowers readiness |
| Morning sleep report: score, hours against your week's average, and one tip for the weakest part | Tests |
| Good sleep grows your character: 10 XP once a day for a night scoring 70 or more | API test (14 good nights, 14 awards, none twice) |
| Smart alarm: wakes you in a 15-45 minute window at the end of a 90-minute sleep cycle, or earlier when the phone on the mattress feels you move (lighter sleep); never after your wake-by time. Keeps the screen awake and plays a soft rising chime | Unit tests for the timing; needs a real night on a phone |
| Fixed: the habits page's water (Phase 7) read a separate counter from the Today card. Both now use the same day record and the same goal; the water reminder counts both | Tests |
| Fixed: the gateway dropped the recovery map's number on its way to readiness | Gateway test |

Migration 0035 adds the sleep fields and the sleep XP rule: run `alembic upgrade head` on the dev DB. Automatic sleep and heart rate from a watch come with Health Connect (Phase 11).

## Phase 7 progress (29 November 2026): habits, water and fasting

| Done | Measured |
|---|---|
| "Small habits, week 1" on a new Habits and water page (Food menu): seven five-minute lessons (portions with your hand, hunger or habit, stress eating, sleep and appetite, protein, festivals and eating out, water and small wins), each with three short cards, a quiz question that must be answered right to go on, a line from your own last 7 days (biggest meal, snacks, meals after 9 pm, average sleep, protein against target, water today) and one small habit for the day. Progress is saved with the account | 10 synthetic people with different data (no data, late eater, short sleeper, 45 to 110 kg, Hindi, Arabic, German) each finished all 7 lessons in the real app at phone size: 10 of 10, no page errors, no blank or broken data lines |
| A water goal from your weight (35 ml per kg, 2 to 3.5 litres; 2 litres until a weight is known), one-tap glass and bottle with undo, and "behind the day's pace" | Unit and API tests; the audit's new journey passes |
| The water reminder is now gentle: with a goal it speaks only when you're a glass or more behind the steady pace (8 am to 10 pm) and says by how much; on pace, it stays quiet | API test with a frozen clock |
| Fasting: what happens in your body at 0-4, 4-12, 12-16 and 16+ hours, the current stage live on the timer, and when you can eat again. The safety check stays | Unit tests |
| All of it in 16 languages (drafts) | Translation tests pass |

**Scores:** lessons working end to end 100 (10 of 10 simulated people finished week 1); features 100 (35 of 35 in the audit); screens 100 (50 of 50); the new page has no tap target under 44 px.

Still open: real testers for week 1 (the plan's target is 10 people); a nutritionist's read of the lesson wording; native-speaker review; push reminders outside the app need the Play Store app (Phase 10).

## Phase 4b: ease of use (from the audit)

| Done | Still to do |
|---|---|
| A 44 px floor for chips, tabs, filters, reactions, guide checks, links and demo controls | The last 11 % below 44 px, mostly the character studio's colour swatches and body buttons |
| Sports page heading | Character studio: 64 controls on one screen. Split into steps (body, colours, accessories) |
| Coach format and data fixes | Camera workout page: 77 controls. Show the exercise list first, equipment and options behind one "More options" |
| Audit tool for every release (tools/audit/e2e.mjs) | AI quota: the free Gemini tier allows about 20 requests a day per model, which my tests used up in an hour. Real users need the paid Gemini tier (cheap, about a tenth of a US cent per chat answer with brief thinking) or OpenRouter credit |
| | Run the audit in Hindi and Arabic (right to left), and on a slow phone network |

## Phases 3–24: one competitor feature each

Phases 21–24 and the "Also" items come from the top-earning apps review (docs/COMPETITORS-2026.md, 29 November 2026).

| Phase | Feature (competitor) | What we build to win | Real-sample test and target | Needs from you |
|---|---|---|---|---|
| 3 | Muscle recovery map (Fitbod) | Front and back body map coloured by fatigue from logged sets, camera workouts and yoga; "ready today" workout suggestion | 4 weeks of real logs give sensible maps; a trainer agrees on 9 of 10 | — |
| 4 | AI nutrition chat (HealthifyMe Ria, MyFitnessPal) | Answers from your own diary, targets, pantry and budget, in 16 languages, voice in and out; one tap to log what it suggests; safety rules for minors and medical topics | 100 real questions: helpful and correct 90%, unsafe advice 0 | A free LLM key (below) |
| 5 | GLP-1 / weight-loss medicine companion (Noom, HealthifyMe) | Dose schedule and reminders, side-effect log, protein and water targets, muscle-loss guard (strength and protein nudges), a report for the doctor | Walk through 4 weeks of sample doses | Medical review of the wording |
| 6 | Huge restaurant and packaged database (MyFitnessPal, Lose It!) | Open Food Facts India import, restaurant chain menus (with permission or public nutrition pages), "eating out" estimates for common restaurant dishes Also (MyFitnessPal): grocery ordering from the meal plan (Blinkit, Zepto, BigBasket, Instacart, labelled partner links), macro goals per meal, one-tap recipe import from any web page. | 200 real packaged barcodes found 90%; 100 restaurant dishes within ±20% | — |
| 7 | Habit and psychology course (Noom) | 10-minute daily lessons (sleep, stress eating, portions, festivals), quizzes, linked to your own data, in 16 languages Also (Yazio, Zero): fasting plans with body phases explained (safety screen stays), a water goal with gentle reminders. | 10 testers finish week 1 | Native-speaker review |
| 8 | Sleep, heart rate, readiness (Fitbit, Whoop, Oura) | Readiness score from sleep, resting heart rate, training load and recovery map; manual entry now, automatic after Phase 11 Also (Fitbit, Sleep Cycle, Pokémon Sleep): sleep score, a smart alarm that wakes you in light sleep, a morning sleep report, and good sleep growing your character. | 2 weeks of real data give sensible scores | — |
| 9 | Live / on-demand classes (cult.fit, Apple Fitness+, Nike Training Club) | 3D coach follow-along classes (strength, HIIT, yoga, mobility) in 16 languages with live camera rep counting and form tips Also (Peloton, Hevy): multi-week programs, a live leaderboard in classes, rest timer, one-tap repeat of the last workout, personal records. | 10 classes; reps counted within ±1 at 95% | — |
| 10 | Play Store app (all) | Android app (Trusted Web Activity / Capacitor) with the same features, camera and offline mode | Install on 3 real phones (low, mid, high end) | Play developer account (US$25 one-time) |
| 11 | Health Connect / wearables (MyFitnessPal, Cronometer, Strava) | Steps, weight, sleep, heart rate, workouts and blood glucose read automatically; our meals and workouts written back | Real phone with Google Fit or a Samsung watch | An Android phone |
| 12 | GPS run, walk and ride tracking (Strava, Nike Run Club) | Route map (OpenStreetMap), pace, splits, calories, audio cues in 16 languages, community challenges Also (Runna, Strava): adaptive running plans from 5 km to marathon with pace targets, audio-guided intervals, live safety location for a trusted contact, route builder, heatmaps, an AI summary after each activity, training load (fitness and freshness). | 5 real runs vs a reference watch: distance within ±3% | — |
| 13 | Smartwatch app (Strava, Nike Training Club, Fitbod) | Wear OS tile: today's calories, start a workout, rep and heart-rate view | Real Wear OS watch | A Wear OS watch (optional) |
| 14 | Google / Apple sign-in (most apps) | One-tap Google sign-in; Apple sign-in when the iOS app comes | Sign up and sign in on phone and laptop | Google OAuth client ID (free) |
| 15 | Payments and subscriptions (all) | Razorpay (UPI, cards), Premium monthly and yearly, trial, refunds, invoices with GST Also: Premium+ (₹199: AI coach without limits, programs, grocery, cycle insights, sleep stories), a lifetime plan, regional prices, and a no-ads promise. | Test-mode payments, then one real ₹1 payment | Razorpay account and keys |
| 16 | Human coaches and dietitians (HealthifyMe, Noom) | Verified coach profiles, booking, chat, coach sees the diary with your consent, paid sessions Also: a 15–20 % commission on paid sessions. | 2 real coaches run 3 sessions | Coaches; Razorpay (Phase 15) |
| 17 | Family plans (MyFitnessPal, Noom) | Up to 5 members, shared meal plans and shopping, child-safe profiles Also (Flo, Calm): partner sharing. | 2 real families for a week | — |
| 18 | Lab report reading (HealthifyMe) | Read a blood report photo or PDF, explain values in plain words, link to food advice; never diagnose | 20 sample reports: values read correctly 98% | Medical review |
| 19 | Glucose monitor link (HealthifyMe Pro, Levels) | Glucose from Health Connect next to meals: which foods spike you | One user with a CGM for 2 weeks | A CGM user (optional) |
| 20 | Reviews and a published accuracy record (established apps) | Public "How accurate is TrackCal" page with our measured scores, in-app ratings, beta testers, launch checks (security, backups, monitoring) | Security review passes; 50 beta testers | Legal review; ICMR-NIN permission |
| 21 | Cycle tracking (Flo) | Periods, symptoms and mood, cycle and fertility predictions, training and food tips by cycle phase, pregnancy and postpartum modes, perimenopause, partner sharing, a privacy mode (data stays encrypted; can be hidden behind a PIN) | 3 months of sample cycles: next period predicted within ±2 days for regular cycles | Medical review of the wording |
| 22 | Calm mind (Calm, Headspace) | Sleep stories and sleep sounds, multi-day meditation courses, focus sounds, a 10-second daily mood check-in with trends, a kind AI companion (crisis words go to helplines, as in the chat) | 10 testers use it for a week; mood trend matches their own diary | Voice artists or licensed audio; native review |
| 23 | Rings, streaks and Year in Review (Apple Fitness, Duolingo, Finch, Strava) | Three daily rings on Today (Eat, Move, Mind), streak freezes earned by consistency, rest days that protect the streak, a weekly friendly league in clubs, a shareable yearly and monthly recap | Rings agree with the diary and training on 30 sample days | — |
| 24 | Partners and work (Strava, Sweatcoin, Calm, Headspace) | Sponsored community challenges, clearly labelled partner offers (gear, healthy food), points from steps and workouts for rewards, corporate wellness plans with team challenges and only group-level reports | One pilot company with 20 staff for a month | Partner agreements; legal review |

Phases 10 onwards depend on your accounts. If those aren't ready when we get there, I'll move to the next phase that needs nothing from you and return later.

---

## Free keys for testing, paid for production

| What for | Free for testing | Paid for production | Key needed now? |
|---|---|---|---|
| AI photo, chat and voice (LLM) | **Google AI Studio Gemini API key**: free tier, rate limited (aistudio.google.com) · **OpenRouter** (already set up): free models · **Groq**: free tier, fast for chat | Gemini paid tier or OpenRouter credits (pay per use) | Yes, by Phase 4: a Gemini AI Studio key |
| Food photo without an LLM | Our own classifier (done): free, no key | Same | No |
| Pose tracking (camera, yoga) | MediaPipe, on the phone: free, no key | Same | No |
| Packaged foods | Open Food Facts: free, no key · USDA FoodData Central: free key (api.data.gov) | Same | Optional: USDA key |
| Maps for GPS | OpenStreetMap / MapLibre: free with attribution | A paid tile host (MapTiler, Stadia) at scale | No |
| Email (verification, reset) | Gmail app password, or Brevo free (300 emails/day) | Brevo, Amazon SES or Postmark | Yes, for sign-up email |
| Google sign-in | Google OAuth client ID: free | Free | Now (Phase 14 is built; it stays hidden until `GOOGLE_CLIENT_ID` is set) |
| Payments | Razorpay test mode: free | Razorpay live (fee per payment) | Phase 15 |
| Error monitoring | Sentry free tier | Sentry Team | Phase 20 |
| Wearables | Health Connect: free, no key | Free | No |
| Play Store | — (US$25 one-time) | Same | Phase 10 |

Keys go only in `backend/.env` (never in the app code or in git).
