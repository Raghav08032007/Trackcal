"""Cycle tracking under /api/v1/cycle (Phase 21)."""
from flask import Blueprint

from flask_app import route
from routers import cycle as handlers

bp = Blueprint('cycle', __name__, url_prefix='/api/v1/cycle')
route(bp, 'GET', '', handlers.page)
route(bp, 'POST', '/settings', handlers.save_settings)
route(bp, 'POST', '/days/<day>', handlers.log_day)
route(bp, 'POST', '/pin', handlers.set_pin)
route(bp, 'POST', '/pin/remove', handlers.remove_pin)
route(bp, 'POST', '/unlock', handlers.unlock)
route(bp, 'POST', '/hidden', handlers.set_hidden)
route(bp, 'GET', '/shares', handlers.shares)
route(bp, 'POST', '/shares', handlers.create_share, status=201)
route(bp, 'POST', '/shares/accept', handlers.accept_share)
route(bp, 'DELETE', '/shares/<share_id>', handlers.stop_share)
route(bp, 'GET', '/partner/<share_id>', handlers.partner)
route(bp, 'POST', '/erase', handlers.erase)
