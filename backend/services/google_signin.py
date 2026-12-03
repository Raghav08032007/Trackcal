"""Sign in with Google (Phase 14): checks the ID token Google gives the browser ("Sign in with Google" button or One Tap).

The token is a JWT signed by Google. It is accepted only when its signature matches one of Google's published keys, it was
issued by Google for this app (the audience is our client ID), it has not expired, and Google says the email is verified.
No Google library is needed: Google's keys are fetched over HTTPS, kept for an hour, and fetched again (at most once a
minute) when a token names a key we don't have yet, which is how Google rotates them.

Settings (backend/.env; the client ID is public, it is not a secret):
    GOOGLE_CLIENT_ID    the OAuth client ID from Google Cloud ("Web application"); several may be given, comma-separated
    GOOGLE_CERTS_URL    only for tests: where to read the signing keys (production always uses Google's own address)
"""
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

import httpx
import jwt

GOOGLE_CERTS = 'https://www.googleapis.com/oauth2/v3/certs'
ISSUERS = ('accounts.google.com', 'https://accounts.google.com')
_clients: dict[str, tuple[float, float, dict]] = {}   # url -> (fresh until, fetched at, {kid: key})


class NotConfigured(Exception):
    """No GOOGLE_CLIENT_ID on this server."""


class Rejected(Exception):
    """The token is not a valid Google sign-in for this app."""


@dataclass
class GoogleAccount:
    sub: str                 # Google's id for the account: stable, never reused
    email: str
    name: str
    picture: str | None
    locale: str | None


def client_ids() -> list[str]:
    return [c.strip() for c in os.getenv('GOOGLE_CLIENT_ID', '').split(',') if c.strip()]


def web_client_id() -> str | None:
    ids = client_ids()
    return ids[0] if ids else None


def _certs_url() -> str:
    url = os.getenv('GOOGLE_CERTS_URL') or GOOGLE_CERTS
    if os.getenv('APP_ENV') == 'production' and url != GOOGLE_CERTS: return GOOGLE_CERTS   # never trust other keys in production
    return url


def _fetch(url: str) -> dict:
    if url.startswith('file:'): data = json.loads(Path(url2pathname(urlsplit(url).path)).read_text())   # tests only
    else:
        response = httpx.get(url, timeout=10); response.raise_for_status(); data = response.json()
    return {k['kid']: jwt.PyJWK.from_dict(k).key for k in data.get('keys', []) if k.get('kty') == 'RSA' and k.get('kid')}


def _signing_key(token: str):
    url, now = _certs_url(), time.time()
    kid = jwt.get_unverified_header(token).get('kid')
    fresh, fetched, keys = _clients.get(url, (0, 0, {}))
    if now > fresh or (kid not in keys and now - fetched > 60):
        try: keys = _fetch(url); _clients[url] = (now + 3600, now, keys)
        except (httpx.HTTPError, ValueError, KeyError, OSError) as failure:
            if not keys: raise Rejected('signing keys unavailable') from failure
    if kid not in keys: raise Rejected('unknown signing key')
    return keys[kid]


def verify(token: str) -> GoogleAccount:
    audience = client_ids()
    if not audience: raise NotConfigured()
    if not isinstance(token, str) or len(token) > 4096 or token.count('.') != 2: raise Rejected('malformed')
    try:
        claims = jwt.decode(token, _signing_key(token), algorithms=['RS256'], audience=audience, issuer=ISSUERS, leeway=30,
                            options={'require': ['exp', 'iat', 'iss', 'aud', 'sub']})
    except jwt.PyJWTError as failure:
        raise Rejected(type(failure).__name__) from failure
    email = (claims.get('email') or '').strip().lower()
    if not email or claims.get('email_verified') not in (True, 'true'): raise Rejected('email not verified by Google')
    return GoogleAccount(sub=str(claims['sub']), email=email, name=(claims.get('name') or claims.get('given_name') or '').strip()[:100],
                         picture=claims.get('picture'), locale=claims.get('locale'))
