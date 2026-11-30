from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import date
from uuid import UUID
from datetime import datetime

class UserBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    # Older accounts may hold these; sign-up no longer asks for them (Site Blueprint, Data sheet).
    nin: Optional[str] = None
    dob: Optional[date] = None
    nationality: Optional[str] = None
    gender: Optional[str] = None
    state: Optional[str] = None
    address: Optional[str] = None
    phone_number: Optional[str] = None

class UserCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)

class EmailRequest(BaseModel):
    email: EmailStr

class PasswordReset(BaseModel):
    token: str
    password: str = Field(..., min_length=8)

class UserRead(UserBase):
    id: UUID
    role: str = "owner"
    status: str = "active"
    is_active: bool
    is_email_verified: bool
    total_tokens_used: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None
