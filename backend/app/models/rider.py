import uuid

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.models.base import Base


class Rider(Base):
    """A delivery rider or driver. Belongs to the account, so every business of the owner can use them.

    Added by the owner on the Riders page, or by the rider through the account's invite link in the
    Forr Riders Telegram bot (services/rider_bot.py), which also sets telegram_chat_id. A rider
    connected to the bot says when they're available for orders.
    """

    __tablename__ = "riders"
    __table_args__ = (
        CheckConstraint("status IN ('offline', 'available')", name="ck_riders_status"),
        UniqueConstraint("owner_id", "telegram_chat_id", name="uq_riders_owner_chat"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    vehicle = Column(String, nullable=True)  # e.g. "Motorbike", "Red Toyota Corolla"
    plate_number = Column(String, nullable=True)
    photo_id = Column(UUID(as_uuid=True), ForeignKey("media.id", ondelete="SET NULL"), nullable=True)
    # The rider's private chat with the Forr Riders bot; empty for riders the owner added by hand.
    telegram_chat_id = Column(String, nullable=True, index=True)
    # Set by the rider in the bot. Being on a delivery is worked out from their orders, not stored.
    status = Column(String, nullable=False, default="offline", server_default="offline")
    status_changed_at = Column(DateTime(timezone=True), nullable=True)
    # Dispatch (services/dispatch.py): whoever has waited longest since their last job is offered
    # the next one; two offers in a row left unanswered set the rider offline.
    last_job_at = Column(DateTime(timezone=True), nullable=True)
    missed_offers = Column(Integer, nullable=False, default=0, server_default="0")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    owner = relationship("User", back_populates="riders")


class RiderSignup(Base):
    """A rider part-way through joining in the bot: which step they're on and what they've said.
    Removed when they finish (a Rider is made) or cancel."""

    __tablename__ = "rider_signups"

    chat_id = Column(String, primary_key=True)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    step = Column(String, nullable=False)
    draft = Column(JSONB, nullable=False, default=dict)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
