"""Launch under /api/v1/launch (Phase 20): ratings, beta applications, error reports, public accuracy, the launch room."""
from flask import Blueprint

from flask_app import route
from routers import launch as handlers

bp = Blueprint('launch', __name__, url_prefix='/api/v1/launch')
route(bp, 'GET', '/rating-prompt', handlers.rating_prompt)
route(bp, 'POST', '/ratings', handlers.add_rating, status=201)
route(bp, 'GET', '/ratings', handlers.ratings)
route(bp, 'POST', '/beta', handlers.apply_beta, status=201)
route(bp, 'GET', '/beta', handlers.beta)
route(bp, 'POST', '/beta/<application_id>', handlers.decide_beta)
route(bp, 'POST', '/errors', handlers.report_error, status=201)
route(bp, 'GET', '/errors', handlers.errors)
route(bp, 'POST', '/errors/<fingerprint>/resolve', handlers.resolve)
route(bp, 'GET', '/accuracy', handlers.public_accuracy)
route(bp, 'GET', '/room', handlers.launch_room)
