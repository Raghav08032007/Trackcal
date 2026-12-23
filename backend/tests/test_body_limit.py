"""The API refuses request bodies over 16 MB itself (flask_app/__init__.py), not only at the edge proxy: the largest body a
route accepts is a 15,000,000-byte base64 photo, so nothing real is affected."""
from tests.test_web_gateway import app, browser

WEBHOOK = '/api/v1/billing/webhook'   # reads the raw body with no sign-in


def test_the_api_has_its_own_body_limit_above_every_route_limit():
    assert app.config['MAX_CONTENT_LENGTH'] == 16_000_000


def test_a_body_over_the_limit_is_refused_before_it_is_read():
    response = browser().post(WEBHOOK, data=b'x' * 16_000_001, content_type='application/json')
    assert response.status_code == 413
    assert response.get_json() == {'detail': 'Request Entity Too Large'}


def test_a_body_under_the_limit_still_reaches_the_route():
    response = browser().post(WEBHOOK, data=b'x' * 300_000, content_type='application/json')
    assert response.status_code == 400 and response.get_json() == {'error': 'Invalid signature'}   # the route's own answer
