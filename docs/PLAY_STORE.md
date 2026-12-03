# TrackCal on Google Play: listing and forms

Drafts for the Play Console (Phase 10). Check every answer against the live app before submitting; the forms are legal
statements. The build and release steps are in `mobile/android/README.md`.

## Store listing

**App name** (30 characters max): TrackCal: Food, Fitness, Habits

**Short description** (80 max): Log Indian food in a tap, train with a 3D coach, and build habits in 16 languages.

**Full description** (4,000 max):

TrackCal helps you eat well, move more and sleep better, with food you actually eat and in the language you speak.

FOOD
• Log meals by photo, barcode, voice or search: 500+ Indian foods from IFCT 2017, home recipes, restaurant dishes and packaged foods
• Calorie and protein goals per meal, a pantry, a shopping list and one-tap grocery ordering
• An AI nutrition coach that answers from your own diary

MOVE
• Follow-along classes led by a 3D coach: strength, HIIT, mobility and yoga
• Your phone's camera counts reps and coaches your form as you move, on your device
• Yoga with a posture score, Surya Namaskar, breathing and meditation
• GPS runs, walks and rides, programs, personal records and a rest timer

SLEEP AND HABITS
• A sleep score, a morning report, a readiness score and a smart alarm
• Five-minute lessons on hunger, sleep and portions that use your own data
• A water goal with gentle reminders, and a fasting timer that explains each stage

MADE FOR YOU
• 16 languages, including Hindi, Bengali, Marathi, Telugu, Tamil, Kannada, Malayalam, Gujarati, Punjabi, Urdu and Arabic
• A weight-loss medicine companion for GLP-1 users, with a report for your doctor
• Your data is yours: export or delete it any time

TrackCal is a wellness app. It does not diagnose or treat any condition. Talk to your doctor before changing your diet,
medicine or exercise.

**Category:** Health & Fitness. **Tags:** calorie counter, fitness, nutrition, yoga, home workout.

**Graphics needed:** 512×512 icon (`frontend/web/public/icon-512.png`), 1024×500 feature graphic, and 2 to 8 phone
screenshots (the `docs/p6-…`, `docs/p7-…`, `docs/p8-…` and `docs/p9-…` images are a good start; Play wants them at least
320 px and at most 3840 px on each side).

## Data safety (draft answers)

| Question | Draft answer |
|---|---|
| Does the app collect or share user data? | Yes, collects. Not shared with third parties for their own use. |
| Personal info | Email address and name (optional): account, app functionality. |
| Health and fitness | Meals, weight, workouts, sleep, heart rate, water, medicine doses and side effects, and (with Health Connect, Phase 11) steps and blood glucose: app functionality, personalisation. |
| Photos | Meal photos the person chooses to analyse: app functionality. Sent to the AI provider only to read the meal. |
| App activity | In-app actions and XP: app functionality, analytics (first-party only). |
| Device or other IDs | Push notification token: app functionality. |
| Camera during workouts | Processed on the device only; not collected. |
| Encrypted in transit | Yes (HTTPS). |
| Can users ask for deletion? | Yes: Me → Account → "Close my account" erases the account and its data. Play also wants a web link for deletion requests. |

## Other forms

- **Content rating (IARC):** a health and fitness app with user-generated content (community posts) and no violence.
- **Target audience:** 13 and older. Under-18 accounts already get no fasting timer, no public leaderboards and safer
  limits; say so in the "Target audience and content" section.
- **Health apps declaration:** wellness and fitness tracking, nutrition, medication reminders (not a medical device).
- **Ads:** none.
- **Health Connect (Phase 11):** Play Console → App content → Health Connect. Declare each data type and why:
  read steps, sleep, resting heart rate, weight, exercise and blood glucose (to fill in the day, readiness and progress);
  write nutrition and exercise (the person's own meals and workouts, for their other health apps); read in the background
  (a sync every 6 hours). The privacy explanation Health Connect shows is the app's own Health Connect screen; the
  privacy policy must name the same data types. Google reviews this before the app can read health data.
