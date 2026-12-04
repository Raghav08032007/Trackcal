"""Subscriptions endpoints under /api/v1/subscriptions."""
from flask import Blueprint

from flask_app import before_each, route
from routers import subscriptions as handlers

bp = Blueprint('subscriptions', __name__, url_prefix='/api/v1/subscriptions')
route(bp, 'GET', '/plans', handlers.list_plans)
route(bp, 'GET', '/status', handlers.subscription_status)
route(bp, 'GET', '/history', handlers.billing_history)
route(bp, 'POST', '/cancel', handlers.cancel_subscription)
route(bp, 'POST', '/checkout', handlers.checkout)
route(bp, 'POST', '/verify', handlers.verify)
route(bp, 'POST', '/switch', handlers.switch_plan)
route(bp, 'POST', '/refund', handlers.refund)
route(bp, 'POST', '/admin/refund', handlers.admin_refund)
route(bp, 'POST', '/admin/payment-check', handlers.payment_check)
route(bp, 'GET', '/invoices', handlers.list_invoices)
route(bp, 'GET', '/invoices/<invoice_id>', handlers.get_invoice)
route(bp, 'GET', '/billing-details', handlers.get_billing_details)
route(bp, 'PUT', '/billing-details', handlers.save_billing_details)
