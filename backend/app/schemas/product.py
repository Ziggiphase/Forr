from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime

class ProductBase(BaseModel):
    name: str
    price_kobo: int = Field(gt=0)  # whole kobo: ₦8,500 is 850000
    description: Optional[str] = None
    quantity: int = Field(default=0)
    category: str
    status: str = Field(default="draft")

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    price_kobo: Optional[int] = Field(default=None, gt=0)
    description: Optional[str] = None
    quantity: Optional[int] = None
    category: Optional[str] = None
    status: Optional[str] = None

class ProductRead(ProductBase):
    id: UUID
    business_id: UUID
    photo_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True
    }
