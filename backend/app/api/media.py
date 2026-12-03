"""Serving photos (services/media.py).

- /media/{id}: a product photo, public, so WhatsApp can fetch it when the agent sends it. The
  address is a random UUID, and catalogue photos are meant to be shown to customers anyway.
- /businesses/{business_id}/media/{id}: any photo of that business, for its owner only. The
  Inbox uses it, because photos customers send are private.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_owned_business
from app.database import get_db
from app.models.business import Business
from app.models.media import Media

router = APIRouter()


def _photo_response(media: Media, public: bool) -> Response:
    # A photo never changes once stored (a new photo gets a new id), so it can be cached for long.
    cache = "public, max-age=31536000, immutable" if public else "private, max-age=86400"
    return Response(content=media.data, media_type=media.content_type, headers={"Cache-Control": cache, "X-Content-Type-Options": "nosniff"})


@router.get("/media/{media_id}")
async def product_photo(media_id: UUID, db: AsyncSession = Depends(get_db)):
    media = await db.get(Media, media_id)
    if media is None or media.kind != "product":
        raise HTTPException(status_code=404, detail="Photo not found")
    return _photo_response(media, public=True)


@router.get("/businesses/{business_id}/media/{media_id}")
async def business_photo(media_id: UUID, business: Business = Depends(get_owned_business), db: AsyncSession = Depends(get_db)):
    media = await db.get(Media, media_id)
    if media is None or media.business_id != business.id:
        raise HTTPException(status_code=404, detail="Photo not found")
    return _photo_response(media, public=False)
