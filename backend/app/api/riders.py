"""Delivery riders and drivers. They belong to the account, so every business of the owner can use them."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.database import get_db
from app.models.rider import Rider
from app.models.user import User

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


def _out(r: Rider) -> dict:
    return {"id": str(r.id), "name": r.name, "phone": r.phone, "vehicle": r.vehicle, "plate_number": r.plate_number}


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
    return [_out(r) for r in rows]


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
    """Orders keep the rider's details as the customer was told them."""
    await db.delete(rider)
    await db.commit()
