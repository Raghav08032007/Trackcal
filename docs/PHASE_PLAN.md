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
| Google sign-in | Google OAuth client ID: free | Free | Phase 14 |
| Payments | Razorpay test mode: free | Razorpay live (fee per payment) | Phase 15 |
| Error monitoring | Sentry free tier | Sentry Team | Phase 20 |
| Wearables | Health Connect: free, no key | Free | No |
| Play Store | — (US$25 one-time) | Same | Phase 10 |

Keys go only in `backend/.env` (never in the app code or in git).
