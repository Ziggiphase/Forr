from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.schemas.user import UserRead
from app.core.security import get_password_hash, set_session_cookies, verify_password
from app.api.deps import get_current_active_user
from app.database import get_db
from pydantic import BaseModel, Field
from typing import Optional

router = APIRouter()

class UserUpdate(BaseModel):
    name: Optional[str] = None
    nin: Optional[str] = None
    nationality: Optional[str] = None
    state: Optional[str] = None
    address: Optional[str] = None
    phone_number: Optional[str] = None

@router.get("/me", response_model=UserRead)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    return current_user

class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)


@router.post("/me/password")
async def change_password(
    body: PasswordChange,
    response: Response,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Change password from Account > Security. Needs the current password."""
    if not verify_password(body.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Your current password is wrong.")
    if body.current_password == body.new_password:
        raise HTTPException(status_code=400, detail="Choose a password different from your current one.")
    current_user.password_hash = get_password_hash(body.new_password)
    await db.commit()
    # Other sessions end (their refresh tokens carry the old password's fingerprint); this one continues.
    set_session_cookies(response, current_user.email, current_user.id, current_user.password_hash)
    return {"msg": "Password changed"}


@router.put("/me", response_model=UserRead)
async def update_users_me(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    update_data = user_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(current_user, key, value)
    
    await db.commit()
    await db.refresh(current_user)
    return current_user
