import uuid

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class DeliveryOffer(Base):
    """A delivery job offered to one rider in the Forr Riders bot (services/dispatch.py).

    pending -> accepted (the rider has the order), declined, expired (no answer in time) or
    cancelled (the owner assigned the order themselves). An order has at most one pending offer.
    """

    __tablename__ = "delivery_offers"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'accepted', 'declined', 'expired', 'cancelled')", name="ck_delivery_offers_status"),
        Index("uq_delivery_offers_one_pending", "payment_id", unique=True, postgresql_where=text("status = 'pending'")),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    payment_id = Column(UUID(as_uuid=True), ForeignKey("payments.id", ondelete="CASCADE"), nullable=False, index=True)
    rider_id = Column(UUID(as_uuid=True), ForeignKey("riders.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String, nullable=False, default="pending")
    # The offer's message in the rider's chat, edited as the job moves on.
    telegram_message_id = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    responded_at = Column(DateTime(timezone=True), nullable=True)
