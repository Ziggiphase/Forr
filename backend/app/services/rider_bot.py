"""The Forr Riders Telegram bot: one bot for every business's riders (docs/rider-bot.md).

Riders never log in to Forr. They chat with this bot:
- Join: the owner shares their invite link (t.me/<bot>?start=<code>, Riders page). The bot asks
  for name, phone, vehicle, plate and photo, then adds the rider to that owner's account. A rider
  the owner already added by hand (same phone number) is linked instead of added twice.
- Go online / Go offline: whether they want orders. Being on a delivery is worked out from orders.
Every message is fixed text and buttons: no AI.
"""
import hashlib
import hmac
import logging
from datetime import datetime, timezone

import httpx
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.business import Business
from app.models.media import Media
from app.models.notification import Notification
from app.models.payment import Payment
from app.models.rider import Rider, RiderSignup
from app.models.user import User
from app.services.media import MAX_UPLOAD_BYTES, PhotoError, store_photo

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org"

GO_ONLINE = "🟢 Go online"
GO_OFFLINE = "⚪ Go offline"
MY_STATUS = "ℹ️ My status"
SHARE_PHONE = "📱 Share my phone number"
SKIP = "Skip"
VEHICLES = ["Motorbike", "Car", "Bicycle", "Tricycle (Keke)", "Van"]
ON_DELIVERY = ("preparing", "with_rider")


class RiderBotError(Exception):
    pass


def enabled() -> bool:
    return bool(settings.RIDER_BOT_TOKEN)


async def call(method: str, payload: dict | None = None, timeout: float = 10.0) -> dict:
    """One Telegram Bot API call. Raises RiderBotError if Telegram refuses it."""
    if not settings.RIDER_BOT_TOKEN:
        raise RiderBotError("The rider bot isn't set up (RIDER_BOT_TOKEN).")
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            res = await client.post(f"{TELEGRAM_API}/bot{settings.RIDER_BOT_TOKEN}/{method}", json=payload or {})
        data = res.json()
    except (httpx.HTTPError, ValueError) as e:
        raise RiderBotError(f"Telegram {method} failed: {e}") from e
    if not data.get("ok"):
        raise RiderBotError(f"Telegram {method} refused: {str(data.get('description'))[:200]}")
    return data.get("result") or {}


_username: str | None = None


async def bot_username() -> str | None:
    """The bot's @username, for invite links. Asked once, then remembered."""
    global _username
    if _username is None and enabled():
        try:
            _username = (await call("getMe")).get("username")
        except RiderBotError:
            logger.exception("Couldn't read the rider bot's username")
    return _username


def invite_link(username: str, code: str) -> str:
    return f"https://t.me/{username}?start={code}"


def keyboard(*rows: list[str], contact: bool = False) -> dict:
    return {
        "keyboard": [[{"text": t, "request_contact": contact and t == SHARE_PHONE} for t in row] for row in rows],
        "resize_keyboard": True,
    }


MENU = keyboard([GO_ONLINE, GO_OFFLINE], [MY_STATUS])
NO_KEYBOARD = {"remove_keyboard": True}


async def send(chat_id: str, text: str, markup: dict | None = None) -> dict | None:
    """Send a message; returns Telegram's message (with its message_id), or None if it failed."""
    payload = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
    if markup:
        payload["reply_markup"] = markup
    try:
        return await call("sendMessage", payload)
    except RiderBotError:
        # A rider who blocked the bot can't be messaged.
        logger.warning("Couldn't message rider chat %s", chat_id, exc_info=True)
        return None


def buttons(*row: tuple[str, str]) -> dict:
    """One row of buttons under a message: (label, callback data)."""
    return {"inline_keyboard": [[{"text": label, "callback_data": data} for label, data in row]]}


async def edit_message(chat_id: str, message_id: str | None, text: str, markup: dict | None = None) -> None:
    """Change a job message in place (its text and buttons). Old messages that can't be edited are left."""
    if not message_id:
        return
    payload = {"chat_id": chat_id, "message_id": int(message_id), "text": text, "disable_web_page_preview": True}
    payload["reply_markup"] = markup or {"inline_keyboard": []}
    try:
        await call("editMessageText", payload)
    except RiderBotError:
        logger.warning("Couldn't edit message %s in rider chat %s", message_id, chat_id, exc_info=True)


async def answer_button(callback_id: str, text: str = "") -> None:
    """Stop the button's loading spinner, with a short pop-up note."""
    try:
        await call("answerCallbackQuery", {"callback_query_id": callback_id, "text": text})
    except RiderBotError:
        logger.warning("Couldn't answer a button tap", exc_info=True)


async def download_photo(file_id: str) -> bytes:
    info = await call("getFile", {"file_id": file_id})
    path = info.get("file_path")
    if not path or (info.get("file_size") or 0) > MAX_UPLOAD_BYTES:
        raise RiderBotError("Photo missing or too large")
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            res = await client.get(f"{TELEGRAM_API}/file/bot{settings.RIDER_BOT_TOKEN}/{path}")
    except httpx.HTTPError as e:
        raise RiderBotError(f"Photo download failed: {e}") from e
    if res.status_code != 200:
        raise RiderBotError(f"Photo download answered {res.status_code}")
    return res.content


def phone_key(phone: str) -> str:
    """Compare Nigerian numbers however they're written: +234 803…, 234803…, 0803…"""
    digits = "".join(ch for ch in phone if ch.isdigit())
    if digits.startswith("234") and len(digits) == 13:
        digits = "0" + digits[3:]
    return digits


async def shop_names(db: AsyncSession, owner_id) -> str:
    names = (await db.execute(select(Business.name).where(Business.owner_id == owner_id).order_by(Business.created_at))).scalars().all()
    if not names:
        owner = await db.get(User, owner_id)
        return owner.name if owner else "the shop"
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


async def riders_for_chat(db: AsyncSession, chat_id: str) -> list[Rider]:
    return list((await db.execute(select(Rider).where(Rider.telegram_chat_id == chat_id))).scalars().all())


async def on_delivery(db: AsyncSession, rider_ids: list) -> bool:
    if not rider_ids:
        return False
    found = await db.execute(select(Payment.id).where(Payment.rider_id.in_(rider_ids), Payment.delivery_status.in_(ON_DELIVERY)).limit(1))
    return found.first() is not None


# ---- Updates from Telegram -------------------------------------------------------------------

async def handle_update(db: AsyncSession, update: dict) -> None:
    """Answer one Telegram update (a message from a rider, or a tap on a job button)."""
    if update.get("callback_query"):
        from app.services import dispatch  # dispatch uses this module

        return await dispatch.handle_button(db, update["callback_query"])
    message = update.get("message") or {}
    chat = message.get("chat") or {}
    if chat.get("type") != "private" or not chat.get("id"):
        return  # the bot isn't for groups
    chat_id = str(chat["id"])
    text = (message.get("text") or "").strip()

    if text.startswith("/start"):
        code = text[len("/start"):].strip()
        return await start(db, chat_id, code)
    if text == "/cancel":
        await db.execute(delete(RiderSignup).where(RiderSignup.chat_id == chat_id))
        await db.commit()
        return await send(chat_id, "Stopped. Tap the shop's invite link again whenever you're ready.", NO_KEYBOARD)

    signup = await db.get(RiderSignup, chat_id)
    if signup:
        return await signup_step(db, signup, message, text)

    riders = await riders_for_chat(db, chat_id)
    if not riders:
        return await send(chat_id, "Hi! To deliver with Forr, ask the shop you ride for to send you their Forr rider invite link, then tap it.")
    if text == GO_ONLINE:
        return await set_status(db, chat_id, riders, "available")
    if text == GO_OFFLINE:
        return await set_status(db, chat_id, riders, "offline")
    await send(chat_id, await status_text(db, riders), MENU)


async def start(db: AsyncSession, chat_id: str, code: str) -> None:
    owner = (await db.execute(select(User).where(User.rider_invite_code == code))).scalar_one_or_none() if code else None
    riders = await riders_for_chat(db, chat_id)
    if owner is None:
        if riders:
            return await send(chat_id, await status_text(db, riders), MENU)
        text = "That invite link isn't working any more. Ask the shop for a new one." if code else "Hi! To deliver with Forr, ask the shop you ride for to send you their Forr rider invite link, then tap it."
        return await send(chat_id, text)

    shops = await shop_names(db, owner.id)
    if any(r.owner_id == owner.id for r in riders):
        return await send(chat_id, f"You're already a rider for {shops}.", MENU)

    await db.execute(delete(RiderSignup).where(RiderSignup.chat_id == chat_id))
    db.add(RiderSignup(chat_id=chat_id, owner_id=owner.id, step="name", draft={}))
    await db.commit()
    await send(chat_id, f"Hi! You're joining {shops} as a delivery rider. It takes a minute.\n\nWhat's your full name?", NO_KEYBOARD)


async def signup_step(db: AsyncSession, signup: RiderSignup, message: dict, text: str) -> None:
    chat_id, draft = signup.chat_id, dict(signup.draft or {})

    async def next_step(step: str, question: str, markup: dict) -> None:
        signup.step, signup.draft = step, draft
        await db.commit()
        await send(chat_id, question, markup)

    if signup.step == "name":
        if not 2 <= len(text) <= 80:
            return await send(chat_id, "Please type your full name.")
        draft["name"] = " ".join(text.split())
        return await next_step("phone", "What's your phone number? Tap the button to share it, or type it.", keyboard([SHARE_PHONE], contact=True))

    if signup.step == "phone":
        contact = message.get("contact")
        if contact:
            if contact.get("user_id") != (message.get("from") or {}).get("id"):
                return await send(chat_id, "Please share your own number.")
            phone = contact.get("phone_number") or ""
        else:
            phone = text
        digits = "".join(ch for ch in phone if ch.isdigit())
        if not 7 <= len(digits) <= 15 or any(ch not in "0123456789+ -()" for ch in phone):
            return await send(chat_id, "That doesn't look like a phone number. Type it like 0803 000 0000.")
        draft["phone"] = ("+" + digits) if contact and not phone.startswith("+") else phone
        return await next_step("vehicle", "What do you ride?", keyboard(VEHICLES[:2], VEHICLES[2:4], VEHICLES[4:]))

    if signup.step == "vehicle":
        if not 2 <= len(text) <= 60:
            return await send(chat_id, "Tap one of the buttons, or type what you ride.")
        draft["vehicle"] = text
        return await next_step("plate", "What's your plate number? Tap Skip if you don't have one.", keyboard([SKIP]))

    if signup.step == "plate":
        if text != SKIP and not 2 <= len(text) <= 20:
            return await send(chat_id, "Type your plate number, or tap Skip.")
        draft["plate_number"] = None if text == SKIP else text.upper()
        return await next_step(
            "photo",
            "Last step: send a clear photo of your face. Customers see it so they know who's coming. (Tap Skip to add it later.)",
            keyboard([SKIP]),
        )

    if signup.step == "photo":
        photo_id = None
        if message.get("photo"):
            largest = max(message["photo"], key=lambda p: p.get("file_size") or 0)
            try:
                media = store_photo(db, None, "rider", await download_photo(largest["file_id"]), owner_id=signup.owner_id)
                await db.flush()
                photo_id = media.id
            except (RiderBotError, PhotoError):
                logger.warning("Rider photo couldn't be saved", exc_info=True)
                return await send(chat_id, "That photo didn't come through. Please send it again, or tap Skip.")
        elif text != SKIP:
            return await send(chat_id, "Send a photo of your face, or tap Skip.")
        return await finish(db, signup, draft, photo_id)


async def finish(db: AsyncSession, signup: RiderSignup, draft: dict, photo_id) -> None:
    """Add the rider to the owner's account, or connect the one the owner already added by hand."""
    chat_id, owner_id = signup.chat_id, signup.owner_id
    existing = [
        r for r in (await db.execute(select(Rider).where(Rider.owner_id == owner_id, Rider.telegram_chat_id.is_(None)))).scalars().all()
        if phone_key(r.phone) == phone_key(draft["phone"])
    ]
    rider = existing[0] if existing else Rider(owner_id=owner_id)
    old_photo = rider.photo_id if existing and photo_id else None
    rider.name, rider.phone = draft["name"], draft["phone"]
    rider.vehicle, rider.plate_number = draft.get("vehicle"), draft.get("plate_number")
    if photo_id:
        rider.photo_id = photo_id
    rider.telegram_chat_id, rider.status = chat_id, "offline"
    if not existing:
        db.add(rider)
    await db.delete(signup)
    await db.flush()
    if old_photo:
        await db.execute(delete(Media).where(Media.id == old_photo))
    db.add(Notification(
        user_id=owner_id,
        title="A rider joined",
        message=f"{rider.name} joined your riders through your invite link.",
        link="/dashboard/riders",
    ))
    await db.commit()
    shops = await shop_names(db, owner_id)
    photo_note = "" if rider.photo_id else "\n\nYou can send your photo to the shop to add later."
    await send(chat_id, f"✅ You're set up as a rider for {shops}. Tap {GO_ONLINE} when you're ready for orders.{photo_note}", MENU)


async def set_status(db: AsyncSession, chat_id: str, riders: list[Rider], status: str) -> None:
    from app.services import dispatch  # dispatch uses this module

    now = datetime.now(timezone.utc)
    for rider in riders:
        rider.status, rider.status_changed_at = status, now
        rider.missed_offers = 0
    await db.commit()
    shops = await shop_names_for(db, riders)
    if status == "available":
        text = f"🟢 You're online for {shops}. New orders will come to this chat."
        if await on_delivery(db, [r.id for r in riders]):
            text += " You'll get them after your current delivery."
    else:
        text = f"⚪ You're offline. You won't get new orders until you tap {GO_ONLINE}."
    await send(chat_id, text, MENU)
    if status == "offline":
        await dispatch.withdraw(db, riders)  # an offer they hadn't answered goes to someone else
    if status == "available":
        for owner_id in dict.fromkeys(r.owner_id for r in riders):
            await dispatch.offer_waiting(db, owner_id)


async def shop_names_for(db: AsyncSession, riders: list[Rider]) -> str:
    names = [await shop_names(db, owner_id) for owner_id in dict.fromkeys(r.owner_id for r in riders)]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


async def status_text(db: AsyncSession, riders: list[Rider]) -> str:
    shops = await shop_names_for(db, riders)
    if await on_delivery(db, [r.id for r in riders]):
        now = "🟠 You're on a delivery."
    elif any(r.status == "available" for r in riders):
        now = "🟢 You're online."
    else:
        now = "⚪ You're offline."
    return f"{now}\nYou ride for {shops}.\n\nTap {GO_ONLINE} or {GO_OFFLINE} below."


async def tell_removed(rider: Rider, shops: str) -> None:
    """When the owner removes a bot-connected rider."""
    if rider.telegram_chat_id:
        await send(rider.telegram_chat_id, f"{shops} removed you as a rider. You won't get their orders any more.", NO_KEYBOARD)


# ---- Connecting the bot to Forr --------------------------------------------------------------

def webhook_secret() -> str:
    return hmac.new(settings.SECRET_KEY.encode(), b"rider-bot", hashlib.sha256).hexdigest()


async def point_webhook() -> None:
    """At startup with a public address: tell Telegram where to send the bot's messages."""
    base = (settings.PUBLIC_BASE_URL or "").rstrip("/")
    if not enabled() or not base:
        return
    try:
        await call("setWebhook", {"url": f"{base}/api/v1/webhooks/rider-bot", "secret_token": webhook_secret(), "allowed_updates": ["message", "callback_query"]})
        logger.info("Rider bot webhook set")
    except RiderBotError:
        logger.exception("Couldn't set the rider bot's webhook")
