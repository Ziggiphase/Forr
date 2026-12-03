from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete
from sqlalchemy.future import select
from typing import List
from uuid import UUID
import csv
import openpyxl
import io

from app.database import get_db
from app.api.deps import get_owned_business
from app.models.business import Business
from app.models.media import Media
from app.models.product import Product
from app.services.media import MAX_UPLOAD_BYTES as MAX_PHOTO_BYTES, PhotoError, store_photo
from app.schemas.product import ProductCreate, ProductRead, ProductUpdate

router = APIRouter()

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # AI sheet guardrail: file size limit

@router.post("/{business_id}/products/upload/parse")
async def parse_upload(
    business_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_owned_business)
):
    
    contents = await file.read()
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="That file is over 5 MB. Split it into smaller files and upload them one at a time.")
    filename = (file.filename or "").lower()
    data = []
    headers = []
    
    try:
        if filename.endswith(".csv"):
            try:
                text = contents.decode("utf-8-sig")
            except UnicodeDecodeError:
                # "CSV" saved by Excel on Windows is often Windows-1252, not UTF-8.
                text = contents.decode("cp1252", errors="replace")
            reader = csv.DictReader(io.StringIO(text))
            headers = reader.fieldnames or []
            data = [row for row in reader]
        elif filename.endswith(".xlsx"):
            wb = openpyxl.load_workbook(filename=io.BytesIO(contents), data_only=True)
            sheet = wb.active
            rows = list(sheet.iter_rows(values_only=True))
            if rows:
                headers = [str(h) if h is not None else "" for h in rows[0]]
                for row in rows[1:]:
                    data.append({headers[i]: (row[i] if row[i] is not None else "") for i in range(len(headers))})
        else:
            raise HTTPException(status_code=400, detail="Upload a CSV file or an Excel file (.xlsx). In Excel or Google Sheets, use File > Save as / Download to get one.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"We couldn't read that file: {str(e)}")
        
    return {"headers": headers, "data": data}

@router.post("/{business_id}/products/bulk", status_code=status.HTTP_201_CREATED)
async def bulk_create_products(
    business_id: UUID,
    products_in: List[ProductCreate],
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_owned_business)
):
    
    new_products = []
    for p in products_in:
        prod = Product(
            **p.model_dump(),
            business_id=business_id,
        )
        new_products.append(prod)
        
    db.add_all(new_products)
    await db.commit()
    
    return {"msg": f"Successfully imported {len(new_products)} products"}

@router.post("/{business_id}/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
async def create_product(
    business_id: UUID,
    product_in: ProductCreate,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_owned_business)
):
    product = Product(
        **product_in.model_dump(),
        business_id=business_id
    )
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product

@router.get("/{business_id}/products", response_model=List[ProductRead])
async def read_products(
    business_id: UUID,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_owned_business)
):
    result = await db.execute(
        select(Product).where(Product.business_id == business_id)
    )
    return result.scalars().all()

@router.put("/{business_id}/products/{product_id}", response_model=ProductRead)
async def update_product(
    business_id: UUID,
    product_id: UUID,
    product_in: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_owned_business)
):
    
    result = await db.execute(
        select(Product).where(
            Product.id == product_id,
            Product.business_id == business_id
        )
    )
    product = result.scalars().first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    update_data = product_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)
        
    await db.commit()
    await db.refresh(product)
    return product

@router.delete("/{business_id}/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    business_id: UUID,
    product_id: UUID,
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_owned_business)
):
    
    result = await db.execute(
        select(Product).where(
            Product.id == product_id,
            Product.business_id == business_id
        )
    )
    product = result.scalars().first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    photo_id = product.photo_id
    await db.delete(product)
    if photo_id:
        await db.execute(delete(Media).where(Media.id == photo_id))
    await db.commit()
    return None


async def _owned_product(db: AsyncSession, business_id: UUID, product_id: UUID) -> Product:
    product = (await db.execute(select(Product).where(Product.id == product_id, Product.business_id == business_id))).scalar_one_or_none()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.put("/{business_id}/products/{product_id}/photo", response_model=ProductRead)
async def set_product_photo(
    product_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    business: Business = Depends(get_owned_business),
):
    """Add or replace the photo the agent sends when a customer asks to see this product."""
    product = await _owned_product(db, business.id, product_id)
    raw = await file.read(MAX_PHOTO_BYTES + 1)
    try:
        media = store_photo(db, business.id, "product", raw)
    except PhotoError as e:
        raise HTTPException(status_code=400, detail=str(e))
    old = product.photo_id
    await db.flush()
    product.photo_id = media.id
    if old:
        await db.execute(delete(Media).where(Media.id == old))
    await db.commit()
    await db.refresh(product)
    return product


@router.delete("/{business_id}/products/{product_id}/photo", response_model=ProductRead)
async def remove_product_photo(product_id: UUID, db: AsyncSession = Depends(get_db), business: Business = Depends(get_owned_business)):
    product = await _owned_product(db, business.id, product_id)
    old = product.photo_id
    product.photo_id = None
    if old:
        await db.flush()
        await db.execute(delete(Media).where(Media.id == old))
    await db.commit()
    await db.refresh(product)
    return product
