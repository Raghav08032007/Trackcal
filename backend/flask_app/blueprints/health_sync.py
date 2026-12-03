"""Health Connect sync under /api/v1/health-sync (Phase 11): linking a phone (signed in), and the phone app's sync key
routes (pair, import, export)."""
from flask import Blueprint

from flask_app import route
from routers import health_sync as handlers

bp = Blueprint('health_sync', __name__, url_prefix='/api/v1/health-sync')
route(bp, 'POST', '/link', handlers.link)
route(bp, 'GET', '/status', handlers.status)
route(bp, 'DELETE', '/devices/<device_id>', handlers.unlink)
route(bp, 'POST', '/pair', handlers.pair)
route(bp, 'POST', '/import', handlers.import_data)
route(bp, 'GET', '/export', handlers.export_data)
