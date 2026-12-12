"""Calm mind under /api/v1/mind (Phase 22)."""
from flask import Blueprint

from flask_app import route
from routers import mind as handlers

bp = Blueprint('mind', __name__, url_prefix='/api/v1/mind')
route(bp, 'GET', '', handlers.overview)
route(bp, 'POST', '/checkins', handlers.save_checkin)
route(bp, 'DELETE', '/checkins/<day>', handlers.remove_checkin)
route(bp, 'POST', '/sessions', handlers.save_session, status=201)
route(bp, 'POST', '/erase', handlers.erase)
