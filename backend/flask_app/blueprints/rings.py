"""Rings, streaks and the recap under /api/v1/rings (Phase 23). The club league lives under /api/v1/communities."""
from flask import Blueprint

from flask_app import route
from routers import rings as handlers

bp = Blueprint('rings', __name__, url_prefix='/api/v1/rings')
route(bp, 'GET', '', handlers.overview)
route(bp, 'PUT', '/settings', handlers.save_settings)
route(bp, 'POST', '/rest', handlers.rest_today)
route(bp, 'GET', '/recap', handlers.recap_view)
