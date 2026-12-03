"""Phase 14: Sign in with Google. Google's ID token is checked against Google's signing keys (here a test key served from a
file), then signs in the linked account, links an account with the same address, or creates one. Also: what is refused, the
unverified-address takeover guard, closed accounts, linking and unlinking from Me -> Account, and the browser's cookie session."""
import json
import time
import uuid

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

import database
import models
from services import google_signin
from tests.client import client
from tests.test_web_gateway import browser, post

CLIENT_ID = 'test-client.apps.googleusercontent.com'
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
A = '/api/v1/auth'


@pytest.fixture(autouse=True)
def google(monkeypatch, tmp_path):
    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key()))
    certs = tmp_path / 'certs.json'
    certs.write_text(json.dumps({'keys': [{**jwk, 'kid': 'test-key', 'alg': 'RS256', 'use': 'sig'}]}))
    monkeypatch.setenv('GOOGLE_CLIENT_ID', CLIENT_ID)
    monkeypatch.setenv('GOOGLE_CERTS_URL', certs.as_uri())
    google_signin._clients.clear()
    yield
    google_signin._clients.clear()


def token(sub=None, email=None, key=KEY, kid='test-key', **claims):
    now = int(time.time())
    body = {'iss': 'https://accounts.google.com', 'aud': CLIENT_ID, 'sub': sub or str(uuid.uuid4().int)[:21], 'email': email or f'qa-g-{uuid.uuid4().hex}@gmail.example.com',
            'email_verified': True, 'name': 'Asha Rao', 'iat': now, 'exp': now + 3600, **claims}
    return jwt.encode(body, key, algorithm='RS256', headers={'kid': kid})


def sign_in(credential, **extra):
    return client.post(f'{A}/google', json={'credential': credential, **extra})


def bearer(response): return {'Authorization': 'Bearer ' + response.json()['access_token']}


def password_account(email, verified=True):
    made = client.post(f'{A}/signup', json={'email': email, 'password': 'Synthetic-google-123!'})
    assert made.status_code == 201
    with database.SessionLocal() as db:
        db.query(models.User).filter_by(email=email).one().email_verified = verified; db.commit()
    return made


def test_a_first_google_sign_in_makes_an_account_with_no_password_and_the_next_one_signs_in():
    sub, email = '104857600000000000001', f'qa-g-{uuid.uuid4().hex}@gmail.example.com'
    first = sign_in(token(sub, email), language_code='hi')
    assert first.status_code == 200 and first.json()['created'] is True
    me = client.get(f'{A}/me', headers=bearer(first)).json()
    assert me['email'] == email
    with database.SessionLocal() as db:
        user = db.query(models.User).filter_by(email=email).one()
        assert user.hashed_password is None and user.email_verified
        assert db.query(models.UserProfile).filter_by(user_id=user.id).one().display_name == 'Asha Rao'
        assert db.query(models.UserProfile).filter_by(user_id=user.id).one().language_code == 'hi'
    methods = client.get(f'{A}/sign-in-methods', headers=bearer(first)).json()
    assert methods['password'] is False and methods['google']['email'] == email and methods['google_client_id'] == CLIENT_ID
    again = sign_in(token(sub, email))
    assert again.json()['created'] is False and again.json()['user_id'] == first.json()['user_id']
    refreshed = client.post(f'{A}/refresh', json={'refresh_token': again.json()['refresh_token']})
    assert refreshed.status_code == 200                                     # a password-less session renews like any other


def test_only_a_real_google_token_for_this_app_is_accepted():
    now = int(time.time())
    for bad in [token(aud='someone-else.apps.googleusercontent.com'), token(iss='https://evil.example.com'), token(exp=now - 120, iat=now - 3720),
                token(email_verified=False), token(key=OTHER_KEY), token(kid='unknown-key'), token()[:-6] + 'AAAAAA', 'not.a.token']:
        assert sign_in(bad).status_code in (401, 422), bad
    unsigned = jwt.encode({'iss': 'accounts.google.com', 'aud': CLIENT_ID, 'sub': '1', 'email': 'x@gmail.example.com', 'email_verified': True,
                           'iat': now, 'exp': now + 60}, None, algorithm='none')
    assert sign_in(unsigned + 'x' * 20).status_code == 401
    assert sign_in(token(iss='accounts.google.com')).status_code == 200    # Google uses both spellings of its issuer


def test_without_a_client_id_google_sign_in_says_it_is_not_set_up(monkeypatch):
    monkeypatch.delenv('GOOGLE_CLIENT_ID')
    refused = client.post(f'{A}/google', json={'credential': token()}, headers={'Accept-Language': 'es'})
    assert refused.status_code == 503 and 'Google' in refused.json()['detail'] and 'set up' not in refused.json()['detail']   # in Spanish
    assert client.get(f'{A}/signup-config').json()['google_client_id'] is None


def test_google_links_to_a_verified_account_with_the_same_address_and_the_password_still_works():
    email = f'qa-g-{uuid.uuid4().hex}@gmail.example.com'
    made = password_account(email, verified=True)
    linked = sign_in(token('204857600000000000002', email))
    assert linked.status_code == 200 and linked.json()['linked'] is True and linked.json()['user_id'] == made.json()['user_id']
    assert client.post(f'{A}/login', data={'username': email, 'password': 'Synthetic-google-123!'}).status_code == 200
    assert client.get(f'{A}/me', headers=bearer(made)).status_code == 200    # existing sessions carry on


def test_an_unproven_password_on_the_same_address_stops_working_when_google_proves_who_owns_it():
    email = f'qa-g-{uuid.uuid4().hex}@gmail.example.com'
    squatter = password_account(email, verified=False)          # someone registered the address without owning it
    owner = sign_in(token('304857600000000000003', email))
    assert owner.status_code == 200 and owner.json()['linked'] is True
    assert client.post(f'{A}/login', data={'username': email, 'password': 'Synthetic-google-123!'}).status_code == 401
    assert client.get(f'{A}/me', headers=bearer(squatter)).status_code == 401   # their session ended too
    assert client.get(f'{A}/me', headers=bearer(owner)).status_code == 200


def test_a_closed_account_is_not_reopened_by_google():
    sub, email = '404857600000000000004', f'qa-g-{uuid.uuid4().hex}@gmail.example.com'
    made = sign_in(token(sub, email))
    assert client.delete('/api/v1/users/account', headers=bearer(made)).status_code == 200
    assert sign_in(token(sub, email)).status_code == 403
    assert sign_in(token('404857600000000000099', email)).status_code == 403       # nor by another Google account on that address


def test_link_and_unlink_from_me_account():
    email = f'qa-g-{uuid.uuid4().hex}@tests.example.com'
    me = bearer(password_account(email))
    google = token('504857600000000000005', 'asha.rao@gmail.example.com')
    linked = client.post(f'{A}/google/link', headers=me, json={'credential': google})
    assert linked.status_code == 200 and linked.json()['google']['email'] == 'asha.rao@gmail.example.com' and linked.json()['password'] is True
    assert sign_in(google).json()['user_id'] == client.get(f'{A}/me', headers=me).json()['id']   # now signs in to this account
    assert client.post(f'{A}/google/link', headers=me, json={'credential': token()}).status_code == 409   # one Google per account
    other = bearer(password_account(f'qa-g-{uuid.uuid4().hex}@tests.example.com'))
    assert client.post(f'{A}/google/link', headers=other, json={'credential': google}).status_code == 409  # already someone's
    assert client.delete(f'{A}/google', headers=me).json()['google'] is None
    assert sign_in(google).json()['created'] is True                          # unlinked: that Google account is now separate


def test_a_google_only_account_cannot_remove_its_only_way_in():
    made = sign_in(token())
    refused = client.delete(f'{A}/google', headers=bearer(made))
    assert refused.status_code == 400 and 'password' in refused.json()['detail']
    assert client.get(f'{A}/sign-in-methods', headers=bearer(made)).json()['google'] is not None


def test_the_browser_gets_a_cookie_session_and_cannot_be_driven_from_another_site():
    person = browser()
    assert post(person, '/api/account/google', {'credential': token()}, origin='https://evil.example.com').status_code == 403
    signed = post(person, '/api/account/google', {'credential': token()})
    assert signed.status_code == 200 and signed.get_json()['created'] is True
    assert 'access_token' not in signed.get_data(as_text=True)                  # tokens stay in HttpOnly cookies
    assert person.get('/api/account/session').status_code == 200
    methods = person.get('/api/account/sign-in-methods').get_json()
    assert methods['google'] and methods['password'] is False
    assert post(person, '/api/account/google-unlink', {}).status_code == 400
