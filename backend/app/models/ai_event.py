import uuid

from sqlalchemy import Column, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.models.base import Base


class AiEvent(Base):
    """A measured AI moment (Site Blueprint, AI sheet): test messages, ratings, import corrections."""

    __tablename__ = "ai_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_id = Column(UUID(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    feature = Column(String, nullable=False, index=True)  # agent_test, agent_test_rating, file_import
    rating = Column(String, nullable=True)  # up / down
    details = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
