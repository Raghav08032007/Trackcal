"""Per-person limits on routes that need no sign-in but spend an allowance the whole service shares.

Food search (/api/foods, flask_app/web_gateway.py) asks USDA FoodData Central with the server's own key (about 1,000 calls an hour)
and Open Food Facts whenever the TrackCal catalog has too few matches, so one script could use the hour up and break search for
everyone. Searches start a moment after typing stops, so a person makes a few a minute. Signed-in people are counted by account (the
access cookie is verified, so a made-up cookie counts as a guest); guests by address, with a lower limit because a mobile carrier can
put many people behind one address. Barcode lookup (/api/barcode) is the same with Open Food Facts, which asks apps to stay under
about 100 product reads a minute from one server; a scan is one lookup, so its limits are lower. If the count can't be kept
(database busy), the request goes ahead: searching and scanning matter more.
"""
import logging
import os

from flask import jsonify, request

from services.i18n import msg, tr

logger = logging.getLogger('trackcal')
# (method, path): (bucket, setting for signed-in people, their default, setting for guests, their default), per minute
LIMITED = {('GET', '/api/foods'): ('web-food-search', 'FOOD_SEARCH_PER_MINUTE', 60, 'GUEST_FOOD_SEARCH_PER_MINUTE', 30),
           ('GET', '/api/barcode'): ('web-barcode', 'BARCODE_LOOKUPS_PER_MINUTE', 20, 'GUEST_BARCODE_LOOKUPS_PER_MINUTE', 10)}
LIMIT_REACHED = msg('Request limit reached. Please try again later.')


def per_minute(rule, signed_in):
    _, member, member_default, guest, guest_default = rule
    name, default = (member, member_default) if signed_in else (guest, guest_default)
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
        rule = LIMITED.get((request.method, request.path.rstrip('/')))
        if not rule: return None
        action = rule[0]
        import database
        from flask_app.errors import ApiError
        from services.abuse_limits import consume
        user = account_id()
        subject = f'user:{user}' if user else f'ip:{request.remote_addr or "unknown"}'
        try:
            with database.SessionLocal() as db: consume(db, action, subject, per_minute(rule, bool(user)), 60)
        except ApiError as limited:
            response = jsonify({'error': tr(LIMIT_REACHED)}); response.status_code = 429
            response.headers.update(limited.headers or {})
            return response
        except Exception:
            logger.warning('public limit not checked for %s', action, exc_info=True)
        return None
