"""Error types and JSON error responses ({"detail": ...}), the contract the web client already relies on."""
import json
import logging
import uuid

from flask import jsonify

from services.i18n import msg
from sqlalchemy.exc import OperationalError
from werkzeug.exceptions import HTTPException as WerkzeugHTTPException

logger = logging.getLogger('trackcal')


class ApiError(Exception):
    def __init__(self, status_code, detail=None, headers=None):
        super().__init__(detail)
        self.status_code, self.detail, self.headers = status_code, detail, headers or {}


class RequestValidation(Exception):
    def __init__(self, errors):
        super().__init__('Request validation failed')
        self.errors = errors


MYSQL_DEADLOCK = 1213


def is_deadlock(error):
    return getattr(getattr(error, 'orig', None), 'args', (None,))[0] == MYSQL_DEADLOCK


def _respond(status, detail, headers=None):
    from flask_app.binding import encode
    from services.i18n import tr
    if isinstance(detail, str): detail = tr(detail)   # in the person's language when the message is in a server table
    response = jsonify({'detail': encode(detail)}); response.status_code = status
    for key, value in (headers or {}).items(): response.headers[key] = value
    return response


def _remember(error):
    """Group the crash in error_reports for the launch room (Phase 20). Only the error's type, the route pattern and the code
    location are kept: never the message, which can carry the values that were being saved."""
    try:
        import traceback
        from flask import request
        import database
        from services import launch
        frames = traceback.extract_tb(error.__traceback__)
        ours = [f for f in frames if 'site-packages' not in f.filename and '.venv' not in f.filename] or frames
        at = f'{ours[-1].filename.replace(chr(92), "/").rsplit("/backend/", 1)[-1]}:{ours[-1].lineno} {ours[-1].name}' if ours else ''
        stack = '\n'.join(f'{f.filename.replace(chr(92), "/").rsplit("/backend/", 1)[-1]}:{f.lineno} {f.name}' for f in ours[-8:])
        rule = request.url_rule.rule if request.url_rule else request.path
        with database.SessionLocal() as db:
            launch.record_error(db, 'server', type(error).__name__, at, f'{request.method} {rule}', stack)
    except Exception:  # monitoring must never turn one error into two
        logger.warning(json.dumps({'event': 'error_report_failed'}))


def register(app):
    @app.errorhandler(ApiError)
    def api_error(error):
        return _respond(error.status_code, error.detail, error.headers)

    @app.errorhandler(RequestValidation)
    def validation(error):
        return _respond(422, error.errors)

    @app.errorhandler(WerkzeugHTTPException)
    def http_error(error):
        names = {404: 'Not Found', 405: 'Method Not Allowed', 413: 'Request Entity Too Large'}   # kept in English: HTTP's own names
        return _respond(error.code, names.get(error.code, error.name))

    @app.errorhandler(OperationalError)
    def database_busy(error):
        if is_deadlock(error):  # still deadlocked after any retries: nothing was saved, so asking to retry is honest
            return _respond(503, msg('Your change could not be saved because the server was busy. Please try again.'), {'Retry-After': '1'})
        return unexpected(error)

    @app.errorhandler(Exception)
    def unexpected(error):
        request_id = str(uuid.uuid4())
        logger.error(json.dumps({'event': 'request_failed', 'request_id': request_id, 'exception_type': type(error).__name__}))
        _remember(error)
        from services.i18n import tr
        response = jsonify({'detail': tr('An unexpected error occurred. Please contact support with the request ID.'), 'request_id': request_id})
        response.status_code = 500
        return response
