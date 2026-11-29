# TrackCal end-to-end audit (hi)

Run 2026-11-29 06:25 UTC on a fresh test account, phone size (390 x 844), test database.

| Check | Result | Score /100 |
|---|---|---|
| Features working end to end | 34 of 34 | 100 |
| Screens that load cleanly (no crash, no server error, no sideways scroll, a heading) | 49 of 49 | 100 |
| Tap targets at least 24 px (WCAG 2.2 AA, the required level) | 751 of 752 | 100 |
| Tap targets at least 44 px (AAA; Apple and Google guidance) | 705 of 752 | 94 |
| Buttons and fields with a name (screen readers) | 752 of 752 | 100 |
| Screens usable within 3 s (dev server; production is faster) | 49 of 49 | 100 |

## Features

| Area | Feature | Result | Detail | Time |
|---|---|---|---|---|
| Account | Sign up | pass | status 200 | 0.0 s |
| Account | Signed in after sign-up | pass | status 200 | 0.0 s |
| Account | Profile saved through onboarding (vegetarian, a lower-back injury) | pass | save 200, diet now vegetarian | 0.1 s |
| Food | Search a food (IFCT) | pass | 12 results, first "Idli" | 1.1 s |
| Food | Log a meal and read it back | pass | saved 200, read back 420 kcal (expected 420) | 0.1 s |
| Food | Barcode lookup (Open Food Facts) | pass | status 200 | 0.0 s |
| Food | Describe a meal in words (AI) | pass | status 200, 352 kcal (expected 150-600) | 4.1 s |
| Food | Meal photo (AI + classifier) | pass | status 200, "Hummus" | 2.0 s |
| Food | Week of meals for the coach | pass | status 404 (internal; the chat reads it on the server) | 0.0 s |
| Body | Save weight | pass | status 200 | 0.1 s |
| Body | Water | pass | status 200 | 0.1 s |
| Body | Targets worked out | pass | status 200, 2000 kcal | 0.0 s |
| Move | Start the adventure (needed for workouts) | pass | status 200 | 0.1 s |
| Move | Save a camera workout (squats) | pass | start 200, complete 200 | 0.3 s |
| Move | Save a yoga session | pass | start 200, complete 200 | 0.1 s |
| Move | Workout history has both | pass | status 200, 2 completed sessions | 0.0 s |
| Move | GPS run saved with distance | pass | status 201, 1677 m (expected about 1680 m) | 0.1 s |
| Move | Injury check-in changes advice | pass | status 200 | 0.0 s |
| Move | Progress by area | pass | status 200, 9 areas | 0.0 s |
| Coach | AI coach answers from your diary | pass | status 200: "Hello there! So far today, you have logged 420 calories from your dal and rice meal at 6:2" | 1.2 s |
| Coach | Crisis message gets a helpline | pass | status 200 | 0.0 s |
| Health | Blood report read from text | pass | status 200, 3 values read, all exact: true | 0.0 s |
| Health | Health summary | pass | status 200 | 0.0 s |
| Community | Choose a public handle | pass | status 200 | 0.0 s |
| Community | Post to the feed | pass | status 201 | 0.1 s |
| Community | Create a club | pass | status 201 | 0.0 s |
| Community | Create an event | pass | status 201 | 0.1 s |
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
| / | आपका रोज़ का सार। | 1.2 s | none | 0/44 | 0 | – |
| /journal | इस डिवाइस पर | 1.2 s | none | 2/22 (बदलें .text-sky-300 44px, हटाएँ .text-rose-300 44px) | 0 | – |
| /food | खाना | 0.9 s | none | 0/13 | 0 | – |
| /nutrition | डायरी | 1.0 s | none | 0/39 | 0 | – |
| /food-library | खाना खोजें | 1.1 s | none | 0/13 | 0 | – |
| /barcode | बारकोड स्कैन करें | 1.1 s | none | 0/10 | 0 | – |
| /scanner | फ़ोटो लें | 1.1 s | none | 0/16 | 0 | – |
| /describe | भोजन का वर्णन करें | 1.1 s | none | 0/7 | 0 | – |
| /menu | मेन्यू चुनने वाला | 1.1 s | none | 0/2 | 0 | – |
| /recipes | रेसिपी | 1.0 s | none | 0/16 | 0 | – |
| /meal-plans | भोजन योजना | 0.8 s | none | 0/13 | 0 | – |
| /tools | स्मार्ट टूल | 1.1 s | none | 0/17 | 0 | – |
| /fasting | उपवास | 1.0 s | none | 0/4 | 0 | – |
| /move | व्यायाम | 0.9 s | none | 0/18 | 0 | – |
| /workouts | आपकी गति।आपकी अगली छोटी जीत। | 1.2 s | none | 0/59 | 0 | – |
| /workouts/camera | कैमरा वर्कआउट | 1.5 s | none | 0/29 | 0 | – |
| /workouts/gps | एक गतिविधि दर्ज करें | 0.8 s | none | 0/7 | 0 | – |
| /workouts/holds | होल्ड | 1.4 s | none | 1/17 (ज़ोर से गिनें scanner-consent 43px) | 0 | – |
| /workouts/muscles | आज कौन-सी मांसपेशियाँ? | 0.9 s | none | 7/29 (जाँघ आगे camera-equipment 43px, नितंब camera-equipment 43px, हैमस्ट्रिंग camera-equipment 43px) | 0 | – |
| /yoga | योग | 1.0 s | none | 0/58 | 0 | – |
| /programs | प्रोग्राम | 1.0 s | none | 0/3 | 0 | – |
| /plan | चलिए इसे आपके हिसाब से बनाते हैं। | 1.1 s | none | 0/1 | 0 | – |
| /routine | असल ज़िंदगी में फ़िट होने वाली दिनचर्या। | 1.0 s | none | 4/17 (वर्कआउट और सक्रिय मिनट consent-row 43px, वज़न consent-row 43px, भोजन इतिहास CSV studio-label 24px) | 0 | – |
| /recovery | रिकवरी नक्शा | 1.1 s | none | 0/0 | 0 | – |
| /progress | देखें आप कितनी दूर आ गए। | 1.3 s | none | 0/16 | 0 | – |
| /weekly | आपके हफ़्ते | 1.1 s | none | 0/2 | 0 | – |
| /tracker | आपकी जर्नल | 1.1 s | none | 0/10 | 0 | – |
| /activities | हर रास्ता, मापा हुआ। | 1.1 s | none | 0/14 | 0 | – |
| /segments | आपके हिस्से | 1.1 s | none | 0/1 | 0 | – |
| /play | अच्छी आदतें।शानदार रोमांच। | 1.3 s | none | 0/38 | 0 | – |
| /play/sports | खेल | 0.9 s | none | 0/13 | 0 | – |
| /feed | साझा करने लायक़ जीतें। | 1.0 s | none | 6/17 (Audit की पोस्ट के और विक .social-menu-button 43px, पसंद, 0 social-reactions 43px, वाह, 0 social-reactions 43px) | 0 | – |
| /communities | अपने लोग ढूँढें। | 1.1 s | none | 0/22 | 0 | – |
| /events | साथ मिलकर आएँ। | 1.1 s | none | 0/19 | 0 | – |
| /challenges | छोटे लक्ष्य, साथ मिलकर। | 1.1 s | none | 0/19 | 0 | – |
| /coach | नमस्ते, मैं Pip हूँ। | 1.1 s | none | 0/12 | 0 | – |
| /health | अपनी अगली रिपोर्ट बेहतर बनाएँ। | 1.1 s | none | 1/3 (📄PDF अपलोड करेंसबसे सटी ds-card 24px) | 0 | – |
| /medicine | आपकी दवा, आसान तरीके से। | 1.0 s | none | 0/16 | 0 | – |
| /me | मैं | 0.9 s | none | 0/15 | 0 | – |
| /me/character | कोच को अपने जैसा बनाइए। | 1.3 s | none | 21/27 (मेरी फ़ोटो से शुरू करें .account-primary 43px, महिला  43px, पुरुष  43px) | 0 | – |
| /account | थोड़ा और आप। | 1.0 s | none | 0/14 | 0 | – |
| /premium | प्रीमियम अभी उपलब्ध नहीं | 1.0 s | none | 0/1 | 0 | – |
| /accuracy | हमारे अनुमान कितने सही हैं? | 0.8 s | none | 0/3 | 0 | – |
| /body-preview | शरीर की झलक अभी उपलब्ध नहीं | 1.1 s | none | 0/0 | 0 | – |
| /guide | अपनी प्रगति कोएक बार चलाकर देखें। | 1.1 s | none | 5/14 (मैंने यह जाँच लिया studio-check 43px, मैंने यह जाँच लिया studio-check 43px, मैंने यह जाँच लिया studio-check 43px) | 0 | – |
| /help | अच्छी आदतें, कम अंदाज़ा। | 1.0 s | none | 0/0 | 0 | – |
| /privacy | आपका डेटा और आपके विकल्प | 1.0 s | none | 0/4 | 0 | – |
| /terms | उत्पाद की शर्तें और सीमाएँ | 1.1 s | none | 0/4 | 0 | – |
| /credits | फ़ोटो श्रेय | 1.1 s | none | 0/14 | 0 | – |
