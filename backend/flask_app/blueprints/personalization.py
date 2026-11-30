"""Personal wellness endpoints under /api/v1/personalization."""
from flask import Blueprint

from flask_app import before_each, retry_deadlocks, route
from routers import personalization as handlers
from routers import today

bp = Blueprint('personalization', __name__, url_prefix='/api/v1/personalization')
retry_deadlocks(bp)  # XP awards; handlers make no external calls before committing
route(bp, 'GET', '/state', handlers.state)
route(bp, 'GET', '/targets', handlers.targets)
route(bp, 'GET', '/targets/adaptive', handlers.adaptive_target)
route(bp, 'PUT', '/targets', handlers.set_targets)
route(bp, 'GET', '/days', handlers.recent_days)
route(bp, 'GET', '/exercise-safety', handlers.exercise_safety_view)
route(bp, 'POST', '/exercise-ack', handlers.exercise_ack)
route(bp, 'GET', '/recovery', handlers.recovery_view)
route(bp, 'POST', '/pain-checkin', handlers.pain_checkin)
route(bp, 'GET', '/today', today.today_view)
route(bp, 'POST', '/task-done', today.task_done)
route(bp, 'GET', '/history-summary', today.history_summary)
route(bp, 'GET', '/progress', today.progress_view)
route(bp, 'POST', '/days/import', handlers.import_days)
route(bp, 'GET', '/days/<day>', handlers.get_day)
route(bp, 'POST', '/days/<day>', handlers.update_day)
route(bp, 'POST', '/onboarding', handlers.save_progress)
route(bp, 'POST', '/measurements', handlers.save_measurement)
route(bp, 'DELETE', '/measurements/<identifier>', handlers.remove_measurement)
route(bp, 'POST', '/plans', handlers.generate_plan)
route(bp, 'POST', '/plans/<identifier>', handlers.update_plan)
route(bp, 'POST', '/activities/<identifier>', handlers.update_activity)
route(bp, 'POST', '/education', handlers.education)
route(bp, 'GET', '/reminders', handlers.due_reminders)
route(bp, 'GET', '/habits', handlers.habit_view)
from routers import readiness
route(bp, 'GET', '/readiness', readiness.readiness_view)   # Phase 8: sleep score, morning report, readiness   # Phase 7: the habit lessons' own-data lines and the water goal
route(bp, 'POST', '/reminders/<identifier>', handlers.reminder_action)
