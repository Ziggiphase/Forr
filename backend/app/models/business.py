from sqlalchemy import Boolean, Column, String, DateTime, func, ForeignKey, text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
import uuid
from app.models.base import Base
from app.core.plans import conversation_limit_for

class Business(Base):
    __tablename__ = "businesses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    business_type = Column(String, nullable=False)
    description = Column(String, nullable=True)
    integration_types = Column(JSONB, nullable=False, default=list)
    address = Column(String, nullable=False)
    size = Column(String, nullable=False)
    service_mode = Column(String, nullable=False)
    encrypted_telegram_token = Column(String, nullable=True)
    # @username of the business's own Telegram bot (from getMe when it was connected).
    telegram_bot_username = Column(String, nullable=True)
    encrypted_twilio_sid = Column(String, nullable=True)
    encrypted_twilio_auth_token = Column(String, nullable=True)
    twilio_phone_number = Column(String, nullable=True)

    paystack_subaccount_code = Column(String, nullable=True)
    bank_account_number = Column(String, nullable=True)
    bank_code = Column(String, nullable=True)
    bank_name = Column(String, nullable=True)
    bank_account_name = Column(String, nullable=True)

    # Delivery fees by area (services/delivery_pricing.py):
    # {"zones": [{"id", "name", "fee_kobo"}], "elsewhere_kobo": int|None, "free_over_kobo": int|None}.
    # Empty means no fees are set, so checkout adds none.
    delivery_pricing = Column(JSONB, nullable=True)

    agent_knowledge = Column(JSONB, nullable=False, default=dict)
    agent_tone = Column(String, nullable=True)
    # Business-wide Agent Mode switch: when False, every message goes to the owner.
    agent_enabled = Column(Boolean, nullable=False, default=True, server_default=text("true"))
    # When the owner was last told the conversation limit was reached (once per billing period).
    limit_notified_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    owner = relationship("User", back_populates="businesses")
    products = relationship("Product", back_populates="business", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="business", cascade="all, delete-orphan")
    subscription = relationship("Subscription", back_populates="business", uselist=False, cascade="all, delete-orphan")

    @property
    def conversation_limit(self) -> int:
        return conversation_limit_for(self.subscription.plan_tier if self.subscription else None)

    @property
    def is_telegram_connected(self) -> bool:
        return self.encrypted_telegram_token is not None

    @property
    def is_whatsapp_connected(self) -> bool:
        return self.encrypted_twilio_sid is not None and self.encrypted_twilio_auth_token is not None
