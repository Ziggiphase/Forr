import uuid

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, LargeBinary, String, func
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class Media(Base):
    """A photo, stored in Postgres for now (services/media.py, docs/adr/0003-photos-in-postgres.md).

    kind "product": a catalogue photo; public, so WhatsApp can fetch it and the agent can send it.
    kind "customer": a photo a customer sent in a chat; only the business's owner can open it.
    kind "rider": a rider's photo. Riders belong to the account (owner_id, no business); customers
    see it on the rider card of an order that rider is delivering.
    """

    __tablename__ = "media"
    __table_args__ = (
        CheckConstraint("kind IN ('product', 'customer', 'rider')", name="ck_media_kind"),
        CheckConstraint("business_id IS NOT NULL OR owner_id IS NOT NULL", name="ck_media_has_owner"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_id = Column(UUID(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=True, index=True)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    kind = Column(String, nullable=False)
    content_type = Column(String, nullable=False, default="image/jpeg")
    data = Column(LargeBinary, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
