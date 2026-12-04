# Premium and payments: operator guide

Sold through Razorpay, behind the `billing` flag, **off by default**. Prices include GST (18 %) and are in
`services/billing.py` `PLANS` (minor units: paise, cents, pence).

| Plan | INR | USD | EUR | GBP | Razorpay |
|---|---|---|---|---|---|
| Premium, monthly | ₹99 | $2.99 | €2.99 | £2.49 | Subscription |
| Premium, yearly | ₹799 | $24.99 | €24.99 | £21.99 | Subscription |
| Premium+, monthly | ₹199 | $5.99 | €5.49 | £4.99 | Subscription |
| Premium+, yearly | ₹1,599 | $47.99 | €44.99 | £39.99 | Subscription |
| Premium for life | ₹2,999 once | $89.99 | €84.99 | £74.99 | Order (one payment) |
| Coach, monthly / yearly | ₹499 / ₹4,999 | – | – | – | Subscription (coach accounts only) |

**Owner to confirm:** the USD/EUR/GBP prices, Premium+ yearly (₹1,599) and the Coach prices are placeholders.

A 7-day free trial comes with the first subscription (Premium or Premium+), once per person.

| Premium | Premium+ (everything in Premium, and) | Always free |
|---|---|---|
| 100 AI estimates a day instead of 15 (`PREMIUM_DAILY_AI_LIMIT`) | The AI coach, chat and estimates with no daily limit; fair use 1,000 a day (`PLUS_DAILY_AI_LIMIT`) | Food logging, barcode, the food catalog |
| Full history in detail, however old | Unlimited AI grocery lists and meal plans | Camera rep counting |
| Book new coach slots 24 hours early | New programs two weeks early (`early_programs` entitlement) | Reminders, XP, characters, achievements |
| Premium companion accessories | | Blood reports, data export |

**No ads, ever, on any plan.** The Premium page says so, and we never sell data.

## How it works

1. **Currency.** The Premium page suggests one from the device's time zone (India → INR, UK → GBP, euro countries → EUR,
   anywhere else → USD) and the person can pick another. Once a paid plan starts, its currency is fixed. Non-INR payments
   are card only (Razorpay's UPI is for rupees). Razorpay needs a plan per currency, see the setup below.
   *Known gap:* nothing stops someone abroad choosing INR, the cheapest. Razorpay's international cards in INR still work
   for them. If that matters, compare the card's country (`payment.card.international`) in the webhook.
2. **Subscriptions** (`POST /api/v1/subscriptions/checkout` → Razorpay Checkout → `POST /verify`): the server creates the
   Razorpay subscription (trial: `start_at` 7 days away, so only the mandate is authorised now), and verify checks the
   HMAC-SHA256 of `payment_id|subscription_id` with the key secret.
3. **Premium for life** is a Razorpay **order** (`payment_capture: 1`). Verify checks the HMAC of `order_id|payment_id`.
   It is granted at verify, or by the `order.paid` / `payment.captured` webhook if the browser never came back. A running
   subscription is cancelled at once (nothing more is charged for it).
4. **Webhooks** (`POST /api/v1/billing/webhook`): verified by the `X-Razorpay-Signature` HMAC of the raw body, each event
   id applied once. `subscription.authenticated` → trialing · `activated`/`charged`/`resumed` → active (`charged` records the
   payment and issues its invoice) · `pending` → past due (3-day grace) · `halted`/`completed`/`paused` → expired ·
   `cancelled` → cancelled · `updated` → the plan switch took effect · `order.paid`/`payment.captured` → lifetime or the ₹1
   check · `refund.processed`/`refund.created` → refund and credit note (once per refund id).
5. **Changing plan** (Premium ⇄ Premium+, monthly ⇄ yearly): `subscription.edit` with `schedule_change_at: cycle_end`, so it
   starts at the next renewal, with no proration. Only while a paid subscription is running (not during the trial).
   **Razorpay cannot change a plan paid by UPI**: the person is told to cancel and choose the new plan when this one ends.
6. **Cancel**: at the end of the cycle; Premium lasts until the period paid for ends. Lifetime has nothing to cancel.
7. **Refunds.** *Changed your mind:* within 7 days of a payment, once per person, the person refunds it in full on the
   Premium page, and the plan ends at once. *Operator:* any payment, in full or in part, choosing whether the plan ends
   (Premium page → Operator tools, shown only to admins). Refunds made in Razorpay's dashboard arrive by webhook and are
   recorded the same way. Each refunded payment gets one credit note (a second partial refund of the same payment is
   recorded on the payment, but not on a second credit note: a known limit).
8. **Entitlements**: `services/billing.entitlements()` is the only authority; the browser shows what the server says.

No card details ever reach TrackCal.

## Invoices (GST)

Every payment gets an invoice; every refund a credit note. Both are printable at `/invoice?id=…` (Print or save as PDF)
and linked from Payments on the Premium page.

- **Numbers:** `TC/2627/000001` for invoices and `TCN/2627/000001` for credit notes, one series per Indian financial year
  (April to March, IST), with no gaps (a locked counter row), at most 16 characters, as GST rule 46 requires.
- **Tax:** prices include GST, so taxable value = total × 100 / 118.
  - The buyer's state equals the seller's, or is unknown (IGST Act s.12(2)(b)): CGST 9 % + SGST 9 %.
  - Another state: IGST 18 %.
  - A payment in USD, EUR or GBP: **export of services, zero-rated under LUT** (no GST; the invoice shows the LUT number).
  - No GSTIN set for the business: the invoice says the supplier is not registered under GST and charges none.
- **Buyer details:** the person can add a name, address, state and GSTIN under "Details for your invoices". These apply
  to invoices from then on; issued invoices never change (seller and buyer are copied onto each invoice).
- **Kept after account erasure:** invoices and payments stay (without the person id) because tax law requires about 8
  years of records. The privacy page says so.
- SAC 998439 (other online content) by default; your accountant may prefer another.

**Accountant check before real money:** the SAC code, the CGST+SGST rule for an unknown state, export treatment of
foreign-currency payments (place of supply, LUT, foreign exchange received through Razorpay), and whether credit notes
need the original invoice's details in a set format.

## Setting up (Test Mode first)

1. Razorpay Dashboard (**Test Mode**) → Subscriptions → Plans. Create one plan per price and currency, and put each id in
   `backend/.env`. INR uses the plain name; other currencies add `_USD`, `_EUR` or `_GBP`:

   | Env | Plan |
   |---|---|
   | `RAZORPAY_PLAN_MONTHLY`, `…_USD`, `…_EUR`, `…_GBP` | Premium monthly |
   | `RAZORPAY_PLAN_ANNUAL` (+ currencies) | Premium yearly |
   | `RAZORPAY_PLAN_PLUS_MONTHLY` (+ currencies) | Premium+ monthly |
   | `RAZORPAY_PLAN_PLUS_ANNUAL` (+ currencies) | Premium+ yearly |
   | `RAZORPAY_PLAN_COACH_MONTHLY`, `RAZORPAY_PLAN_COACH_ANNUAL` | Coach (INR only) |

   A currency with no plan id is refused at checkout ("Payments aren't configured yet"), so you can start with INR only.
   Lifetime and the ₹1 check need no plan. International payments must be enabled on the Razorpay account for USD, EUR
   and GBP.
2. Settings → API Keys → Test Mode keys → `RAZORPAY_KEY_ID` (`rzp_test_…`), `RAZORPAY_KEY_SECRET`. Outside
   `APP_ENV=production` only `rzp_test_` keys are accepted.
3. Settings → Webhooks → `https://<your-domain>/api/v1/billing/webhook`, a strong secret → `RAZORPAY_WEBHOOK_SECRET`.
   Events: `subscription.authenticated, activated, charged, pending, halted, cancelled, completed, paused, resumed,
   updated`, `order.paid`, `payment.captured`, `refund.processed`, `refund.created`.
4. Business details for invoices: `BUSINESS_LEGAL_NAME`, `BUSINESS_ADDRESS`, `BUSINESS_STATE_CODE` (two digits, e.g.
   `29` for Karnataka), `BUSINESS_GSTIN`, `BUSINESS_LUT_ARN` (for export invoices), `BUSINESS_SAC` (default 998439),
   `BUSINESS_SUPPORT_EMAIL`. Leave `BUSINESS_GSTIN` empty until registered.
5. `FEATURE_BILLING=true`, run `alembic upgrade head` (migration 0041), restart, and test with Razorpay's test cards
   and UPI ids.

## The ₹1 live check (before opening to everyone)

1. Put the **Live** keys and webhook secret in the production secret store (never a file), with `APP_ENV=production`.
2. Sign in as an admin, open Premium → Operator tools → **Run the ₹1 payment check**, and pay ₹1 with a real UPI id or
   card. It goes through Razorpay, the server's signature check, the webhook and an invoice, and grants nothing.
3. Check: Payments shows ₹1 with an invoice (numbered `TC/…/000001` if it is the first); Razorpay's dashboard shows the
   payment captured and the webhook delivered (200).
4. Copy the payment id from Payments into **Refund a payment**, refund it, and check the credit note and the refund in
   Razorpay.

## Before taking real money (owner)

- **Razorpay KYC and Live activation**, with international payments if you sell in USD/EUR/GBP.
- **GST registration** (and a LUT for exports) or keep `BUSINESS_GSTIN` empty; the accountant check above.
- **Terms and refund policy** published and linked (Razorpay requires both). The in-app policy is: refund within 7 days,
  once; cancel any time; lifetime is non-renewing.
- **Support contact** for payment questions (`BUSINESS_SUPPORT_EMAIL`).

## Ethics (kept on purpose)

Price, currency, renewal and trial-end date are shown in plain words before paying, with GST included. The trial-end
reminder appears two days before the first charge. Cancelling and refunds take two taps (ask → confirm) and say exactly
what happens. No countdowns, no "only today" offers, no ads on any plan, no paywall on the core habit.
