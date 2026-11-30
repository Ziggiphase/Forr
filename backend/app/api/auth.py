from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.email import send_password_reset_email, send_verification_email
from app.api.deps import SUSPENDED_MESSAGE
from app.core.security import (
    REFRESH_COOKIE,
    clear_session_cookies,
    read_refresh_token,
    set_session_cookies,
    create_email_verification_token,
    create_password_reset_token,
    decode_email_verification_token,
    get_password_hash,
    read_password_reset_token,
    reset_token_matches,
    verify_password,
)
from app.database import get_db
from app.models.user import User
from app.schemas.user import EmailRequest, PasswordReset, Token, UserCreate, UserRead

router = APIRouter()

# Answers that must not reveal whether an email address has an account.
_RESEND_REPLY = {"msg": "If that account needs verifying, a new link is on its way."}
_FORGOT_REPLY = {"msg": "If an account exists for that email, a reset link is on its way."}


async def _user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalars().first()


@router.post("/signup", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def signup(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    if await _user_by_email(db, user_in.email):
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = User(
        name=user_in.name.strip(),
        email=user_in.email,
        password_hash=get_password_hash(user_in.password),
        is_active=False,  # becomes active once the email is verified
        is_email_verified=False,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    # Signed, expiring token: the link can't be forged from the user's ID and stops working after 24h.
    await send_verification_email(new_user.email, create_email_verification_token(new_user.id))
    return new_user


@router.get("/verify-email")
async def verify_email(token: str, db: AsyncSession = Depends(get_db)):
    user_id = decode_email_verification_token(token)
    if user_id is None:
        raise HTTPException(status_code=400, detail="This verification link is invalid or has expired.")

    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=400, detail="This verification link is invalid or has expired.")

    if user.is_email_verified:
        return {"msg": "Email already verified"}

    user.is_email_verified = True
    user.is_active = True
    await db.commit()
    return {"msg": "Email verified successfully"}


@router.post("/resend-verification")
async def resend_verification(body: EmailRequest, db: AsyncSession = Depends(get_db)):
    user = await _user_by_email(db, body.email)
    if user and not user.is_email_verified:
        await send_verification_email(user.email, create_email_verification_token(user.id))
    return _RESEND_REPLY


@router.post("/login", response_model=Token)
async def login(response: Response, form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    user = await _user_by_email(db, form_data.username)

    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_email_verified:
        # 403 (not 400) so the log in page can offer to resend the verification email.
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Email not verified. Please check your inbox.")
    if user.status == "suspended":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=SUSPENDED_MESSAGE)

    # The web app uses the httpOnly cookies; the token in the body is for API clients.
    access = set_session_cookies(response, user.email, user.id, user.password_hash)
    return {"access_token": access, "token_type": "bearer"}


@router.post("/refresh")
async def refresh_session(request: Request, db: AsyncSession = Depends(get_db)):
    """Swap a valid refresh cookie for a fresh session. On failure the cookies are cleared,
    so the app sends the person to log in instead of looping."""
    claims = read_refresh_token(request.cookies.get(REFRESH_COOKIE) or "")
    user = await db.get(User, claims[0]) if claims else None
    if not user or not reset_token_matches(claims[1], user.password_hash or "") or user.status == "suspended" or not user.is_active:
        res = JSONResponse({"detail": "Your session has ended. Please log in again."}, status_code=401)
        clear_session_cookies(res)
        return res
    res = JSONResponse({"msg": "Session refreshed"})
    set_session_cookies(res, user.email, user.id, user.password_hash)
    return res


@router.post("/logout")
async def logout():
    res = JSONResponse({"msg": "Logged out"})
    clear_session_cookies(res)
    return res


@router.post("/forgot-password")
async def forgot_password(body: EmailRequest, db: AsyncSession = Depends(get_db)):
    user = await _user_by_email(db, body.email)
    if user:
        await send_password_reset_email(user.email, create_password_reset_token(user.id, user.password_hash))
    return _FORGOT_REPLY


@router.post("/reset-password")
async def reset_password(body: PasswordReset, db: AsyncSession = Depends(get_db)):
    invalid = HTTPException(status_code=400, detail="This reset link is invalid or has expired.")
    claims = read_password_reset_token(body.token)
    if claims is None:
        raise invalid
    user_id, fingerprint = claims
    user = await db.get(User, user_id)
    # The fingerprint no longer matches once the password has changed, so each link works once.
    if not user or not reset_token_matches(fingerprint, user.password_hash):
        raise invalid

    user.password_hash = get_password_hash(body.password)
    # Following an emailed link proves the address works.
    user.is_email_verified = True
    user.is_active = True
    await db.commit()
    return {"msg": "Password changed"}
