"""The Wear OS watch under /api/v1/watch (Phase 13): linking with a short code, and the watch key's two routes (today's summary
and saving a workout)."""
from flask import Blueprint

from flask_app import route
from routers import watch as handlers

bp = Blueprint('watch', __name__, url_prefix='/api/v1/watch')
route(bp, 'POST', '/start', handlers.start)
route(bp, 'POST', '/claim', handlers.claim)
route(bp, 'POST', '/approve', handlers.approve)
route(bp, 'GET', '/status', handlers.status)
route(bp, 'DELETE', '/devices/<device_id>', handlers.unlink)
route(bp, 'GET', '/today', handlers.today)
route(bp, 'POST', '/workouts', handlers.save_workout, status=201)
