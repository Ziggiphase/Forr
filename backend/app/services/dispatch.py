"""Automatic dispatch: paid delivery orders go to available riders in the Forr Riders bot.

1. When a delivery order is paid (and the owner has "Assign automatically" on), the available
   rider who has waited longest since their last job is offered it, with Accept / Decline.
2. No answer in OFFER_SECONDS, or Decline: the next available rider is offered it. A rider who
   leaves two offers in a row unanswered is set offline.
3. Accept: the rider gets the order (the customer gets the rider card), then taps Picked up and
   Delivered, and the customer is messaged at each step (services/delivery.py).
4. Nobody available: the order waits, the owner is told once, and it's offered as soon as a
   rider goes online or finishes a job. The owner can always assign it by hand instead.
A rider is offered one job at a time and nothing while on a delivery.
"""
import logging
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.business import Business
from app.models.conversation import Conversation
from app.models.delivery_offer import DeliveryOffer
from app.models.notification import Notification
from app.models.payment import Payment
from app.models.rider import Rider
from app.models.user import User
from app.services import rider_bot
from app.services.delivery import D, DeliveryError, change_delivery
from app.services.checkout import format_naira
from app.services.orders import order_code

logger = logging.getLogger(__name__)

OFFER_SECONDS = 180
MAX_MISSED = 2
# Orders paid longer ago than this aren't offered automatically any more; the owner handles them.
WAIT_LIMIT = timedelta(days=2)


def needs_rider(payment: Payment) -> bool:
    return (
        payment.status == "success"
        and payment.fulfilment == "delivery"
        and payment.delivery_status is None
        and payment.rider is None
    )


def maps_link(payment: Payment) -> str:
    where = ", ".join(x for x in (payment.delivery_address, payment.delivery_landmark) if x)
    return f"https://www.google.com/maps/search/?api=1&query={quote(where)}"


def job_text(payment: Payment, business: Business, accepted: bool = False, customer_name: str | None = None) -> str:
    """The job as the rider sees it. The customer's phone number only appears once they accept."""
    items = ", ".join(f"{i.get('quantity', 1)} × {i.get('name') or 'item'}" for i in payment.items or []) or format_naira(payment.amount)
    lines = [
        f"📦 {'Your delivery' if accepted else 'New delivery'} for {business.name} · order {order_code(payment)}",
        f"Pick up: {business.address}",
        f"Deliver to: {payment.delivery_address}",
    ]
    if payment.delivery_landmark:
        lines.append(f"Landmark: {payment.delivery_landmark}")
    lines.append(f"Map: {maps_link(payment)}")
    lines.append(f"Items: {items}")
    if payment.delivery_note:
        lines.append(f"Note: {payment.delivery_note}")
    if accepted:
        lines.append(f"Customer: {customer_name or 'Customer'} · {payment.contact_phone or 'no phone given'}")
    else:
        lines.append(f"\nAccept within {OFFER_SECONDS // 60} minutes, or it goes to another rider.")
    return "\n".join(lines)


async def busy_chats(db: AsyncSession) -> set[str]:
    """Riders (by Telegram chat, as one person can ride for several accounts) who are on a delivery
    or already have an offer waiting, for any shop."""
    delivering = select(Rider.telegram_chat_id).join(Payment, Payment.rider_id == Rider.id).where(Payment.delivery_status.in_(rider_bot.ON_DELIVERY))
    offered = select(Rider.telegram_chat_id).join(DeliveryOffer, DeliveryOffer.rider_id == Rider.id).where(DeliveryOffer.status == "pending")
    return {c for c in (await db.execute(delivering.union(offered))).scalars() if c}


async def offer_next(db: AsyncSession, payment: Payment) -> DeliveryOffer | None:
    """Offer the order to the next available rider. None if it already has an offer, doesn't need
    one, or nobody is available (then the owner is told, once)."""
    business = await db.get(Business, payment.business_id)
    owner = await db.get(User, business.owner_id) if business else None
    if not owner or not owner.auto_dispatch or not rider_bot.enabled() or not needs_rider(payment):
        return None
    if (await db.execute(select(DeliveryOffer.id).where(DeliveryOffer.payment_id == payment.id, DeliveryOffer.status == "pending"))).first():
        return None

    while True:
        tried = set((await db.execute(select(DeliveryOffer.rider_id).where(DeliveryOffer.payment_id == payment.id))).scalars())
        busy = await busy_chats(db)
        query = (
            select(Rider)
            .where(Rider.owner_id == owner.id, Rider.telegram_chat_id.is_not(None), Rider.status == "available")
            .order_by(Rider.last_job_at.asc().nulls_first(), Rider.status_changed_at.asc().nulls_first())
        )
        rider = next((r for r in (await db.execute(query)).scalars() if r.id not in tried and r.telegram_chat_id not in busy), None)
        if rider is None:
            await wait_for_rider(db, payment, business)
            return None

        offer = DeliveryOffer(payment_id=payment.id, rider_id=rider.id, status="pending", expires_at=datetime.now(timezone.utc) + timedelta(seconds=OFFER_SECONDS))
        db.add(offer)
        try:
            await db.commit()
        except IntegrityError:  # another process offered it at the same moment
            await db.rollback()
            return None
        sent = await rider_bot.send(
            rider.telegram_chat_id,
            job_text(payment, business),
            rider_bot.buttons(("✅ Accept", f"acc:{offer.id}"), ("❌ Decline", f"dec:{offer.id}")),
        )
        if sent:
            offer.telegram_message_id = str(sent.get("message_id") or "") or None
            await db.commit()
            return offer
        offer.status = "expired"  # the rider blocked the bot: try the next one
        await db.commit()


async def wait_for_rider(db: AsyncSession, payment: Payment, business: Business) -> None:
    if payment.awaiting_rider_since is None:
        payment.awaiting_rider_since = datetime.now(timezone.utc)
        db.add(Notification(
            user_id=business.owner_id,
            title="An order is waiting for a rider",
            message=f"No rider is available for order {order_code(payment)}. It goes to the first rider who comes online, or you can assign it yourself.",
            link=f"/dashboard/businesses/{business.id}/orders?reference={order_code(payment)}",
        ))
    await db.commit()


async def offer_waiting(db: AsyncSession, owner_id=None) -> None:
    """Offer every paid delivery order still without a rider (for one owner, or everyone)."""
    since = datetime.now(timezone.utc) - WAIT_LIMIT
    query = (
        select(Payment)
        .join(Business, Business.id == Payment.business_id)
        .where(
            Payment.status == "success",
            Payment.fulfilment == "delivery",
            Payment.delivery_status.is_(None),
            Payment.rider.is_(None),
            Payment.paid_at >= since,
        )
        .order_by(Payment.paid_at)
    )
    if owner_id is not None:
        query = query.where(Business.owner_id == owner_id)
    for payment in (await db.execute(query)).scalars().all():
        await offer_next(db, payment)


async def _claim(db: AsyncSession, offer_id, new_status: str) -> DeliveryOffer | None:
    """Move a pending offer on, once: a tap and the expiry check can arrive together."""
    claimed = (
        await db.execute(
            update(DeliveryOffer)
            .where(DeliveryOffer.id == offer_id, DeliveryOffer.status == "pending")
            .values(status=new_status, responded_at=datetime.now(timezone.utc))
            .returning(DeliveryOffer.id)
        )
    ).scalar_one_or_none()
    await db.commit()
    if claimed is None:
        return None
    offer = await db.get(DeliveryOffer, claimed)
    await db.refresh(offer)
    return offer


async def expire_offers(db: AsyncSession) -> None:
    """Offers nobody answered in time go to the next rider (the worker runs this)."""
    due = (
        await db.execute(select(DeliveryOffer.id).where(DeliveryOffer.status == "pending", DeliveryOffer.expires_at < datetime.now(timezone.utc)))
    ).scalars().all()
    for offer_id in due:
        offer = await _claim(db, offer_id, "expired")
        if offer is None:
            continue
        rider = await db.get(Rider, offer.rider_id)
        payment = await db.get(Payment, offer.payment_id)
        if rider:
            await rider_bot.edit_message(rider.telegram_chat_id, offer.telegram_message_id, "⌛ This job went to another rider because it wasn't accepted in time.")
            rider.missed_offers = (rider.missed_offers or 0) + 1
            if rider.missed_offers >= MAX_MISSED:
                for same in await rider_bot.riders_for_chat(db, rider.telegram_chat_id):
                    same.status, same.status_changed_at, same.missed_offers = "offline", datetime.now(timezone.utc), 0
                await db.commit()
                await rider_bot.send(
                    rider.telegram_chat_id,
                    f"⚪ You've been set offline because {MAX_MISSED} jobs in a row weren't answered. Tap {rider_bot.GO_ONLINE} when you're ready.",
                    rider_bot.MENU,
                )
            await db.commit()
        if payment:
            await offer_next(db, payment)


async def withdraw(db: AsyncSession, riders: list[Rider]) -> None:
    """A rider went offline: their waiting offers go to someone else."""
    ids = [r.id for r in riders]
    pending = (await db.execute(select(DeliveryOffer.id).where(DeliveryOffer.rider_id.in_(ids), DeliveryOffer.status == "pending"))).scalars().all()
    for offer_id in pending:
        offer = await _claim(db, offer_id, "declined")
        if offer is None:
            continue
        rider = next(r for r in riders if r.id == offer.rider_id)
        await rider_bot.edit_message(rider.telegram_chat_id, offer.telegram_message_id, "You went offline, so this job went to another rider.")
        payment = await db.get(Payment, offer.payment_id)
        if payment:
            await offer_next(db, payment)


async def cancel_offers(db: AsyncSession, payment: Payment) -> None:
    """The owner assigned the order by hand: withdraw any offer still waiting."""
    pending = (await db.execute(select(DeliveryOffer.id).where(DeliveryOffer.payment_id == payment.id, DeliveryOffer.status == "pending"))).scalars().all()
    for offer_id in pending:
        offer = await _claim(db, offer_id, "cancelled")
        rider = await db.get(Rider, offer.rider_id) if offer else None
        if rider:
            await rider_bot.edit_message(rider.telegram_chat_id, offer.telegram_message_id, "This job was given to another rider by the shop.")
    payment.awaiting_rider_since = None


# ---- Buttons in the rider's chat ------------------------------------------------------------

async def handle_button(db: AsyncSession, callback: dict) -> None:
    callback_id = callback.get("id") or ""
    chat_id = str(((callback.get("message") or {}).get("chat") or {}).get("id") or "")
    kind, _, offer_id = (callback.get("data") or "").partition(":")
    try:
        offer = await db.get(DeliveryOffer, uuid.UUID(offer_id))
    except ValueError:
        offer = None
    rider = await db.get(Rider, offer.rider_id) if offer else None
    if not offer or not rider or rider.telegram_chat_id != chat_id:
        return await rider_bot.answer_button(callback_id, "This job isn't available.")
    payment = await db.get(Payment, offer.payment_id)
    business = await db.get(Business, payment.business_id) if payment else None
    if not payment or not business:
        return await rider_bot.answer_button(callback_id, "This order no longer exists.")

    if kind == "acc":
        return await accept(db, callback_id, offer, rider, payment, business)
    if kind == "dec":
        if await _claim(db, offer.id, "declined") is None:
            return await rider_bot.answer_button(callback_id, "This offer has already closed.")
        await rider_bot.edit_message(chat_id, offer.telegram_message_id, "You declined this job.")
        await rider_bot.answer_button(callback_id, "Declined")
        return await offer_next(db, payment)
    if offer.status != "accepted" or payment.rider_id != rider.id:
        return await rider_bot.answer_button(callback_id, "This job isn't yours any more.")
    if kind == "pick" and payment.delivery_status == D.PREPARING:
        await change_delivery(db, payment, D.WITH_RIDER)
        await rider_bot.edit_message(
            chat_id, offer.telegram_message_id, job_text(payment, business, True, await customer_name(db, payment)) + "\n\n🛵 Picked up. The customer has been told you're on the way.",
            rider_bot.buttons(("✅ Delivered", f"done:{offer.id}")),
        )
        return await rider_bot.answer_button(callback_id, "The customer has been told you're on the way.")
    if kind == "done" and payment.delivery_status == D.WITH_RIDER:
        await change_delivery(db, payment, D.DELIVERED)
        rider.last_job_at = datetime.now(timezone.utc)
        await db.commit()
        await rider_bot.edit_message(chat_id, offer.telegram_message_id, f"✅ Delivered order {order_code(payment)} for {business.name}. Thank you!")
        await rider_bot.answer_button(callback_id, "Thank you!")
        return await offer_waiting(db, rider.owner_id)
    await rider_bot.answer_button(callback_id, "Already done.")


async def accept(db: AsyncSession, callback_id: str, offer: DeliveryOffer, rider: Rider, payment: Payment, business: Business) -> None:
    if await _claim(db, offer.id, "accepted") is None:
        await rider_bot.answer_button(callback_id, "Sorry, this offer has closed.")
        return
    await db.refresh(payment)
    if not needs_rider(payment):
        offer.status = "cancelled"
        await db.commit()
        await rider_bot.edit_message(rider.telegram_chat_id, offer.telegram_message_id, "This order was given to another rider by the shop.")
        await rider_bot.answer_button(callback_id, "Already taken.")
        return
    now = datetime.now(timezone.utc)
    rider.last_job_at, rider.missed_offers = now, 0
    payment.awaiting_rider_since = None
    try:
        await change_delivery(db, payment, D.PREPARING, rider)  # the customer gets the rider card
    except DeliveryError:
        logger.exception("Couldn't assign order %s to its rider", payment.id)
        await rider_bot.answer_button(callback_id, "Something went wrong. Please ask the shop.")
        return
    await rider_bot.edit_message(
        rider.telegram_chat_id,
        offer.telegram_message_id,
        job_text(payment, business, True, await customer_name(db, payment)) + "\n\nGo to the pickup address. Tap Picked up when you have the order.",
        rider_bot.buttons(("🛵 Picked up", f"pick:{offer.id}")),
    )
    await rider_bot.answer_button(callback_id, "Job accepted")


async def customer_name(db: AsyncSession, payment: Payment) -> str | None:
    conversation = await db.get(Conversation, payment.conversation_id) if payment.conversation_id else None
    return conversation.customer_name if conversation else None
