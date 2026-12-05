# Families (Phase 17)

Up to 5 people share one TrackCal family: one Family plan gives everyone Premium, there is one shopping list and a week of
meals, a parent makes safe profiles for children, and each adult chooses what the others may see.

## Turning it on

1. `alembic upgrade head` (migration 0043 adds the family tables).
2. In `backend/.env`: `FEATURE_FAMILY=true`. For the Family plan, create two Razorpay plans and set
   `RAZORPAY_PLAN_FAMILY_MONTHLY` and `RAZORPAY_PLAN_FAMILY_ANNUAL` (add `_USD`, `_EUR`, `_GBP` for other currencies, as
   for Premium). Billing itself needs `FEATURE_BILLING=true`.
3. The prices in `services/billing.py` are **placeholders**: ₹299 a month, ₹2,499 a year ($6.99 / $59.99, €6.49 / €54.99,
   £5.99 / £49.99). Change them there and in the Razorpay plans together.

With the flag off, every `/api/family` call answers 404 and the Family page says "Unavailable".

## Who can do what

| | Owner | Adult | Child profile |
|---|---|---|---|
| Invite adults (a link, valid 7 days) | yes | yes | no |
| Add a child profile (ages 3–17, with the parent's consent ticked) | yes | yes | no |
| Open their own child's profile, give it a code, rename or remove it | yes (any child) | their own children | no |
| Rename the family | yes | no | no |
| Plan meals, change or delete them | yes | yes | sees them |
| Add to the shopping list and tick things off | yes | yes | yes |
| Remove items, clear ticked items | yes | yes | only items they added |
| See other adults' diary, workouts, weight, sleep | only what each adult shares with them (nothing by default) | same | never |
| Buy a plan | yes | yes | no ("Ask a parent") |

## Child profiles

- A child profile is an account with no email or password of its own (`is_minor`), and it can't link Google. The parent's
  consent is recorded with the date.
- **On the parent's device**: "Open Anya's profile" switches to the child; a banner "You're in Anya's profile. Back to you"
  returns to the parent. The parent's session is kept in its own cookie meanwhile. There is no PIN on "Back to you", so
  hand over a phone only when you are nearby.
- **On the child's own device**: the parent taps "Code for their phone" and gets a 6-digit code, valid 10 minutes and once.
  The child opens "Sign in with a code from my parent", types their first name as the parent wrote it, and the code.
  Wrong codes are limited to 10 tries in 15 minutes per address.
- Children never see calorie numbers (the existing rules for under-18s), and the adult areas are closed to them, both in the
  app and on the server: feed, communities, events, challenges, experts and coaching. They keep the home page, food,
  movement, play, sleep and the family's meals and list.
- The parent sees a child's last 7 days as habits only: days with meals, active minutes, water and sleep. No calories, no
  weights.

## The Family plan

When any member pays for the Family plan, everyone in the family has Premium. Others see "Everyone here has Premium, from
Priya's Family plan." and can't start their own checkout while it runs. When someone leaves, their cover stops; when the
payer leaves, it stops for everyone else.

## Leaving and closing accounts

- An adult leaves from the People tab. If the owner leaves, the longest-standing adult becomes the owner.
- A parent leaving hands their child profiles to the owner. If no adult is left, the children's profiles are closed and the
  family ends.
- Closing an account works the same way. A child profile can't close itself: a parent removes it.
- The export includes your membership, the invites you sent, what you share, and the list items and meals you added.

## Limits

- 5 people, 300 list items, 12 meals a day, 25 ingredients a meal.
- 10 invites, 30 invite previews, 10 joins and 20 child codes an hour per person.
- The list is checked every 20 seconds while the page is open (not live), and on every visit.
- Push notifications (someone joined; you were picked to cook a meal) arrive only with push turned on.
