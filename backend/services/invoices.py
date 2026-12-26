"""Tax invoices and credit notes for payments (Phase 15). Prices include GST.

Numbers run in order, without gaps, per financial year (April to March, India time): TC/2627/000001 for invoices and
TCN/2627/000001 for credit notes (at most 16 characters, as GST requires). An invoice is fixed when issued: the seller's
and buyer's details are copied in, so later changes to either never alter it.

Tax (the seller's details come from backend/.env; see docs/BILLING.md, and check the choices with an accountant):
  no BUSINESS_GSTIN  → "unregistered": a receipt, no tax lines ("not registered under GST").
  paid in USD/EUR/GBP → "export": supply of services outside India, zero-rated (under the LUT in BUSINESS_LUT_ARN).
  paid in INR        → 18% GST inside the price: CGST 9% + SGST 9% when the buyer's state is the seller's ("intra"),
                       else IGST 18% ("inter"). With no state on record the place of supply is the seller's own
                       (IGST Act s.12(2)(b)), so intra.
"""
import os
from datetime import timedelta

from sqlalchemy.exc import IntegrityError

import models
from timeutil import utcnow

GST_RATE_BP = 1800   # 18.00 %
DESCRIPTIONS = {'premium_monthly': 'TrackCal Premium, monthly', 'premium_annual': 'TrackCal Premium, yearly', 'plus_monthly': 'TrackCal Premium+, monthly',
                'plus_annual': 'TrackCal Premium+, yearly', 'premium_lifetime': 'TrackCal Premium, lifetime', 'coach_monthly': 'TrackCal Coach, monthly',
                'coach_annual': 'TrackCal Coach, yearly', 'payment_check': 'Payment check',
                'expert_session': 'Session with a TrackCal expert', 'family_monthly': 'TrackCal Family, monthly', 'family_annual': 'TrackCal Family, yearly'}


def seller():
    return {'name': os.getenv('BUSINESS_LEGAL_NAME', '').strip() or 'TrackCal', 'address': os.getenv('BUSINESS_ADDRESS', '').strip() or None,
            'state_code': os.getenv('BUSINESS_STATE_CODE', '').strip() or None, 'gstin': os.getenv('BUSINESS_GSTIN', '').strip().upper() or None,
            'sac': os.getenv('BUSINESS_SAC', '998439').strip(), 'lut': os.getenv('BUSINESS_LUT_ARN', '').strip() or None,
            'email': os.getenv('BUSINESS_SUPPORT_EMAIL', '').strip() or None}


def fiscal_year(moment):
    india = moment + timedelta(hours=5, minutes=30)
    start = india.year if india.month >= 4 else india.year - 1
    return f'{start % 100:02d}{(start + 1) % 100:02d}'


def next_number(db, series, moment):
    fiscal = fiscal_year(moment)
    for _ in range(3):
        row = db.query(models.InvoiceCounter).filter_by(series=series, fiscal=fiscal).with_for_update().first()
        if row:
            row.last += 1; db.flush()
            return f'{series}/{fiscal}/{row.last:06d}'
        try:
            with db.begin_nested(): db.add(models.InvoiceCounter(series=series, fiscal=fiscal, last=0))
        except IntegrityError: pass   # someone else started this year's series at the same moment: lock theirs
    raise RuntimeError('invoice number unavailable')


def split(total, mode):
    """(taxable, cgst, sgst, igst) for a GST-inclusive total in minor units."""
    if mode not in ('intra', 'inter'): return total, 0, 0, 0
    taxable = round(total * 10000 / (10000 + GST_RATE_BP)); tax = total - taxable
    if mode == 'inter': return taxable, 0, 0, tax
    return taxable, tax // 2, tax - tax // 2, 0


def tax_mode(seller_details, buyer, currency):
    if not seller_details['gstin']: return 'unregistered'
    if currency != 'INR': return 'export'
    state = buyer.get('state_code') or seller_details['state_code']
    return 'intra' if state == seller_details['state_code'] else 'inter'


def buyer_details(db, user_id):
    user = db.get(models.User, user_id)
    profile = db.query(models.UserProfile).filter_by(user_id=user_id).first()
    billing = db.get(models.BillingProfile, user_id)
    return {'name': (billing and billing.legal_name) or (profile and profile.display_name) or (user.email.split('@')[0] if user else ''),
            'email': user.email if user else None, 'address': billing and billing.address, 'state_code': billing and billing.state_code,
            'gstin': billing and billing.gstin, 'country': profile and profile.country_code}


def issue(db, payment):
    """The invoice for a payment (once). Returns it."""
    found = db.query(models.Invoice).filter_by(payment_id=payment.id, kind='invoice').first()
    if found or not payment.user_id: return found
    now, me, them = utcnow(), seller(), buyer_details(db, payment.user_id)
    mode = tax_mode(me, them, payment.currency)
    taxable, cgst, sgst, igst = split(payment.amount_cents, mode)
    invoice = models.Invoice(number=next_number(db, 'TC', now), kind='invoice', user_id=payment.user_id, payment_id=payment.id, issued_at=now,
                             description=DESCRIPTIONS.get(payment.plan_id, 'TrackCal'), currency=payment.currency, total_minor=payment.amount_cents,
                             taxable_minor=taxable, cgst_minor=cgst, sgst_minor=sgst, igst_minor=igst, tax_mode=mode, seller=me, buyer=them)
    db.add(invoice); db.flush()
    return invoice


def credit_note(db, payment, amount, refund_id=None):
    """A credit note against the payment's invoice for one refund (once per refund id), with the tax reversed in proportion.
    Several partial refunds get one each, and together they never exceed the invoice."""
    original = issue(db, payment)
    if not original: return None
    key = (refund_id or '')[:64]
    notes = db.query(models.Invoice).filter_by(payment_id=payment.id, kind='credit_note').all()
    if any(n.refund_key == key for n in notes): return None
    amount = min(int(amount), original.total_minor - sum(n.total_minor for n in notes))
    if amount <= 0: return None
    if original.tax_mode in ('intra', 'inter'): taxable, cgst, sgst, igst = split(amount, original.tax_mode)
    else: taxable, cgst, sgst, igst = amount, 0, 0, 0
    note = models.Invoice(number=next_number(db, 'TCN', utcnow()), kind='credit_note', user_id=original.user_id, payment_id=payment.id, original_id=original.id,
                          issued_at=utcnow(), description='Refund: ' + original.description, currency=original.currency, total_minor=amount,
                          taxable_minor=taxable, cgst_minor=cgst, sgst_minor=sgst, igst_minor=igst, tax_mode=original.tax_mode,
                          seller=original.seller, buyer=original.buyer, refund_key=key)
    db.add(note); db.flush()
    return note


def as_json(invoice):
    return {'id': invoice.id, 'number': invoice.number, 'kind': invoice.kind, 'issued_at': invoice.issued_at.isoformat() + 'Z',
            'description': invoice.description, 'currency': invoice.currency, 'total': invoice.total_minor, 'taxable': invoice.taxable_minor,
            'cgst': invoice.cgst_minor, 'sgst': invoice.sgst_minor, 'igst': invoice.igst_minor, 'gst_rate': GST_RATE_BP / 100,
            'tax_mode': invoice.tax_mode, 'seller': invoice.seller, 'buyer': invoice.buyer, 'original_id': invoice.original_id}
