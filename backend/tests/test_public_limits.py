"""Food search and barcode lookup need no sign-in but spend allowances the whole service shares (USDA, Open Food Facts), so each
person has a per-minute limit: by account when signed in (a verified cookie), by address for guests (flask_app/public_limits.py)."""
import time
import uuid
from types import SimpleNamespace

import pytest

from flask_app import web_gateway
from services import abuse_limits
from tests.test_web_gateway import browser, signed_up

CATALOG = [{'id': f'f{i}', 'name': f'Banana {i}', 'calories': 89} for i in range(12)]   # a full page, so nothing goes outside


@pytest.fixture
def limits(monkeypatch):
    monkeypatch.setattr(web_gateway, '_catalog_foods', lambda query: list(CATALOG))
    monkeypatch.setattr(web_gateway, '_external', lambda *a, **k: pytest.fail('the catalog had enough'))
    now = time.time()
    monkeypatch.setattr(abuse_limits, 'time', SimpleNamespace(time=lambda: now))   # one minute window for the whole test
    monkeypatch.setenv('GUEST_FOOD_SEARCH_PER_MINUTE', '2'); monkeypatch.setenv('FOOD_SEARCH_PER_MINUTE', '3')


def search(client, address):
    return client.get('/api/foods?q=banana', environ_base={'REMOTE_ADDR': address})


def test_guests_are_limited_per_address(limits):
    address, other = f'203.0.113.{uuid.uuid4().int % 250}', f'198.51.100.{uuid.uuid4().int % 250}'
    guest = browser()
    assert [search(guest, address).status_code for _ in range(3)] == [200, 200, 429]
    refused = search(guest, address)
    assert refused.get_json() == {'error': 'Request limit reached. Please try again later.'} and int(refused.headers['Retry-After']) <= 60
    assert search(browser(), other).status_code == 200                                     # someone else is unaffected


def test_signed_in_people_count_by_account_not_address(limits):
    address = f'192.0.2.{uuid.uuid4().int % 250}'
    person = browser(); signed_up(person)
    assert [search(person, address).status_code for _ in range(4)] == [200, 200, 200, 429]
    assert search(browser(), address).status_code == 200                                   # a guest at the same address has their own count
    forged = browser(); forged.set_cookie(web_gateway.ACCESS, 'made-up')
    assert search(forged, address).status_code == 200                                      # a cookie that doesn't verify counts as that guest
    assert search(forged, address).status_code == 429


def test_search_goes_ahead_when_the_count_cannot_be_kept(limits, monkeypatch):
    def down(*a, **k): raise RuntimeError('database busy')
    monkeypatch.setattr(abuse_limits, 'consume', down)
    assert search(browser(), '192.0.2.1').status_code == 200


def test_barcode_lookups_have_their_own_lower_limit(limits, monkeypatch):
    from services import barcode_lookup
    monkeypatch.setattr(barcode_lookup, 'lookup', lambda db, code: {'barcode': code, 'complete': True})
    monkeypatch.setenv('GUEST_BARCODE_LOOKUPS_PER_MINUTE', '1')
    address, guest = f'198.51.100.{uuid.uuid4().int % 250}', browser()
    scan = lambda: guest.get('/api/barcode?code=4006381333931', environ_base={'REMOTE_ADDR': address}).status_code
    assert [scan(), scan()] == [200, 429]
    assert search(guest, address).status_code == 200                                      # searching keeps its own count


def test_other_routes_are_not_counted(limits):
    address = f'203.0.113.{uuid.uuid4().int % 250}'
    for _ in range(4): assert browser().get('/api/health', environ_base={'REMOTE_ADDR': address}).status_code == 200
