"""GPS outdoors (Phase 12) under /api/v1/outdoors: saved routes, the heatmap, running plans and live location links."""
from flask import Blueprint

from flask_app import route
from routers import outdoors as handlers

bp = Blueprint('outdoors', __name__, url_prefix='/api/v1/outdoors')
route(bp, 'GET', '/routes', handlers.list_routes)
route(bp, 'POST', '/routes', handlers.create_route, status=201)
route(bp, 'GET', '/routes/<route_id>', handlers.get_route)
route(bp, 'DELETE', '/routes/<route_id>', handlers.delete_route, status=204)
route(bp, 'GET', '/heatmap', handlers.heatmap)
route(bp, 'GET', '/plan', handlers.get_plan)
route(bp, 'POST', '/plan', handlers.create_plan, status=201)
route(bp, 'DELETE', '/plan/<plan_id>', handlers.end_plan, status=204)
route(bp, 'POST', '/plan/<plan_id>/runs/<key>', handlers.record_run)
route(bp, 'POST', '/live', handlers.start_live, status=201)
route(bp, 'POST', '/live/<share_id>/point', handlers.live_point)
route(bp, 'POST', '/live/<share_id>/end', handlers.end_live)
route(bp, 'DELETE', '/live/<share_id>', handlers.stop_live, status=204)
route(bp, 'GET', '/live/view/<token>', handlers.view_live)
