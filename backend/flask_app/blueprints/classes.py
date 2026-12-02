"""Follow-along class results and leaderboards under /api/v1/classes (Phase 9)."""
from flask import Blueprint

from flask_app import route
from routers import classes as handlers

bp = Blueprint('classes', __name__, url_prefix='/api/v1/classes')
route(bp, 'POST', '/<class_id>/results', handlers.save_result)
route(bp, 'GET', '/<class_id>/board', handlers.board)
