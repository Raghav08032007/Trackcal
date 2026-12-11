"""Glucose and meals under /api/v1/glucose (Phase 19): which foods spike you."""
from flask import Blueprint

from flask_app import route
from routers import glucose as handlers

bp = Blueprint('glucose', __name__, url_prefix='/api/v1/glucose')
route(bp, 'GET', '/summary', handlers.summary)
route(bp, 'POST', '/readings', handlers.add_reading, status=201)
route(bp, 'DELETE', '/readings/<reading_id>', handlers.delete_reading)
route(bp, 'POST', '/import', handlers.import_file)
route(bp, 'DELETE', '/sources/<source>', handlers.delete_source)
route(bp, 'POST', '/meals/<meal_id>/time', handlers.meal_time)
