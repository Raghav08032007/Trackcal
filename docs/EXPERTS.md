# Coaches and dietitians (Phase 16)

Members book paid one-to-one video sessions with coaches, dietitians and yoga teachers whose qualifications TrackCal has
checked. TrackCal finds the members, takes the payment, keeps a commission and pays the expert by UPI.

## Turning it on

1. `alembic upgrade head` (migration 0042 adds the expert tables and the booking columns).
2. In `backend/.env`: `FEATURE_EXPERTS=true`, and `COACH_COMMISSION_PERCENT` (0–50, default 15). Paid sessions use the
   Razorpay keys already set for Premium (`FEATURE_BILLING=true`); add the `order.paid` webhook event if it is not there yet.
3. Make yourself an admin (role `admin`) to see the experts desk at `/experts/admin`.

With the flag off, every `/api/experts` call answers 404 and the pages say "Unavailable".

## How it works

| Step | Who | What happens |
|---|---|---|
| Apply | Expert, at `/experts/studio` | Kind, headline, bio, up to 6 specialties and languages, years, qualifications, registration number, price (₹99–₹9,999 or free), 30/45/60 minutes, video link (https), UPI ID. Needs a verified email. |
| Check | Operator, at `/experts/admin` | Check each qualification and registration number with the issuing body (for dietitians, the Indian Dietetic Association; for yoga, the Yoga Certification Board), then Approve, Pause, or Reject with a note. Approving makes the account `professional`. Changing kind, qualifications or registration later sends the profile back to be checked. |
| Publish times | Expert | Free times in the studio. New times are Premium members' first for 24 hours. |
| Book and pay | Member, at `/experts` → `/expert?id=…` | Pick a time, choose what to share (diary totals, workouts, weight; nothing by default), pay through Razorpay checkout. The time is held 15 minutes while paying. The member gets a GST invoice ("Session with a TrackCal expert"). If the payment arrives after the hold ran out and the time was taken, it is refunded in full automatically. |
| Session | Both | The video link shows only on confirmed bookings. Chat (`/experts/chat`) is open while there is a booking or a coaching link; it is checked every 8 seconds while open; push notifications for new sessions and messages. |
| Cancel / move | Either | Member: free until 24 hours before (full refund, credit note); later, the session stays paid. Expert cancelling: always a full refund. Moving: same expert, at least 24 hours before. |
| Rate / report | Member | Rate once after the session (first name shown). Report a problem from the start until 48 hours after the end; the operator refunds or dismisses. Operators can hide a review. |
| Payout | Operator | An earning is due 48 hours after the session ends (if not reported). "Payouts due" lists each expert's total with their UPI ID; pay by UPI, enter the reference, and press "I've paid". The expert sees it under Earnings. |

Commission: the expert earns the price less the commission, worked out per session and stored on the booking, so changing
`COACH_COMMISSION_PERCENT` later never changes past sessions. A late member cancellation is still paid to the expert.

## Data and privacy

- The registration number is shown to the operator only; members see "checked by TrackCal".
- Sharing uses the existing coaching consent: totals only, never meals, photos or notes; the member can stop in Me.
- The account export includes the expert profile, messages (both sides), reviews written and received, and payouts.
- Erasing an account removes messages and reviews; invoices stay for 8 years without the link to the person (tax law).

## Known limits

- Payouts are manual (UPI by the operator). RazorpayX or Route would automate them; that needs a KYC'd business account.
- Prices are in rupees only.
- Chat is polled, not live; no attachments.
- Video calls use the expert's own link (Meet, Zoom); TrackCal does not host video.
- GST: TrackCal invoices the full price as the supplier. Whether TrackCal acts as principal or as an e-commerce operator
  collecting TCS for the expert is a question for an accountant before launch (see also docs/BILLING.md).
