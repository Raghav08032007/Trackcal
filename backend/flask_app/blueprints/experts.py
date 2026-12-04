"""Human coaches, dietitians and yoga teachers under /api/v1/experts (flag experts, Phase 16)."""
from flask import Blueprint

from flask_app import route
from routers import experts as handlers

bp = Blueprint('experts', __name__, url_prefix='/api/v1/experts')
route(bp, 'GET', '', handlers.browse)
route(bp, 'GET', '/me', handlers.mine)
route(bp, 'PUT', '/me', handlers.apply)
route(bp, 'POST', '/me/pause', handlers.pause)
route(bp, 'GET', '/earnings', handlers.earnings)
route(bp, 'GET', '/clients', handlers.clients)
route(bp, 'GET', '/bookings', handlers.my_bookings)
route(bp, 'POST', '/bookings', handlers.book, status=201)
route(bp, 'POST', '/bookings/verify', handlers.verify)
route(bp, 'POST', '/bookings/<booking_id>/cancel', handlers.cancel)
route(bp, 'POST', '/bookings/<booking_id>/move', handlers.move)
route(bp, 'POST', '/bookings/<booking_id>/review', handlers.review, status=201)
route(bp, 'POST', '/bookings/<booking_id>/report', handlers.report)
route(bp, 'GET', '/threads', handlers.threads)
route(bp, 'GET', '/threads/<coach_id>/<client_id>', handlers.messages)
route(bp, 'POST', '/threads/<coach_id>/<client_id>', handlers.send, status=201)
route(bp, 'GET', '/admin/applications', handlers.applications)
route(bp, 'POST', '/admin/applications/<expert_id>', handlers.decide)
route(bp, 'GET', '/admin/payouts', handlers.payouts_due)
route(bp, 'POST', '/admin/payouts', handlers.record_payout, status=201)
route(bp, 'GET', '/admin/disputes', handlers.disputes)
route(bp, 'POST', '/admin/disputes/<booking_id>', handlers.settle_dispute)
route(bp, 'POST', '/admin/reviews/<review_id>/hide', handlers.hide_review)
route(bp, 'GET', '/<expert_id>', handlers.profile)
