"""One adapter per messaging channel (roadmap 13b).

Everything channel-specific lives here: turning a delivery into a standard IncomingMessage,
sending a reply, and Telegram's webhook setup. The Inbox, the agent, checkout and the worker
call send_text() and never talk to Telegram or Twilio directly. Meta's WhatsApp Cloud API
(roadmap 13i) will be one more adapter here.
"""
import hashlib
import hmac
import logging
from dataclasses import dataclass

import httpx

from app.config import settings
from app.core.encryption import decrypt_token
from app.models.business import Business

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org"


@dataclass
class IncomingMessage:
    channel: str
    external_id: str  # unique per delivery, for duplicate protection
    customer_identifier: str
    customer_name: str | None
    content: str  # the text, or a photo's caption ("" if none)
    photo_ref: str | None = None  # a photo the customer sent: Telegram file_id or Twilio media URL


class ChannelError(Exception):
    """The channel refused or couldn't take a message."""


class ChannelNotReady(ChannelError):
    """The channel isn't set up for this business (the owner can fix it in Channels)."""


# ---- Telegram ------------------------------------------------------------------------------

def parse_telegram_update(update: dict) -> IncomingMessage | None:
    """A Telegram update -> IncomingMessage. Returns None for updates that aren't a text or a photo."""
    msg = update.get("message") or {}
    chat_id = (msg.get("chat") or {}).get("id")
    sizes = msg.get("photo") or []
    # Telegram sends each photo in several sizes, smallest first; the largest is last.
    photo_ref = sizes[-1].get("file_id") if sizes and isinstance(sizes[-1], dict) else None
    text = msg.get("text") or (msg.get("caption") or "" if photo_ref else None)
    if text is None or (not text and not photo_ref) or chat_id is None or "update_id" not in update:
        return None
    sender = msg.get("from") or {}
    name = " ".join(p for p in (sender.get("first_name"), sender.get("last_name")) if p) or None
    return IncomingMessage("telegram", str(update["update_id"]), str(chat_id), name, text, photo_ref)


def telegram_secret(business_id) -> str:
    """Per-business secret Telegram echoes back in X-Telegram-Bot-Api-Secret-Token, so only Telegram
    (which we told the secret) can post to a business's webhook. Derived, so nothing is stored."""
    return hmac.new(settings.SECRET_KEY.encode(), f"telegram:{business_id}".encode(), hashlib.sha256).hexdigest()


def telegram_webhook_url(business_id) -> str | None:
    base = (settings.PUBLIC_BASE_URL or "").rstrip("/")
    return f"{base}/api/v1/webhooks/telegram/{business_id}" if base else None


async def telegram_get_me(token: str) -> dict | None:
    """The bot's details if the token is valid, else None."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            res = await client.get(f"{TELEGRAM_API}/bot{token}/getMe")
        data = res.json()
        return data.get("result") if res.status_code == 200 and data.get("ok") else None
    except (httpx.HTTPError, ValueError):
        return None


async def telegram_point_webhook(token: str, business_id) -> str:
    """Tell Telegram where to deliver this bot's messages. With a public address Forr uses a webhook;
    without one (local development) it removes any webhook so the poller can read the updates.
    Returns "webhook" or "polling"."""
    url = telegram_webhook_url(business_id)
    async with httpx.AsyncClient(timeout=8.0) as client:
        if url:
            res = await client.post(
                f"{TELEGRAM_API}/bot{token}/setWebhook",
                json={"url": url, "secret_token": telegram_secret(business_id), "allowed_updates": ["message"]},
            )
            if res.status_code != 200 or not res.json().get("ok"):
                raise ChannelError(f"Telegram didn't accept the webhook: {res.text[:200]}")
            return "webhook"
        await client.post(f"{TELEGRAM_API}/bot{token}/deleteWebhook")
        return "polling"


async def telegram_remove_webhook(token: str) -> None:
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            await client.post(f"{TELEGRAM_API}/bot{token}/deleteWebhook")
    except httpx.HTTPError:
        logger.warning("Couldn't remove a Telegram webhook while disconnecting")


async def send_telegram_message(token: str, chat_id: str, text: str) -> httpx.Response:
    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.post(f"{TELEGRAM_API}/bot{token}/sendMessage", json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"})
        if res.status_code != 200:
            # Markdown the AI wrote can be invalid for Telegram; send it as plain text instead of losing it.
            res = await client.post(f"{TELEGRAM_API}/bot{token}/sendMessage", json={"chat_id": chat_id, "text": text})
    return res


# ---- WhatsApp through Twilio (until Meta's Cloud API replaces it: roadmap 13i) ----------------

def parse_twilio_form(form: dict) -> IncomingMessage | None:
    body = form.get("Body") or ""
    sender = form.get("From")
    photo_ref = None
    if str(form.get("MediaContentType0") or "").startswith("image/"):
        photo_ref = form.get("MediaUrl0") or None
    if (not body and not photo_ref) or not sender:
        return None
    # MessageSid is unique per message; fall back to sender + text only for malformed requests.
    external_id = form.get("MessageSid") or f"{sender}:{hashlib.sha1((body + (photo_ref or '')).encode()).hexdigest()}"
    return IncomingMessage("whatsapp", external_id, sender, form.get("ProfileName") or None, body, photo_ref)


async def send_whatsapp_message(sid: str, auth_token: str, from_number: str, to_number: str, text: str) -> httpx.Response:
    async with httpx.AsyncClient(timeout=10.0) as client:
        return await client.post(
            f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
            data={"From": from_number, "To": to_number, "Body": text},
            auth=(sid, auth_token),
        )


# ---- One way to reply, whatever the channel -------------------------------------------------

CHANNEL_NAMES = {"telegram": "Telegram", "whatsapp": "WhatsApp"}


async def send_text(business: Business, channel: str, to: str, text: str) -> None:
    """Send a message to a customer on the channel the conversation is on.
    Raises ChannelError if the channel isn't set up or doesn't accept the message."""
    name = CHANNEL_NAMES.get(channel, channel)
    try:
        if channel == "telegram":
            if not business.is_telegram_connected:
                raise ChannelNotReady("Telegram isn't connected for this business. Connect it in Channels.")
            res = await send_telegram_message(decrypt_token(business.encrypted_telegram_token), to, text)
        elif channel == "whatsapp":
            if not business.is_whatsapp_connected:
                raise ChannelNotReady("WhatsApp isn't connected for this business. Connect it in Channels.")
            if not business.twilio_phone_number:
                raise ChannelNotReady("Your Twilio WhatsApp number isn't set. Add it in Channels.")
            res = await send_whatsapp_message(
                decrypt_token(business.encrypted_twilio_sid),
                decrypt_token(business.encrypted_twilio_auth_token),
                business.twilio_phone_number,
                to,
                text,
            )
        else:
            raise ChannelNotReady("Unsupported channel")
    except httpx.HTTPError as e:
        raise ChannelError(f"Couldn't reach {name}. The message was not sent.") from e
    if res.status_code not in (200, 201):
        reason = refusal_reason(res)
        logger.error(f"{name} refused a message: {res.status_code} {res.text[:300]}")
        raise ChannelError(f"{name} didn't accept the message, so it was not sent ({reason}).")


def media_url(media_id) -> str | None:
    """Where a channel can fetch a product photo from (WhatsApp sends photos by URL)."""
    base = (settings.PUBLIC_BASE_URL or "").rstrip("/")
    return f"{base}/api/v1/media/{media_id}" if base else None


async def send_photo(business: Business, channel: str, to: str, photo: bytes, media_id, caption: str = "") -> None:
    """Send one photo, with an optional caption. Raises ChannelError like send_text."""
    name = CHANNEL_NAMES.get(channel, channel)
    try:
        if channel == "telegram":
            if not business.is_telegram_connected:
                raise ChannelNotReady("Telegram isn't connected for this business. Connect it in Channels.")
            token = decrypt_token(business.encrypted_telegram_token)
            # Uploaded directly, so it works without a public address too (local development).
            async with httpx.AsyncClient(timeout=20.0) as client:
                res = await client.post(
                    f"{TELEGRAM_API}/bot{token}/sendPhoto",
                    data={"chat_id": to, "caption": caption[:1024]},
                    files={"photo": ("photo.jpg", photo, "image/jpeg")},
                )
        elif channel == "whatsapp":
            if not business.is_whatsapp_connected or not business.twilio_phone_number:
                raise ChannelNotReady("WhatsApp isn't connected for this business. Connect it in Channels.")
            url = media_url(media_id)
            if not url:
                raise ChannelNotReady("WhatsApp photos need the backend's public address (PUBLIC_BASE_URL).")
            sid = decrypt_token(business.encrypted_twilio_sid)
            async with httpx.AsyncClient(timeout=20.0) as client:
                res = await client.post(
                    f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                    data={"From": business.twilio_phone_number, "To": to, "Body": caption, "MediaUrl": url},
                    auth=(sid, decrypt_token(business.encrypted_twilio_auth_token)),
                )
        else:
            raise ChannelNotReady("Unsupported channel")
    except httpx.HTTPError as e:
        raise ChannelError(f"Couldn't reach {name}. The photo was not sent.") from e
    if res.status_code not in (200, 201):
        reason = refusal_reason(res)
        logger.error(f"{name} refused a photo: {res.status_code} {res.text[:300]}")
        raise ChannelError(f"{name} didn't accept the photo ({reason}).")


async def fetch_photo(business: Business, channel: str, photo_ref: str) -> bytes:
    """Download a photo a customer sent. Raises ChannelError if it can't be fetched."""
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            if channel == "telegram":
                token = decrypt_token(business.encrypted_telegram_token)
                info = await client.get(f"{TELEGRAM_API}/bot{token}/getFile", params={"file_id": photo_ref})
                path = (info.json().get("result") or {}).get("file_path") if info.status_code == 200 else None
                if not path:
                    raise ChannelError("Telegram didn't give the photo's location")
                res = await client.get(f"{TELEGRAM_API}/file/bot{token}/{path}")
            elif channel == "whatsapp":
                # Only Twilio's own media addresses, fetched with the business's Twilio login.
                if not photo_ref.startswith("https://api.twilio.com/"):
                    raise ChannelError("Unexpected media address")
                sid = decrypt_token(business.encrypted_twilio_sid)
                res = await client.get(photo_ref, auth=(sid, decrypt_token(business.encrypted_twilio_auth_token)))
            else:
                raise ChannelError("Unsupported channel")
    except httpx.HTTPError as e:
        raise ChannelError(f"Couldn't download the photo: {e}") from e
    if res.status_code != 200:
        raise ChannelError(f"Couldn't download the photo (HTTP {res.status_code})")
    return res.content


def refusal_reason(res: httpx.Response) -> str:
    """The channel's own error, e.g. 'Twilio error 63007: ...', so the cause is visible without the server logs."""
    try:
        data = res.json()
    except Exception:
        data = None
    if not isinstance(data, dict):
        return f"HTTP {res.status_code}"
    if "code" in data and "message" in data:  # Twilio
        return f"Twilio error {data['code']}: {str(data['message'])[:200]}"
    if "description" in data:  # Telegram
        return f"Telegram: {str(data['description'])[:200]}"
    return f"HTTP {res.status_code}"
