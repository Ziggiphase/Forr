import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class InboundEvent(Base):
    """One message a channel delivered, queued for the worker (docs/adr/0001-postgres-job-queue.md)."""

    __tablename__ = "inbound_events"
    __table_args__ = (
        # A channel delivering the same message twice (retries) must not be handled twice.
        UniqueConstraint("business_id", "channel", "external_id", name="uq_inbound_event_delivery"),
        Index("ix_inbound_events_status_available", "status", "available_at"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_id = Column(UUID(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False)
    channel = Column(String, nullable=False)  # telegram, whatsapp
    external_id = Column(String, nullable=False)  # Telegram update_id, Twilio MessageSid, Meta message id
    customer_identifier = Column(String, nullable=False)
    customer_name = Column(String, nullable=True)
    content = Column(Text, nullable=False)  # the text, or a photo's caption ("" if none)
    # A photo the customer sent: Telegram's file_id, or Twilio's media URL. Fetched by the worker.
    photo_ref = Column(Text, nullable=True)
    status = Column(String, nullable=False, server_default="pending", default="pending")  # pending, processing, done, failed
    attempts = Column(Integer, nullable=False, server_default="0", default=0)
    last_error = Column(Text, nullable=True)
    available_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    claimed_at = Column(DateTime(timezone=True), nullable=True)
    processed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
