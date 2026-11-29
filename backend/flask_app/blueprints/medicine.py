"""Weight-loss medicine companion endpoints under /api/v1/medicine (Phase 5)."""
from flask import Blueprint

from flask_app import route
from routers import medicine as handlers

bp = Blueprint('medicine', __name__, url_prefix='/api/v1/medicine')
route(bp, 'GET', '', handlers.overview)
route(bp, 'POST', '/course', handlers.set_course)
route(bp, 'POST', '/course/end', handlers.end_course)
route(bp, 'POST', '/doses', handlers.log_dose)
route(bp, 'DELETE', '/doses/<identifier>', handlers.delete_dose)
route(bp, 'POST', '/effects', handlers.log_effect)
route(bp, 'DELETE', '/effects/<identifier>', handlers.delete_effect)
route(bp, 'GET', '/report', handlers.report)
