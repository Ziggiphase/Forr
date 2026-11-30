from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
import uuid
from app.models.base import Base

class Payment(Base):
    __tablename__ = "payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_id = Column(UUID(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True, index=True)
    
    amount = Column(Integer, nullable=False) # in smallest currency unit (e.g. kobo/cents)
    currency = Column(String, nullable=False, default="NGN")
    
    status = Column(String, nullable=False, default="pending") # pending, success, failed
    paystack_reference = Column(String, nullable=False, unique=True, index=True)
    customer_identifier = Column(String, nullable=True, index=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    # Set when Paystack confirms the payment (webhook).
    paid_at = Column(DateTime(timezone=True), nullable=True)
    # [{"product_id", "name", "quantity", "unit_price_kobo"}], priced from the catalogue. Empty for old orders.
    items = Column(JSONB, nullable=True)
    # Public code in the customer's checkout link (/pay/<reference>); empty for orders made before Forr links.
    reference = Column(String, nullable=True, unique=True, index=True)
    customer_email = Column(String, nullable=True)
    # Paystack payment page for the current attempt, reused if the customer reloads checkout.
    checkout_url = Column(String, nullable=True)
