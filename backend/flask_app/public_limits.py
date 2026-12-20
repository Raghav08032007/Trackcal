"""Per-person limits on routes that need no sign-in but spend an allowance the whole service shares.

Food search (/api/foods, flask_app/web_gateway.py) asks USDA FoodData Central with the server's own key (about 1,000 calls an hour)
and Open Food Facts whenever the TrackCal catalog has too few matches, so one script could use the hour up and break search for
everyone. Searches start a moment after typing stops, so a person makes a few a minute. Signed-in people are counted by account (the
access cookie is verified, so a made-up cookie counts as a guest); guests by address, with a lower limit because a mobile carrier can
put many people behind one address. If the count can't be kept (database busy), the search goes ahead: search matters more.
"""
import logging
import os

from flask import jsonify, request

from services.i18n import msg, tr

logger = logging.getLogger('trackcal')
LIMITED = {('GET', '/api/foods'): 'web-food-search'}
LIMIT_REACHED = msg('Request limit reached. Please try again later.')


def per_minute(signed_in):
    name, default = ('FOOD_SEARCH_PER_MINUTE', 60) if signed_in else ('GUEST_FOOD_SEARCH_PER_MINUTE', 30)
    return int(os.getenv(name, str(default)))


def account_id():
    """The signed-in account, from a verified access cookie; None for a guest or a token that doesn't verify."""
    from flask_app.web_gateway import ACCESS
    from routers.auth import _decode_token
    token = request.cookies.get(ACCESS)
    if not token: return None
    try: data = _decode_token(token)
    except Exception: return None
    return data.user_id if data.token_type == 'access' and data.user_id else None


def register(app):
    @app.before_request
    def public_limits():
        action = LIMITED.get((request.method, request.path.rstrip('/')))
        if not action: return None
        import database
        from flask_app.errors import ApiError
        from services.abuse_limits import consume
        user = account_id()
        subject = f'user:{user}' if user else f'ip:{request.remote_addr or "unknown"}'
        try:
            with database.SessionLocal() as db: consume(db, action, subject, per_minute(bool(user)), 60)
        except ApiError as limited:
            response = jsonify({'error': tr(LIMIT_REACHED)}); response.status_code = 429
            response.headers.update(limited.headers or {})
            return response
        except Exception:
            logger.warning('public limit not checked for %s', action, exc_info=True)
        return None
