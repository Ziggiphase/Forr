"""Delivery riders and drivers. They belong to the account, so every business of the owner can use them.

Riders can also join themselves through the account's invite link in the Forr Riders Telegram bot
(services/rider_bot.py), and say there when they're available. A rider can have a photo. Customers don't get it in their chat; they see it on the rider card
(api/pay.py, /pay/{reference}/rider) while that rider is bringing their order.
"""
import secrets
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.database import get_db
from app.models.media import Media
from app.models.payment import Payment
from app.models.rider import Rider
from app.models.user import User
from app.services import dispatch, rider_bot
from app.services.media import MAX_UPLOAD_BYTES, PhotoError, store_photo

router = APIRouter()


class RiderIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    phone: str = Field(min_length=5, max_length=30)
    vehicle: str | None = Field(default=None, max_length=60)
    plate_number: str | None = Field(default=None, max_length=20)

    @field_validator("name", "phone", "vehicle", "plate_number", mode="before")
    @classmethod
    def strip(cls, v):
        if isinstance(v, str):
            v = v.strip()
            return v or None
        return v


def _out(r: Rider, busy: bool = False) -> dict:
    """status: available, busy (on a delivery) or offline. Riders added by hand, without the bot,
    can't say they're available, so they show as offline but can still be given orders by hand."""
    return {
        "status": "busy" if busy else r.status,
        "telegram_connected": bool(r.telegram_chat_id),
        "id": str(r.id),
        "name": r.name,
        "phone": r.phone,
        "vehicle": r.vehicle,
        "plate_number": r.plate_number,
        "photo_id": str(r.photo_id) if r.photo_id else None,
    }


async def get_owned_rider(
    rider_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Rider:
    rider = await db.get(Rider, rider_id)
    if rider is None or rider.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Rider not found")
    return rider


@router.get("/riders")
async def list_riders(current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(Rider).where(Rider.owner_id == current_user.id).order_by(Rider.name))).scalars().all()
    busy = set(
        (
            await db.execute(
                select(Payment.rider_id).where(Payment.rider_id.in_([r.id for r in rows]), Payment.delivery_status.in_(rider_bot.ON_DELIVERY))
            )
        ).scalars()
    ) if rows else set()
    return [_out(r, r.id in busy) for r in rows]


@router.get("/riders/invite")
async def rider_invite(current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_db)):
    """The link riders tap to join this account in the Forr Riders bot. Made the first time it's asked for."""
    username = await rider_bot.bot_username()
    if not username:
        return {"link": None}
    if not current_user.rider_invite_code:
        current_user.rider_invite_code = secrets.token_urlsafe(12)
        await db.commit()
    return {"link": rider_bot.invite_link(username, current_user.rider_invite_code)}


class DispatchSettings(BaseModel):
    auto_dispatch: bool


@router.get("/riders/settings")
async def rider_settings(current_user: User = Depends(get_current_active_user)):
    return {"auto_dispatch": current_user.auto_dispatch, "bot_ready": rider_bot.enabled()}


@router.put("/riders/settings")
async def update_rider_settings(body: DispatchSettings, current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_db)):
    """Assign paid delivery orders to available riders automatically (services/dispatch.py), or not."""
    current_user.auto_dispatch = body.auto_dispatch
    await db.commit()
    if body.auto_dispatch:
        await dispatch.offer_waiting(db, current_user.id)  # orders already waiting go out now
    return {"auto_dispatch": current_user.auto_dispatch, "bot_ready": rider_bot.enabled()}


@router.post("/riders/invite/reset")
async def reset_rider_invite(current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_db)):
    """A new link; the old one stops working. Riders who already joined stay."""
    username = await rider_bot.bot_username()
    if not username:
        raise HTTPException(status_code=503, detail="The rider bot isn't set up yet.")
    current_user.rider_invite_code = secrets.token_urlsafe(12)
    await db.commit()
    return {"link": rider_bot.invite_link(username, current_user.rider_invite_code)}


@router.post("/riders", status_code=status.HTTP_201_CREATED)
async def add_rider(body: RiderIn, current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_db)):
    rider = Rider(owner_id=current_user.id, **body.model_dump())
    db.add(rider)
    await db.commit()
    return _out(rider)


@router.put("/riders/{rider_id}")
async def update_rider(body: RiderIn, rider: Rider = Depends(get_owned_rider), db: AsyncSession = Depends(get_db)):
    for key, value in body.model_dump().items():
        setattr(rider, key, value)
    await db.commit()
    return _out(rider)


@router.delete("/riders/{rider_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rider(rider: Rider = Depends(get_owned_rider), db: AsyncSession = Depends(get_db)):
    """Orders keep the rider's details as the customer was told them; the photo goes."""
    photo_id = rider.photo_id
    shops = await rider_bot.shop_names(db, rider.owner_id)
    await db.delete(rider)
    if photo_id:
        await db.flush()
        await db.execute(delete(Media).where(Media.id == photo_id))
    await db.commit()
    await rider_bot.tell_removed(rider, shops)


@router.put("/riders/{rider_id}/photo")
async def set_rider_photo(
    file: UploadFile = File(...),
    rider: Rider = Depends(get_owned_rider),
    db: AsyncSession = Depends(get_db),
):
    """Add or replace the photo customers see on the rider card."""
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    try:
        media = store_photo(db, None, "rider", raw, owner_id=rider.owner_id)
    except PhotoError as e:
        raise HTTPException(status_code=400, detail=str(e))
    old = rider.photo_id
    await db.flush()
    rider.photo_id = media.id
    if old:
        await db.execute(delete(Media).where(Media.id == old))
    await db.commit()
    return _out(rider)


@router.delete("/riders/{rider_id}/photo")
async def remove_rider_photo(rider: Rider = Depends(get_owned_rider), db: AsyncSession = Depends(get_db)):
    old = rider.photo_id
    rider.photo_id = None
    if old:
        await db.flush()
        await db.execute(delete(Media).where(Media.id == old))
    await db.commit()
    return _out(rider)


@router.get("/riders/{rider_id}/photo")
async def rider_photo(rider: Rider = Depends(get_owned_rider), db: AsyncSession = Depends(get_db)):
    """The rider's photo, for the owner (Riders page)."""
    media = await db.get(Media, rider.photo_id) if rider.photo_id else None
    if media is None:
        raise HTTPException(status_code=404, detail="Photo not found")
    return Response(content=media.data, media_type=media.content_type, headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})
