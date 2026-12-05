"""Families (Phase 17) under /api/v1/family (flag family)."""
from flask import Blueprint

from flask_app import retry_deadlocks, route
from routers import family as handlers

bp = Blueprint('family', __name__, url_prefix='/api/v1/family')
retry_deadlocks(bp)
route(bp, 'GET', '', handlers.overview)
route(bp, 'POST', '', handlers.create, status=201)
route(bp, 'PUT', '', handlers.rename)
route(bp, 'POST', '/leave', handlers.leave)
route(bp, 'POST', '/invites', handlers.invite, status=201)
route(bp, 'GET', '/invites/<code>', handlers.preview)
route(bp, 'POST', '/join', handlers.join)
route(bp, 'DELETE', '/members/<member_id>', handlers.remove)
route(bp, 'POST', '/children', handlers.add_child, status=201)
route(bp, 'PUT', '/children/<child_id>', handlers.rename_child)
route(bp, 'POST', '/children/<child_id>/session', handlers.child_session)
route(bp, 'POST', '/children/<child_id>/code', handlers.child_code)
route(bp, 'POST', '/code', handlers.redeem)
route(bp, 'PUT', '/shares/<member_id>', handlers.set_share)
route(bp, 'GET', '/list', handlers.list_items)
route(bp, 'POST', '/list', handlers.add_item, status=201)
route(bp, 'POST', '/list/bulk', handlers.add_many, status=201)
route(bp, 'POST', '/list/clear', handlers.clear_done)
route(bp, 'PUT', '/list/<item_id>', handlers.change_item)
route(bp, 'DELETE', '/list/<item_id>', handlers.delete_item)
route(bp, 'GET', '/meals', handlers.week)
route(bp, 'POST', '/meals', handlers.add_meal, status=201)
route(bp, 'PUT', '/meals/<meal_id>', handlers.change_meal)
route(bp, 'DELETE', '/meals/<meal_id>', handlers.delete_meal)
route(bp, 'POST', '/meals/<meal_id>/to-list', handlers.meal_to_list)
