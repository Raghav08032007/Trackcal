"""
auth.py — Authentication router: signup, login, token refresh, password reset
"""
import os
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Optional

from flask_app.params import Depends, HTTPException, status
from flask_app.params import OAuth2PasswordRequestForm, Request, bearer_token
import jwt
from jwt import InvalidTokenError as JWTError
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy.orm import Session

from database import get_db
import models
from timeutil import utcnow


# ── Security setup ──────────────────────────────────────────────
SECRET_KEY = os.environ.get("APP_SECRET_KEY", "dev-secret-change-me")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_EXPIRE = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
REFRESH_EXPIRE = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Schemas ─────────────────────────────────────────────────────

class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    display_name: Optional[str] = Field(default=None, max_length=100)
    country_code: Optional[str] = "US"
    language_code: Optional[str] = "en"
    invite_code: Optional[str] = Field(default=None, max_length=40)  # required only while the closed_beta flag is on

    @field_validator("password")
    @classmethod
    def password_bytes(cls, value):
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes")
        return value


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    role: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenData(BaseModel):
    user_id: Optional[str] = None
    token_type: Optional[str] = None
    credential: Optional[str] = None


# ── Helpers ─────────────────────────────────────────────────────

def _hash_password(raw: str) -> str:
    return pwd_context.hash(raw)


def _verify_password(raw: str, hashed: str) -> bool:
    if len(raw.encode("utf-8")) > 72:
        return False
    return pwd_context.verify(raw, hashed)


def _create_token(data: dict, expires_delta: timedelta) -> str:
    payload = {**data, "exp": utcnow() + expires_delta}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def credential_stamp(password: str | None) -> str:
    return hmac.new(SECRET_KEY.encode(), (password or "").encode(), hashlib.sha256).hexdigest()


# Every session carries a stamp of the account's password hash, so changing the password ends other sessions. An account that
# signs in only with Google has no password: its stamp is of the empty string (a token without a stamp is refused in production).
def _create_access_token(user_id: str, password: str | None = None) -> str:
    return _create_token({"sub": user_id, "type": "access", "credential": credential_stamp(password)}, timedelta(minutes=ACCESS_EXPIRE))


def _create_refresh_token(user_id: str, password: str | None = None) -> str:
    return _create_token({"sub": user_id, "type": "refresh", "credential": credential_stamp(password)}, timedelta(days=REFRESH_EXPIRE))


def _decode_token(token: str) -> TokenData:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return TokenData(user_id=payload.get("sub"), token_type=payload.get("type"), credential=payload.get("credential"))
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")


def get_current_user(token: str = Depends(bearer_token), db: Session = Depends(get_db)) -> models.User:
    data = _decode_token(token)
    if data.token_type != "access" or not data.user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
    user = db.query(models.User).filter(
        models.User.id == data.user_id,
        models.User.is_active == True,
        models.User.deleted_at.is_(None),
    ).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    check_credential(data, user)
    return user


def check_credential(data, user):
    if (data.credential is None and os.getenv("APP_ENV") == "production") or (data.credential is not None and not hmac.compare_digest(data.credential, credential_stamp(user.hashed_password))):
        raise HTTPException(401, "Session expired. Please sign in again.")


# Per-IP buckets (KI-04). Generous enough for shared networks; per-account limits still apply.
LOGIN_PER_IP = 30     # attempts per 15 minutes
SIGNUP_PER_IP = 10    # accounts per hour


def production_limit(db, action, subject, limit=5, seconds=60):
    if os.getenv("APP_ENV") == "production":
        from services.abuse_limits import consume
        consume(db, action, subject, limit, seconds)


def get_current_active_user(current_user: models.User = Depends(get_current_user)) -> models.User:
    return current_user


# ── Endpoints ───────────────────────────────────────────────────

def signup_config(db: Session = Depends(get_db)):
    """Public: whether sign-up currently needs an invite code."""
    from services.feature_flags import is_enabled
    from services.google_signin import web_client_id
    return {"invite_required": is_enabled(db, "closed_beta"), "google_client_id": web_client_id()}  # the client ID is public


def signup(req: SignupRequest, request: Request, db: Session = Depends(get_db)):
    """Register a new user."""
    production_limit(db, "signup", req.email.lower(), 3, 3600)
    production_limit(db, "signup-ip", request.client.host or "unknown", SIGNUP_PER_IP, 3600)
    production_limit(db, "signup-global", "all", 100, 3600)
    existing = db.query(models.User).filter(models.User.email == req.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    from services import invites
    invites.redeem(db, req.invite_code, request.client.host or "unknown")  # no-op unless the closed beta is on

    user = models.User(
        email=req.email.lower(),
        hashed_password=_hash_password(req.password),
        role=models.UserRole.user,
    )
    db.add(user)
    db.flush()

    profile = models.UserProfile(
        user_id=user.id,
        display_name=req.display_name or req.email.split("@")[0],
        country_code=req.country_code,
        language_code=req.language_code,
    )
    db.add(profile)

    settings = models.UserSettings(user_id=user.id)
    db.add(settings)

    subscription = models.Subscription(user_id=user.id)
    db.add(subscription)

    db.commit()
    db.refresh(user)

    return LoginResponse(
        access_token=_create_access_token(user.id, user.hashed_password),
        refresh_token=_create_refresh_token(user.id, user.hashed_password),
        user_id=user.id,
        email=user.email,
        role=user.role.value,
    )


def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Login with email + password."""
    production_limit(db, "login-ip", request.client.host or "unknown", LOGIN_PER_IP, 900)  # many accounts, one source
    production_limit(db, "login", form.username.lower())
    user = db.query(models.User).filter(
        models.User.email == form.username.lower(),
        models.User.is_active == True,
    ).first()
    if not user or not user.hashed_password or not _verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return LoginResponse(
        access_token=_create_access_token(user.id, user.hashed_password),
        refresh_token=_create_refresh_token(user.id, user.hashed_password),
        user_id=user.id,
        email=user.email,
        role=user.role.value,
    )


def refresh_token(req: RefreshRequest, db: Session = Depends(get_db)):
    """Issue a new access token using a refresh token."""
    data = _decode_token(req.refresh_token)
    if data.token_type != "refresh":
        raise HTTPException(status_code=401, detail="Not a refresh token")

    user = db.query(models.User).filter(
        models.User.id == data.user_id, models.User.is_active == True
    ).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    check_credential(data, user)

    return LoginResponse(
        access_token=_create_access_token(user.id, user.hashed_password),
        refresh_token=_create_refresh_token(user.id, user.hashed_password),
        user_id=user.id,
        email=user.email,
        role=user.role.value,
    )


def me(current_user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Return authenticated user profile."""
    profile = db.query(models.UserProfile).filter(models.UserProfile.user_id == current_user.id).first()
    return {
        "id": current_user.id,
        "email": current_user.email,
        "role": current_user.role.value,
        "email_verified": current_user.email_verified,
        "is_minor": current_user.is_minor,
        "profile": {
            "display_name": profile.display_name if profile else None,
            "country_code": profile.country_code if profile else "US",
            "language_code": profile.language_code if profile else "en",
            "measurement_system": profile.measurement_system if profile else "metric",
        } if profile else {},
        "created_at": current_user.created_at.isoformat(),
    }


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=200)
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def password_bytes(cls, value):
        return SignupRequest.password_bytes(value)


def change_password(req: PasswordChange, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    if not user.hashed_password or not _verify_password(req.current_password, user.hashed_password):
        raise HTTPException(401, "Current password is incorrect")
    user.hashed_password = _hash_password(req.new_password)
    db.commit()
    return {"status": "Password updated. Sign in again on your devices."}


class RecoveryEmail(BaseModel):
    email: EmailStr


class ActionToken(BaseModel):
    token: str = Field(min_length=40, max_length=200)


class ResetPassword(ActionToken):
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def password_bytes(cls, value):
        return SignupRequest.password_bytes(value)


def issue_action(user, purpose, db):
    from services import account_mail
    try: account_mail.configuration()
    except RuntimeError: raise HTTPException(503, "Email delivery is not configured. Please contact support.")
    raw = secrets.token_urlsafe(48)
    record = models.AccountActionToken(digest=hashlib.sha256(raw.encode()).hexdigest(), user_id=user.id, purpose=purpose, credential=credential_stamp(user.hashed_password), expires_at=utcnow() + (timedelta(minutes=30) if purpose == "reset" else timedelta(hours=24)))
    db.add(record)
    db.flush()
    try: account_mail.deliver(user.email, purpose, raw)
    except Exception:
        db.rollback()
        raise HTTPException(503, "Email could not be delivered. Please try again later.")
    db.commit()


def consume_action(data, purpose, db):
    record = db.query(models.AccountActionToken).filter_by(digest=hashlib.sha256(data.token.encode()).hexdigest(), purpose=purpose).with_for_update().first()
    if not record or record.used_at or record.expires_at < utcnow():
        raise HTTPException(400, "This link is invalid or expired. Request a new one.")
    user = db.query(models.User).filter_by(id=record.user_id, is_active=True).with_for_update().first()
    if not user or user.deleted_at or not hmac.compare_digest(record.credential, credential_stamp(user.hashed_password)):
        raise HTTPException(400, "This link is invalid or expired. Request a new one.")
    record.used_at = utcnow()
    return user


def forgot_password(data: RecoveryEmail, db: Session = Depends(get_db)):
    from services import account_mail
    try: account_mail.configuration()
    except RuntimeError: raise HTTPException(503, "Email delivery is not configured. Please contact support.")
    production_limit(db, "recovery", data.email.lower(), 3, 3600)
    production_limit(db, "recovery-global", "all", 100, 3600)
    user = db.query(models.User).filter_by(email=data.email.lower(), is_active=True).first()
    if user and not user.deleted_at:
        try: issue_action(user, "reset", db)
        except HTTPException as error:
            if error.status_code != 503: raise
            import logging
            logging.getLogger("trackcal").error("recovery_delivery_failed")
    return {"status": "If an active account exists, a recovery link will be sent. Check your inbox and spam folder."}


def reset_password(data: ResetPassword, db: Session = Depends(get_db)):
    user = consume_action(data, "reset", db)
    user.hashed_password = _hash_password(data.new_password)
    db.commit()
    return {"status": "Password reset. Sign in with your new password."}


def request_verification(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    production_limit(db, "verify", str(user.id), 3, 3600)
    if user.email_verified: return {"status": "Email already verified."}
    issue_action(user, "verify", db)
    return {"status": "Verification link sent. Check your inbox and spam folder."}


def verify_email(data: ActionToken, db: Session = Depends(get_db)):
    user = consume_action(data, "verify", db)
    user.email_verified = True
    db.commit()
    return {"status": "Email verified. You can return to your account."}


def consume_ai(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    if os.getenv("APP_ENV") == "production" and not user.email_verified:
        raise HTTPException(403, "Verify your email before using AI estimates.")
    from services.abuse_limits import consume
    from services.billing import ai_daily_limit
    remaining = consume(db, "web-ai", str(user.id), ai_daily_limit(db, user), 86400)  # Premium gets more
    return {"remaining": remaining}



# ── Sign in with Google (Phase 14) ──────────────────────────────

from services.i18n import msg  # noqa: E402

GOOGLE_OFF = msg("Sign in with Google is not set up on this server yet. Use your email and password.")
GOOGLE_NO = msg("Google could not confirm this sign-in. Try again.")
ACCOUNT_CLOSED = msg("This account has been closed.")


class GoogleSignIn(BaseModel):
    credential: str = Field(min_length=20, max_length=4096)       # the ID token from Google's button or One Tap
    invite_code: Optional[str] = Field(default=None, max_length=40)
    country_code: Optional[str] = Field(default=None, max_length=2)
    language_code: Optional[str] = Field(default=None, max_length=8)


class GoogleCredential(BaseModel):
    credential: str = Field(min_length=20, max_length=4096)


def _google(token):
    from services import google_signin
    try: return google_signin.verify(token)
    except google_signin.NotConfigured: raise HTTPException(503, GOOGLE_OFF)
    except google_signin.Rejected: raise HTTPException(401, GOOGLE_NO)


def _identity(db, sub):
    return db.query(models.AuthIdentity).filter_by(provider="google", provider_user_id=sub).first()


def _tokens(user, **extra):
    return {"access_token": _create_access_token(user.id, user.hashed_password), "refresh_token": _create_refresh_token(user.id, user.hashed_password),
            "token_type": "bearer", "user_id": user.id, "email": user.email, "role": user.role.value, **extra}


def google_signin(data: GoogleSignIn, request: Request, db: Session = Depends(get_db)):
    """Sign in with Google: the Google account already linked, else the TrackCal account with the same (Google-verified)
    address, else a new account. A new account has no password; a password can be added later with "Forgot password"."""
    production_limit(db, "google-ip", request.client.host or "unknown", LOGIN_PER_IP, 900)
    google = _google(data.credential)
    identity = _identity(db, google.sub)
    if identity:
        user = db.get(models.User, identity.user_id)
        if not user or not user.is_active or user.deleted_at: raise HTTPException(403, ACCOUNT_CLOSED)
        identity.last_used_at = utcnow(); identity.email = google.email; db.commit()
        return _tokens(user, created=False, linked=False)
    user = db.query(models.User).filter(models.User.email == google.email).first()
    if user:
        if not user.is_active or user.deleted_at: raise HTTPException(403, ACCOUNT_CLOSED)
        if db.query(models.AuthIdentity).filter_by(user_id=user.id, provider="google").first():
            raise HTTPException(409, msg("This TrackCal account is linked to a different Google account. Sign in with that one, or with your password."))
        if not user.email_verified:
            # Someone could have registered this address without owning it. Google has now proved who owns it, so the unproven
            # password stops working (and every session made with it ends); the owner can set their own with "Forgot password".
            user.hashed_password = None
            user.email_verified = True
        db.add(models.AuthIdentity(user_id=user.id, provider="google", provider_user_id=google.sub, email=google.email, last_used_at=utcnow()))
        db.commit()
        return _tokens(user, created=False, linked=True)
    production_limit(db, "signup-ip", request.client.host or "unknown", SIGNUP_PER_IP, 3600)
    production_limit(db, "signup-global", "all", 100, 3600)
    from services import invites
    invites.redeem(db, data.invite_code, request.client.host or "unknown")  # no-op unless the closed beta is on
    user = models.User(email=google.email, hashed_password=None, email_verified=True, role=models.UserRole.user)
    db.add(user); db.flush()
    language = (data.language_code or (google.locale or "en").split("-")[0])[:8]
    db.add(models.UserProfile(user_id=user.id, display_name=google.name or google.email.split("@")[0], country_code=(data.country_code or "US").upper()[:2], language_code=language))
    db.add(models.UserSettings(user_id=user.id)); db.add(models.Subscription(user_id=user.id))
    db.add(models.AuthIdentity(user_id=user.id, provider="google", provider_user_id=google.sub, email=google.email, last_used_at=utcnow()))
    db.commit(); db.refresh(user)
    return _tokens(user, created=True, linked=False)


def sign_in_methods(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """How this account can sign in: a password, Google, or both."""
    from services.google_signin import web_client_id
    google = db.query(models.AuthIdentity).filter_by(user_id=user.id, provider="google").first()
    stamp = lambda at: at.isoformat() + "Z" if at else None
    return {"password": bool(user.hashed_password), "email": user.email, "google_client_id": web_client_id(),
            "google": {"email": google.email, "linked_at": stamp(google.created_at), "last_used_at": stamp(google.last_used_at)} if google else None}


def google_link(data: GoogleCredential, user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Signed in already: add Google as a way to sign in to this account."""
    from services.abuse_limits import consume
    if user.is_minor: raise HTTPException(403, msg("This part of TrackCal is for adults."))   # child profiles sign in through a parent
    consume(db, "google-link", user.id, 20, 3600)
    google = _google(data.credential)
    if db.query(models.AuthIdentity).filter_by(user_id=user.id, provider="google").first():
        raise HTTPException(409, msg("A Google account is already linked. Unlink it first to use another one."))
    taken = _identity(db, google.sub)
    if taken: raise HTTPException(409, msg("That Google account already signs in to another TrackCal account."))
    db.add(models.AuthIdentity(user_id=user.id, provider="google", provider_user_id=google.sub, email=google.email, last_used_at=utcnow()))
    db.commit()
    return sign_in_methods(user, db)


def google_unlink(user: models.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Stop signing in with Google. Only with a password set, so the account can still be reached."""
    if not user.hashed_password:
        raise HTTPException(400, msg("Set a password first (use Forgot password on the sign-in page), so you can still sign in."))
    db.query(models.AuthIdentity).filter_by(user_id=user.id, provider="google").delete()
    db.commit()
    return sign_in_methods(user, db)
