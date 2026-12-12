"""Rewards points and partner offers under /api/v1/rewards (Phase 24)."""
from flask import Blueprint

from flask_app import retry_deadlocks, route
from routers import rewards as handlers

bp = Blueprint('rewards', __name__, url_prefix='/api/v1/rewards')
retry_deadlocks(bp)  # settling days and redeeming write the points ledger
route(bp, 'GET', '', handlers.overview)
route(bp, 'POST', '/join', handlers.join)
route(bp, 'POST', '/offers/<offer_id>/redeem', handlers.redeem)
route(bp, 'GET', '/admin', handlers.admin_view)
route(bp, 'POST', '/admin/offers', handlers.admin_create, status=201)
route(bp, 'PUT', '/admin/offers/<offer_id>', handlers.admin_update)
route(bp, 'POST', '/admin/offers/<offer_id>/codes', handlers.admin_codes)
route(bp, 'PUT', '/admin/challenges/<challenge_id>', handlers.admin_sponsor)
