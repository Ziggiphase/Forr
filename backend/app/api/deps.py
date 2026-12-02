from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.core.security import ACCESS_COOKIE, TOKEN_TYPE_ACCESS, decode_token
from app.database import get_db
from app.models.business import Business
from app.models.conversation import Conversation
from app.models.user import User

# The token comes from the httpOnly session cookie (the web app) or an Authorization header
# (API clients and tests).
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

SUSPENDED_MESSAGE = "Account suspended. Contact support."


async def get_current_user(request: Request, token: str | None = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    token = token or request.cookies.get(ACCESS_COOKIE)
    email = decode_token(token, TOKEN_TYPE_ACCESS) if token else None
    if email is None:
        raise credentials_exception

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalars().first()
    if user is None:
        raise credentials_exception
    if user.status == "suspended":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=SUSPENDED_MESSAGE)
    return user


async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


async def get_current_admin(current_user: User = Depends(get_current_active_user)) -> User:
    # A 404, not 403: the admin area shouldn't reveal that it exists (Site Blueprint, section 8).
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return current_user


async def get_owned_business(
    business_id: UUID, current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_db)
) -> Business:
    """The business named in the URL, if the signed-in user owns it. Every business-scoped route
    depends on this, so a new route can't forget the ownership check (roadmap 13c).
    A 404, not 403, so other people's business ids aren't confirmed to exist."""
    # The subscription is loaded too: billing, overview and the agent all need it, and async
    # sessions can't load it lazily later.
    business = (
        await db.execute(select(Business).options(selectinload(Business.subscription)).where(Business.id == business_id))
    ).scalar_one_or_none()
    if business is None or business.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")
    return business


async def get_owned_conversation(
    conversation_id: UUID, current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_db)
) -> Conversation:
    """The conversation named in the URL, if it belongs to one of the signed-in user's businesses."""
    conversation = await db.get(Conversation, conversation_id)
    business = await db.get(Business, conversation.business_id) if conversation else None
    if business is None or business.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return conversation
