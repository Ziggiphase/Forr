from sqlalchemy import CheckConstraint, Column, String, DateTime, ForeignKey, Integer, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
import uuid
from app.models.base import Base

class Payment(Base):
    __tablename__ = "payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_id = Column(UUID(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True, index=True)
    
    amount = Column(Integer, nullable=False) # in smallest currency unit (e.g. kobo/cents)
    # The items' total, without delivery. amount = items_kobo + delivery_fee_kobo once the customer
    # chooses delivery or pickup at checkout. Empty for orders made before delivery fees.
    items_kobo = Column(Integer, nullable=True)
    # The delivery fee for the area the customer chose (0 for pickup or free delivery). Empty when
    # the business hadn't set delivery fees.
    delivery_fee_kobo = Column(Integer, nullable=True)
    delivery_area = Column(String, nullable=True)
    currency = Column(String, nullable=False, default="NGN")
    
    status = Column(String, nullable=False, default="pending") # pending, success, failed
    paystack_reference = Column(String, nullable=False, unique=True, index=True)
    customer_identifier = Column(String, nullable=True, index=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    # Set when Paystack confirms the payment (webhook).
    paid_at = Column(DateTime(timezone=True), nullable=True)
    # Paystack's fee on this order in kobo, paid by the business (Forr takes no cut). Set when paid;
    # estimated if Paystack didn't report it. The business receives amount - fee_kobo.
    fee_kobo = Column(Integer, nullable=True)
    # [{"product_id", "name", "quantity", "unit_price_kobo"}], priced from the catalogue. Empty for old orders.
    items = Column(JSONB, nullable=True)
    # Public code in the customer's checkout link (/pay/<reference>); empty for orders made before Forr links.
    reference = Column(String, nullable=True, unique=True, index=True)
    customer_email = Column(String, nullable=True)
    # Paystack payment page for the current attempt, reused if the customer reloads checkout.
    checkout_url = Column(String, nullable=True)

    # What the customer gave at checkout (api/pay.py): "delivery" or "pickup", where to deliver, and
    # a phone number for the business and rider. Empty for orders made before checkout asked.
    fulfilment = Column(String, nullable=True)
    delivery_address = Column(String, nullable=True)
    delivery_landmark = Column(String, nullable=True)
    contact_phone = Column(String, nullable=True)
    delivery_note = Column(String, nullable=True)

    # Delivery after payment (services/delivery.py): empty until the owner starts it, then
    # preparing -> with_rider -> received (customer confirmed), or delivered (owner marked it).
    delivery_status = Column(String, nullable=True)
    rider_id = Column(UUID(as_uuid=True), ForeignKey("riders.id", ondelete="SET NULL"), nullable=True, index=True)
    # The rider's details as the customer was told them, kept even if the rider is edited or removed.
    rider = Column(JSONB, nullable=True)
    delivery_updated_at = Column(DateTime(timezone=True), nullable=True)
    # Set when automatic dispatch found no available rider; cleared when one takes the order.
    awaiting_rider_since = Column(DateTime(timezone=True), nullable=True)
    received_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "delivery_status IS NULL OR delivery_status IN ('preparing', 'with_rider', 'delivered', 'received')",
            name="ck_payments_delivery_status",
        ),
        CheckConstraint("fulfilment IS NULL OR fulfilment IN ('delivery', 'pickup')", name="ck_payments_fulfilment"),
    )
