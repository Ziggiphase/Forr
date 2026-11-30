import hashlib
import hmac
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Union

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ALGORITHM = "HS256"
SECRET_KEY = settings.SECRET_KEY
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES

# Every token says what it is for, so a token issued for one purpose
# (e.g. an email-verification link) can never be used as another (a login).
TOKEN_TYPE_ACCESS = "access"
TOKEN_TYPE_EMAIL_VERIFY = "email_verify"


def verify_password(plain_password: str, hashed_password: str | None) -> bool:
    # A missing or unrecognised stored hash (e.g. an account made by a script) is a wrong
    # password, not a server error.
    if not hashed_password:
        return False
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except (ValueError, TypeError):  # passlib's UnknownHashError is a ValueError
        return False


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def _encode(subject: str, token_type: str, expires_delta: timedelta) -> str:
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode = {"exp": expire, "sub": subject, "type": token_type}
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str, expected_type: str) -> Optional[str]:
    """Return the token's subject if it is valid, unexpired and of the expected type, else None."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
    if payload.get("type") != expected_type:
        return None
    return payload.get("sub")


def create_access_token(subject: Union[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    return _encode(
        str(subject),
        TOKEN_TYPE_ACCESS,
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_email_verification_token(user_id: uuid.UUID) -> str:
    return _encode(
        str(user_id),
        TOKEN_TYPE_EMAIL_VERIFY,
        timedelta(hours=settings.EMAIL_VERIFY_EXPIRE_HOURS),
    )


def decode_email_verification_token(token: str) -> Optional[uuid.UUID]:
    subject = decode_token(token, TOKEN_TYPE_EMAIL_VERIFY)
    if subject is None:
        return None
    try:
        return uuid.UUID(subject)
    except ValueError:
        return None


# Password reset links last 1 hour and work only once: the token carries a fingerprint
# of the current password hash, so it stops working as soon as the password changes.
TOKEN_TYPE_PASSWORD_RESET = "password_reset"
PASSWORD_RESET_EXPIRE_MINUTES = 60


def _password_fingerprint(password_hash: str) -> str:
    return hashlib.sha256(password_hash.encode()).hexdigest()[:16]


def create_password_reset_token(user_id: uuid.UUID, password_hash: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=PASSWORD_RESET_EXPIRE_MINUTES)
    claims = {
        "exp": expire,
        "sub": str(user_id),
        "type": TOKEN_TYPE_PASSWORD_RESET,
        "pwd": _password_fingerprint(password_hash),
    }
    return jwt.encode(claims, SECRET_KEY, algorithm=ALGORITHM)


def read_password_reset_token(token: str) -> Optional[tuple[uuid.UUID, str]]:
    """Return (user id, password fingerprint) for a valid reset token, else None."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != TOKEN_TYPE_PASSWORD_RESET:
            return None
        return uuid.UUID(payload["sub"]), payload["pwd"]
    except (JWTError, KeyError, ValueError):
        return None


def reset_token_matches(fingerprint: str, password_hash: str) -> bool:
    return hmac.compare_digest(fingerprint, _password_fingerprint(password_hash))


# --- Sessions in cookies (Site Blueprint, section 8) ---------------------------
# The access token (short-lived) and refresh token (14 days) live in httpOnly cookies, so page
# scripts can't read them. The refresh token carries the password fingerprint: changing or
# resetting the password ends every other session.
TOKEN_TYPE_REFRESH = "refresh"
REFRESH_TOKEN_EXPIRE_DAYS = 14
ACCESS_COOKIE = "forr_session"
REFRESH_COOKIE = "forr_refresh"


def create_refresh_token(user_id: uuid.UUID, password_hash: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    claims = {"exp": expire, "sub": str(user_id), "type": TOKEN_TYPE_REFRESH, "pwd": _password_fingerprint(password_hash or "")}
    return jwt.encode(claims, SECRET_KEY, algorithm=ALGORITHM)


def read_refresh_token(token: str) -> Optional[tuple[uuid.UUID, str]]:
    """Return (user id, password fingerprint) for a valid refresh token, else None."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != TOKEN_TYPE_REFRESH:
            return None
        return uuid.UUID(payload["sub"]), payload["pwd"]
    except (JWTError, KeyError, ValueError):
        return None


def set_session_cookies(response, email: str, user_id: uuid.UUID, password_hash: str) -> str:
    """Put a fresh access + refresh token on the response. Returns the access token."""
    access = create_access_token(email)
    cookie = {"httponly": True, "samesite": "lax", "secure": not settings.DEBUG, "path": "/"}
    response.set_cookie(ACCESS_COOKIE, access, max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60, **cookie)
    response.set_cookie(REFRESH_COOKIE, create_refresh_token(user_id, password_hash), max_age=REFRESH_TOKEN_EXPIRE_DAYS * 86400, **cookie)
    return access


def clear_session_cookies(response) -> None:
    for name in (ACCESS_COOKIE, REFRESH_COOKIE):
        response.delete_cookie(name, path="/", httponly=True, samesite="lax", secure=not settings.DEBUG)
