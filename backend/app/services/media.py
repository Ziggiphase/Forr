"""Photos (docs/adr/0003-photos-in-postgres.md).

Every photo is re-encoded here: resized, turned upright, stripped of metadata (a phone photo's
EXIF can include where it was taken) and saved as JPEG, so what is stored and sent stays small.

In a message's text a photo is written as a marker, "[photo:<id>]", followed by its caption.
The Inbox shows the marker as the picture; the worker sends it as a photo on the channel.
"""
import io
import re
import uuid

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.media import Media

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_SIDE = 1280
JPEG_QUALITY = 82

_MARKER = re.compile(r"\[photo:([0-9a-fA-F-]{36})\]\s*")


class PhotoError(ValueError):
    """Not an image Forr can use; the message says why, for the owner."""


def prepare_photo(raw: bytes) -> tuple[bytes, int, int]:
    """Any common image -> (JPEG bytes, width, height), at most MAX_SIDE on its longest side."""
    if not raw:
        raise PhotoError("The file is empty.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise PhotoError("That photo is over 10 MB. Choose a smaller one.")
    try:
        with Image.open(io.BytesIO(raw)) as img:
            img.load()
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "L"):
                background = Image.new("RGB", img.size, "white")  # transparent PNGs get a white background
                background.paste(img.convert("RGBA"), mask=img.convert("RGBA").getchannel("A"))
                img = background
            img.thumbnail((MAX_SIDE, MAX_SIDE))
            out = io.BytesIO()
            img.convert("RGB").save(out, "JPEG", quality=JPEG_QUALITY, optimize=True)
            return out.getvalue(), img.width, img.height
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise PhotoError("That file isn't a photo Forr can read. Use a JPG, PNG or WebP.") from e


def store_photo(db: AsyncSession, business_id, kind: str, raw: bytes, owner_id=None) -> Media:
    """Re-encode and add a photo to the session (the caller commits). Rider photos have an
    owner_id instead of a business_id."""
    data, width, height = prepare_photo(raw)
    media = Media(id=uuid.uuid4(), business_id=business_id, owner_id=owner_id, kind=kind, content_type="image/jpeg", data=data, size_bytes=len(data), width=width, height=height)
    db.add(media)
    return media


def photo_marker(media_id) -> str:
    return f"[photo:{media_id}]"


def split_photos(text: str) -> tuple[list[str], str]:
    """'[photo:a] [photo:b] caption' -> (['a', 'b'], 'caption')."""
    ids = _MARKER.findall(text or "")
    return ids, _MARKER.sub("", text or "").strip()


def without_photos(text: str, placeholder: str = "(photo)") -> str:
    """The text with each photo replaced by a short placeholder, for the AI's view of the chat."""
    return _MARKER.sub(f"{placeholder} ", text or "").strip()
