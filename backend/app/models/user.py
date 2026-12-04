from sqlalchemy import Column, String, Date, Boolean, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
import uuid
from sqlalchemy.orm import relationship
from app.models.base import Base

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    nin = Column(String, nullable=True) # Stored unverified for now
    dob = Column(Date, nullable=True)  # no longer asked at sign-up
    nationality = Column(String, nullable=True)  # no longer asked at sign-up
    gender = Column(String, nullable=True)  # no longer asked at sign-up
    state = Column(String, nullable=True)  # no longer asked at sign-up
    address = Column(String, nullable=True)  # no longer asked at sign-up
    phone_number = Column(String, nullable=True)  # no longer asked at sign-up
    
    is_active = Column(Boolean, default=False, nullable=False)
    is_email_verified = Column(Boolean, default=False, nullable=False)
    # owner (default) or admin; admins are set directly in the database, never from the app.
    role = Column(String, nullable=False, server_default="owner", default="owner")
    # active or suspended; a suspended user can't log in or use the API.
    status = Column(String, nullable=False, server_default="active", default="active")

    # The code in this account's rider invite link (t.me/<rider bot>?start=<code>). Made when the
    # owner first opens it; replacing it stops the old link working.
    rider_invite_code = Column(String, nullable=True, unique=True)
    # Offer paid delivery orders to available riders automatically (services/dispatch.py).
    auto_dispatch = Column(Boolean, nullable=False, default=True, server_default="true")

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    businesses = relationship("Business", back_populates="owner", cascade="all, delete-orphan", lazy="selectin")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    riders = relationship("Rider", back_populates="owner", cascade="all, delete-orphan")
