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


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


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
