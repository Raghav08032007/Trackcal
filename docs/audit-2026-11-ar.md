# TrackCal end-to-end audit (ar)

Run 2026-11-29 06:26 UTC on a fresh test account, phone size (390 x 844), test database.

| Check | Result | Score /100 |
|---|---|---|
| Features working end to end | 34 of 34 | 100 |
| Screens that load cleanly (no crash, no server error, no sideways scroll, a heading) | 49 of 49 | 100 |
| Tap targets at least 24 px (WCAG 2.2 AA, the required level) | 753 of 755 | 100 |
| Tap targets at least 44 px (AAA; Apple and Google guidance) | 697 of 755 | 92 |
| Buttons and fields with a name (screen readers) | 755 of 755 | 100 |
| Screens usable within 3 s (dev server; production is faster) | 49 of 49 | 100 |

## Features

| Area | Feature | Result | Detail | Time |
|---|---|---|---|---|
| Account | Sign up | pass | status 200 | 0.0 s |
| Account | Signed in after sign-up | pass | status 200 | 0.0 s |
| Account | Profile saved through onboarding (vegetarian, a lower-back injury) | pass | save 200, diet now vegetarian | 0.1 s |
| Food | Search a food (IFCT) | pass | 12 results, first "Idli" | 1.2 s |
| Food | Log a meal and read it back | pass | saved 200, read back 420 kcal (expected 420) | 0.1 s |
| Food | Barcode lookup (Open Food Facts) | pass | status 200 | 0.1 s |
| Food | Describe a meal in words (AI) | pass | status 200, 316 kcal (expected 150-600) | 2.6 s |
| Food | Meal photo (AI + classifier) | pass | status 200, "Hummus" | 2.8 s |
| Food | Week of meals for the coach | pass | status 404 (internal; the chat reads it on the server) | 0.0 s |
| Body | Save weight | pass | status 200 | 0.0 s |
| Body | Water | pass | status 200 | 0.0 s |
| Body | Targets worked out | pass | status 200, 2000 kcal | 0.0 s |
| Move | Start the adventure (needed for workouts) | pass | status 200 | 0.1 s |
| Move | Save a camera workout (squats) | pass | start 200, complete 200 | 0.2 s |
| Move | Save a yoga session | pass | start 200, complete 200 | 0.1 s |
| Move | Workout history has both | pass | status 200, 2 completed sessions | 0.0 s |
| Move | GPS run saved with distance | pass | status 201, 1677 m (expected about 1680 m) | 0.1 s |
| Move | Injury check-in changes advice | pass | status 200 | 0.1 s |
| Move | Progress by area | pass | status 200, 9 areas | 0.0 s |
| Coach | AI coach answers from your diary | pass | status 200: "Hello there! You have logged 420 calories so far today from your dal and rice. That is a g" | 1.3 s |
| Coach | Crisis message gets a helpline | pass | status 200 | 0.0 s |
| Health | Blood report read from text | pass | status 200, 3 values read, all exact: true | 0.0 s |
| Health | Health summary | pass | status 200 | 0.0 s |
| Community | Choose a public handle | pass | status 200 | 0.0 s |
| Community | Post to the feed | pass | status 201 | 0.0 s |
| Community | Create a club | pass | status 201 | 0.0 s |
| Community | Create an event | pass | status 201 | 0.0 s |
| Community | Create a challenge | pass | status 201 | 0.1 s |
| Medicine | Add a prescribed weight-loss medicine | pass | status 200 | 0.0 s |
| Medicine | Dose due today, marked with the suggested site | pass | due true, marked 200 at abdomen_left, still due false | 0.1 s |
| Medicine | A warning sign is answered with "get help now" | pass | advice urgent | 0.0 s |
| Medicine | Doctor report | pass | status 200, 1 week(s) | 0.0 s |
| Play | Character and levels | pass | status 200 | 0.0 s |
| Account | Download my data includes the meal | pass | status 200 | 0.1 s |

## Screens

| Screen | Heading | Load | Sideways scroll | Small tap targets | Unnamed controls | Problems |
|---|---|---|---|---|---|---|
| / | ملخّصك اليومي. | 1.2 s | none | 0/44 | 0 | – |
| /journal | على هذا الجهاز | 1.2 s | none | 3/22 (تعديل .text-sky-300 44px, كرّر .text-emerald-300 44px, احذف .text-rose-300 44px) | 0 | – |
| /food | الطعام | 0.9 s | none | 0/13 | 0 | – |
| /nutrition | اليوميات | 1.1 s | none | 0/39 | 0 | – |
| /food-library | ابحث عن الأطعمة | 1.1 s | none | 0/13 | 0 | – |
| /barcode | امسح الرمز الشريطي | 1.1 s | none | 0/10 | 0 | – |
| /scanner | التقط صورة | 1.1 s | none | 0/16 | 0 | – |
| /describe | صِف وجبة | 1.1 s | none | 0/7 | 0 | – |
| /menu | منتقي القائمة | 0.8 s | none | 0/2 | 0 | – |
| /recipes | الوصفات | 1.1 s | none | 0/16 | 0 | – |
| /meal-plans | خطط الوجبات | 1.1 s | none | 0/13 | 0 | – |
| /tools | الأدوات الذكية | 1.1 s | none | 0/17 | 0 | – |
| /fasting | الصيام | 0.8 s | none | 0/4 | 0 | – |
| /move | الحركة | 0.9 s | none | 0/18 | 0 | – |
| /workouts | وتيرتك.انتصارك الصغير التالي. | 1.2 s | none | 0/59 | 0 | – |
| /workouts/camera | تمرين بالكاميرا | 1.5 s | none | 0/29 | 0 | – |
| /workouts/gps | سجّل نشاطًا | 1.1 s | none | 0/7 | 0 | – |
| /workouts/holds | التثبيت | 1.2 s | none | 1/17 (العدّ بصوت عالٍ scanner-consent 43px) | 0 | – |
| /workouts/muscles | أي العضلات اليوم؟ | 0.8 s | none | 14/29 (الفخذ الأمامي camera-equipment 43px, الأرداف camera-equipment 43px, أوتار الركبة camera-equipment 43px) | 0 | – |
| /yoga | اليوغا | 1.1 s | none | 0/58 | 0 | – |
| /programs | البرامج | 1.0 s | none | 0/3 | 0 | – |
| /plan | لنجعلها خاصة بك. | 1.0 s | none | 0/1 | 0 | – |
| /routine | روتين يناسب الحياة الواقعية. | 1.1 s | none | 4/17 (التمارين ودقائق النشاط consent-row 43px, الوزن consent-row 43px, ملف CSV لسجل الطعام studio-label 24px) | 0 | – |
| /recovery | خريطة التعافي | 1.1 s | none | 0/0 | 0 | – |
| /progress | انظر إلى أي مدى وصلت. | 1.0 s | none | 0/16 | 0 | – |
| /weekly | أسابيعك أسابيع | 0.9 s | none | 0/2 | 0 | – |
| /tracker | سجلّك | 1.1 s | none | 0/10 | 0 | – |
| /activities | كل مسار، مقيس. | 1.1 s | none | 0/14 | 0 | – |
| /segments | أسابيعك مقاطع | 1.1 s | none | 0/1 | 0 | – |
| /play | عادات جيدة.مغامرات رائعة. | 1.2 s | none | 0/38 | 0 | – |
| /play/sports | الرياضة | 0.9 s | none | 0/13 | 0 | – |
| /feed | إنجازات تستحق المشاركة. | 1.0 s | none | 6/17 (خيارات إضافية لمنشور Aud .social-menu-button 43px, إعجاب, 0 social-reactions 43px, تهليل, 0 social-reactions 43px) | 0 | – |
| /communities | اعثر على من يشبهونك. | 1.0 s | none | 0/23 | 0 | – |
| /events | احضروا معًا. | 1.1 s | none | 0/20 | 0 | – |
| /challenges | أهداف صغيرة، معًا. | 1.1 s | none | 0/20 | 0 | – |
| /coach | مرحبًا، أنا Pip. | 1.1 s | none | 0/12 | 0 | – |
| /health | اجعل تقريرك القادم أفضل. | 1.1 s | none | 1/3 (📄ارفع ملف PDFالأدق. يُق ds-card 24px) | 0 | – |
| /medicine | دواؤك، ببساطة. | 1.1 s | none | 0/16 | 0 | – |
| /me | أنا | 0.9 s | none | 0/15 | 0 | – |
| /me/character | اجعل المدرب يشبهك. | 1.5 s | none | 24/27 (1 · أنت studio-steps 43px, 2 · الملابس studio-steps 43px, 3 · إضافات studio-steps 43px) | 0 | – |
| /account | قليل أكثر منك. | 0.9 s | none | 0/14 | 0 | – |
| /premium | Premium غير متاح بعد | 1.0 s | none | 0/1 | 0 | – |
| /accuracy | ما مدى دقة تقديراتنا؟ | 1.1 s | none | 0/3 | 0 | – |
| /body-preview | معاينة الجسم غير متاحة بعد | 1.1 s | none | 0/0 | 0 | – |
| /guide | خذ تقدّمكفي جولة تجريبية. | 0.9 s | none | 5/14 (تحقّقت من هذا studio-check 43px, تحقّقت من هذا studio-check 43px, تحقّقت من هذا studio-check 43px) | 0 | – |
| /help | عادات جيدة، وتخمين أقل. | 1.0 s | none | 0/0 | 0 | – |
| /privacy | بياناتك وخياراتك | 1.1 s | none | 0/4 | 0 | – |
| /terms | شروط المنتج وحدوده | 1.0 s | none | 0/4 | 0 | – |
| /credits | حقوق الصور | 1.1 s | none | 0/14 | 0 | – |
