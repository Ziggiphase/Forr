"""Delivery after payment: the owner hands the order to a rider, the customer confirms they got it.

  paid -> preparing (rider assigned; the customer gets a link to the rider card)
       -> with_rider (handed over; the customer gets a link to confirm when it arrives)
       -> received (the customer tapped "I've received my order": the order is complete)
  The owner can also mark it delivered when the customer never confirms; it then shows as
  "Delivered, not confirmed by customer", and the customer can still confirm afterwards.
  A pickup order (chosen at checkout) skips the rider: paid -> received when the owner marks it collected.

Every change goes through change_delivery(); the database also refuses unknown values
(check constraint ck_payments_delivery_status).
"""
from datetime import datetime, timezone
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.business import Business
from app.models.notification import Notification
from app.models.payment import Payment
from app.models.rider import Rider
from app.services.orders import message_customer, order_code, order_page_link, rider_card_link


class Delivery(StrEnum):
    PREPARING = "preparing"
    WITH_RIDER = "with_rider"
    DELIVERED = "delivered"  # marked by the owner, not confirmed by the customer
    RECEIVED = "received"  # confirmed by the customer: the order is complete


D = Delivery
NOT_STARTED = None

# Where an order can go from each step. Picking a different rider keeps the step.
ALLOWED: dict[Delivery | None, frozenset[Delivery]] = {
    NOT_STARTED: frozenset({D.PREPARING, D.WITH_RIDER}),
    D.PREPARING: frozenset({D.PREPARING, D.WITH_RIDER}),
    D.WITH_RIDER: frozenset({D.WITH_RIDER, D.DELIVERED, D.RECEIVED}),
    D.DELIVERED: frozenset({D.RECEIVED}),
    D.RECEIVED: frozenset(),
}
OWNER_STEPS = frozenset({D.PREPARING, D.WITH_RIDER, D.DELIVERED})
NEEDS_RIDER = frozenset({D.PREPARING, D.WITH_RIDER})


class DeliveryError(ValueError):
    pass


def collecting(payment: Payment, new: str) -> bool:
    """The owner marking a pickup order collected: straight to complete, no rider."""
    return payment.fulfilment == "pickup" and new == D.RECEIVED and payment.delivery_status is None


def can_move(current: str | None, new: str) -> bool:
    try:
        cur = D(current) if current else NOT_STARTED
        return D(new) in ALLOWED[cur]
    except ValueError:
        return False


def rider_details(rider: Rider) -> dict:
    return {"name": rider.name, "phone": rider.phone, "vehicle": rider.vehicle, "plate_number": rider.plate_number}


def describe_rider(details: dict) -> str:
    """'Tunde (0803 000 0000), Motorbike, plate LAG-123-XY'"""
    text = f"{details['name']} ({details['phone']})"
    extra = ", ".join(x for x in (details.get("vehicle"), f"plate {details['plate_number']}" if details.get("plate_number") else None) if x)
    return f"{text}, {extra}" if extra else text


# The rider card is open while the order is on its way; after the customer confirms, it closes.
CARD_OPEN = frozenset({D.PREPARING, D.WITH_RIDER, D.DELIVERED})


def customer_message(payment: Payment, step: Delivery) -> str:
    """The chat names the rider and links to the rider card (photo, phone, vehicle), so the
    photo isn't sent in the chat every time. Old orders without a link get the details as text."""
    code = order_code(payment)
    link = order_page_link(payment)
    card = rider_card_link(payment)
    if not payment.rider:
        rider = "your rider"
    elif card:
        rider = f"{payment.rider['name']} (photo, phone and vehicle: {card})"
    else:
        rider = describe_rider(payment.rider)
    if step == D.PREPARING:
        text = f"Your order {code} is being got ready for delivery. Your rider is {rider}. We'll message you when it's on the way."
    elif step == D.WITH_RIDER:
        text = f"Your order {code} is on its way with {rider}."
        if link:
            text += f" When it arrives, please tap here to confirm you've received it: {link}"
    elif step == D.DELIVERED:
        text = f"Your order {code} has been marked as delivered."
        text += f" If you have it, please confirm here: {link}" if link else ""
        text += " If you haven't received it, reply to this message."
    elif payment.fulfilment == "pickup" and not payment.rider:
        text = f"Thank you for picking up order {code}. It's complete."
    else:
        text = f"Thank you for confirming! Order {code} is complete."
    return text


async def change_delivery(db: AsyncSession, payment: Payment, new: str, rider: Rider | None = None, by_owner: bool = False) -> None:
    """Move an order to the next delivery step, tell the customer in their chat, and save.
    Raises DeliveryError for a move that isn't allowed."""
    if payment.status != "success":
        raise DeliveryError("Only paid orders can be delivered.")
    picked_up = by_owner and collecting(payment, new)
    if not picked_up and not can_move(payment.delivery_status, new):
        raise DeliveryError(f"An order can't go from {payment.delivery_status or 'paid'} to {new}.")
    step = D(new)
    if step in NEEDS_RIDER:
        if rider is None and payment.rider is None:
            raise DeliveryError("Choose a rider first.")
        if rider is not None:
            payment.rider_id = rider.id
            payment.rider = rider_details(rider)

    now = datetime.now(timezone.utc)
    payment.delivery_status = step.value
    payment.delivery_updated_at = now
    if step == D.RECEIVED:
        payment.received_at = now
        business = await db.get(Business, payment.business_id)
        if business and not picked_up:  # the owner doesn't need telling what they just did
            db.add(Notification(
                user_id=business.owner_id,
                title="Order received",
                message=f"The customer confirmed they received order {order_code(payment)}. It's complete.",
                link=f"/dashboard/businesses/{business.id}/orders?reference={order_code(payment)}",
            ))
    await db.commit()
    await message_customer(db, payment, customer_message(payment, step))


def delivery_summary(payment: Payment) -> dict:
    """What the Orders page and the customer's order page show about delivery."""
    return {
        "delivery_status": payment.delivery_status,
        "rider": payment.rider,
        "delivery_updated_at": payment.delivery_updated_at.isoformat() if payment.delivery_updated_at else None,
        "received_at": payment.received_at.isoformat() if payment.received_at else None,
    }
