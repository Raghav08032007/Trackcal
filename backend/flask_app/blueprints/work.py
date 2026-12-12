"""TrackCal at work under /api/v1/work (Phase 24): companies, teams, team challenges and the group-only report."""
from flask import Blueprint

from flask_app import route
from routers import work as handlers

bp = Blueprint('work', __name__, url_prefix='/api/v1/work')
route(bp, 'GET', '', handlers.overview)
route(bp, 'POST', '', handlers.start, status=201)
route(bp, 'POST', '/preview', handlers.preview)
route(bp, 'POST', '/join', handlers.join)
route(bp, 'PUT', '/team', handlers.choose_team)
route(bp, 'DELETE', '/membership', handlers.leave)
route(bp, 'GET', '/admin', handlers.admin_view)
route(bp, 'DELETE', '/admin', handlers.admin_close)
route(bp, 'POST', '/admin/code', handlers.admin_code)
route(bp, 'POST', '/admin/teams', handlers.admin_add_team)
route(bp, 'PUT', '/admin/teams/<team_id>', handlers.admin_rename_team)
route(bp, 'DELETE', '/admin/teams/<team_id>', handlers.admin_delete_team)
route(bp, 'PUT', '/admin/people/<person_id>', handlers.admin_role)
route(bp, 'DELETE', '/admin/people/<person_id>', handlers.admin_remove)
route(bp, 'POST', '/admin/challenges', handlers.admin_challenge)
route(bp, 'DELETE', '/admin/challenges/<challenge_id>', handlers.admin_cancel)
