from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List

import httpx
from pydantic import BaseModel, Field
from app.services.paystack import list_banks, resolve_account_number, create_subaccount
from uuid import UUID

from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.business import Business
from app.config import settings
from app.core.encryption import decrypt_token, encrypt_token
from app.services.channels import ChannelError, telegram_get_me, telegram_point_webhook, telegram_remove_webhook
from app.schemas.business import BusinessCreate, BusinessRead, BusinessAgentConfigUpdate, BusinessAgentModeUpdate

router = APIRouter()

@router.put("/{business_id}/agent-config", response_model=BusinessRead)
async def update_agent_config(
    business_id: UUID,
    payload: BusinessAgentConfigUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Business).where(Business.id == business_id, Business.owner_id == current_user.id)
    result = await db.execute(query)
    business = result.scalar_one_or_none()
    
    if not business:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")
        
    business.agent_knowledge = payload.agent_knowledge
    business.agent_tone = payload.agent_tone
    await db.commit()
    await db.refresh(business)
    return business

@router.put("/{business_id}/agent-mode", response_model=BusinessRead)
async def update_agent_mode(
    business_id: UUID,
    payload: BusinessAgentModeUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Business-wide Agent Mode switch. Off = the AI stops replying and new messages go to the owner."""
    query = select(Business).where(Business.id == business_id, Business.owner_id == current_user.id)
    result = await db.execute(query)
    business = result.scalar_one_or_none()
    if not business:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")

    business.agent_enabled = payload.agent_enabled
    await db.commit()
    await db.refresh(business)
    return business

@router.post("", response_model=BusinessRead, status_code=status.HTTP_201_CREATED)
async def create_business(
    business_in: BusinessCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    business = Business(
        **business_in.model_dump(),
        owner_id=current_user.id
    )
    db.add(business)
    await db.commit()
    await db.refresh(business)
    return business

@router.get("", response_model=List[BusinessRead])
async def read_businesses(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(Business).where(Business.owner_id == current_user.id)
    )
    return result.scalars().all()

class BusinessDetailsUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    business_type: str = Field(..., min_length=1, max_length=100)
    description: str | None = Field(None, max_length=500)
    address: str = Field(..., min_length=1, max_length=200)
    size: str
    service_mode: str


@router.put("/{business_id}", response_model=BusinessRead)
async def update_business(
    business_id: UUID,
    payload: BusinessDetailsUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Edit a business's details (Business settings page)."""
    result = await db.execute(select(Business).where(Business.id == business_id, Business.owner_id == current_user.id))
    business = result.scalar_one_or_none()
    if not business:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")
    for key, value in payload.model_dump().items():
        setattr(business, key, value.strip() if isinstance(value, str) else value)
    business.description = business.description or None
    await db.commit()
    await db.refresh(business)
    return business


@router.delete("/{business_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_business(
    business_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Business).where(Business.id == business_id, Business.owner_id == current_user.id)
    result = await db.execute(query)
    business = result.scalar_one_or_none()
    
    if not business:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")
        
    await db.delete(business)
    await db.commit()
    return None



class TelegramIntegration(BaseModel):
    token: str

@router.post("/{business_id}/integrations/telegram")
async def connect_telegram(
    business_id: UUID,
    payload: TelegramIntegration,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Business).where(Business.id == business_id, Business.owner_id == current_user.id)
    result = await db.execute(query)
    business = result.scalar_one_or_none()
    
    if not business:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")
        
    token = payload.token.strip()
    bot = await telegram_get_me(token)
    if not bot or not bot.get("username"):
        raise HTTPException(
            status_code=400,
            detail="Telegram didn't recognise that token. Copy the whole token BotFather sent (it looks like 123456:ABC...).",
        )
    try:
        mode = await telegram_point_webhook(token, business.id)
    except (ChannelError, httpx.HTTPError):
        raise HTTPException(status_code=502, detail="The token is valid, but Telegram didn't accept Forr's webhook. Try again in a minute.")

    business.encrypted_telegram_token = encrypt_token(token)
    business.telegram_bot_username = bot["username"]
    await db.commit()
    return {"message": "Telegram connected", "bot_username": bot["username"], "mode": mode}

@router.delete("/{business_id}/integrations/telegram", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_telegram(
    business_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Business).where(Business.id == business_id, Business.owner_id == current_user.id)
    result = await db.execute(query)
    business = result.scalar_one_or_none()
    
    if not business:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")

    if business.encrypted_telegram_token:
        # Stop Telegram sending this bot's messages to Forr.
        await telegram_remove_webhook(decrypt_token(business.encrypted_telegram_token))
    business.encrypted_telegram_token = None
    business.telegram_bot_username = None
    await db.commit()
    return None

class WhatsAppIntegration(BaseModel):
    twilio_sid: str
    twilio_auth_token: str
    # The Twilio WhatsApp number replies are sent from, e.g. +14155238886 (the sandbox number).
    # Optional here: it is also recorded from the first incoming message.
    twilio_phone_number: str | None = None


def normalise_whatsapp_number(raw: str | None) -> str | None:
    """'+1 415 523 8886' or 'whatsapp:+14155238886' -> 'whatsapp:+14155238886' (Twilio's format)."""
    if not raw or not raw.strip():
        return None
    digits = "".join(ch for ch in raw.replace("whatsapp:", "") if ch.isdigit())
    return f"whatsapp:+{digits}" if digits else None


async def twilio_credentials_work(sid: str, auth_token: str) -> bool:
    """Ask Twilio whether this Account SID and Auth Token are valid."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            res = await client.get(f"https://api.twilio.com/2010-04-01/Accounts/{sid}.json", auth=(sid, auth_token))
        return res.status_code == 200
    except httpx.HTTPError:
        return False

@router.post("/{business_id}/integrations/whatsapp")
async def connect_whatsapp(
    business_id: UUID,
    payload: WhatsAppIntegration,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Business).where(Business.id == business_id, Business.owner_id == current_user.id)
    result = await db.execute(query)
    business = result.scalar_one_or_none()
    
    if not business:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")

    sid, auth_token = payload.twilio_sid.strip(), payload.twilio_auth_token.strip()
    if not await twilio_credentials_work(sid, auth_token):
        raise HTTPException(status_code=400, detail="Twilio didn't accept that Account SID and Auth Token. Check both and try again.")
    business.encrypted_twilio_sid = encrypt_token(sid)
    business.encrypted_twilio_auth_token = encrypt_token(auth_token)
    number = normalise_whatsapp_number(payload.twilio_phone_number)
    if number:
        business.twilio_phone_number = number
    await db.commit()
    return {"message": "WhatsApp connected successfully"}

@router.delete("/{business_id}/integrations/whatsapp", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_whatsapp(
    business_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Business).where(Business.id == business_id, Business.owner_id == current_user.id)
    result = await db.execute(query)
    business = result.scalar_one_or_none()
    
    if not business:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")

    business.encrypted_twilio_sid = None
    business.encrypted_twilio_auth_token = None
    business.twilio_phone_number = None
    await db.commit()
    return None


@router.get("/{business_id}/channels")
async def read_channels(
    business_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Channel status for the Channels page, including the webhook address to paste into Twilio."""
    result = await db.execute(select(Business).where(Business.id == business_id, Business.owner_id == current_user.id))
    business = result.scalar_one_or_none()
    if not business:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")
    base = (settings.PUBLIC_BASE_URL or "").rstrip("/")
    return {
        "telegram": {
            "connected": business.is_telegram_connected,
            "bot_username": business.telegram_bot_username,
            # "webhook" when Forr has a public address; "polling" in local development.
            "mode": "webhook" if base else "polling",
        },
        "whatsapp": {
            "connected": business.is_whatsapp_connected,
            "phone_number": (business.twilio_phone_number or "").replace("whatsapp:", "") or None,
            # None when PUBLIC_BASE_URL isn't set: the page explains what to do instead of showing a wrong address.
            "webhook_url": f"{base}/api/v1/webhooks/twilio/whatsapp/{business.id}" if base else None,
        },
    }

# Declared before "/{id}": otherwise "/banks" is taken for a business id and refused.
class SubaccountCreate(BaseModel):
    bank_code: str
    account_number: str
    account_name: str
    bank_name: str

@router.get("/banks")
async def get_banks():
    banks = await list_banks()
    return banks

@router.post("/{business_id}/subaccount")
async def create_business_subaccount(
    business_id: UUID,
    payload: SubaccountCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Business).where(Business.id == business_id, Business.owner_id == current_user.id)
    result = await db.execute(query)
    business = result.scalar_one_or_none()
    
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
        
    # Verify account
    resolve_res = await resolve_account_number(payload.account_number, payload.bank_code)
    if not resolve_res.get("status"):
        raise HTTPException(status_code=400, detail="Could not resolve bank account")
        
    resolved_name = resolve_res["data"]["account_name"]
    # We do a loose match or just check if it's broadly similar? The user requested: "Verify the returned account name matches what the business entered before saving"
    # To avoid strict case sensitivity or minor spacing issues:
    if resolved_name.strip().lower() != payload.account_name.strip().lower():
        raise HTTPException(status_code=400, detail=f"Account name mismatch. Expected: {payload.account_name}, got: {resolved_name}")
        
    # Create subaccount
    sub_res = await create_subaccount(
        business_name=business.name,
        settlement_bank=payload.bank_code,
        account_number=payload.account_number,
        percentage_charge=2.0
    )
    
    if not sub_res.get("status"):
        raise HTTPException(status_code=400, detail="Failed to create Paystack subaccount")
        
    sub_code = sub_res["data"]["subaccount_code"]
    
    business.paystack_subaccount_code = sub_code
    business.bank_account_number = payload.account_number
    business.bank_code = payload.bank_code
    business.bank_name = payload.bank_name
    business.bank_account_name = resolved_name
    
    await db.commit()
    return {"status": "success", "subaccount_code": sub_code}

@router.get("/banks/resolve")
async def resolve_bank_account(
    account_number: str,
    bank_code: str,
    current_user: User = Depends(get_current_user),
):
    """Look up the name on a bank account, so the owner can confirm it before saving (like a bank app)."""
    if not (account_number.isdigit() and len(account_number) == 10):
        raise HTTPException(status_code=400, detail="Enter the 10-digit account number.")
    res = await resolve_account_number(account_number, bank_code)
    if not res.get("status"):
        raise HTTPException(status_code=400, detail="We couldn't find that account. Check the number and bank.")
    return {"account_name": res["data"]["account_name"]}


@router.get("/{business_id}/payout")
async def read_payout(
    business_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """The bank account customer payments settle to (only the last 4 digits of the number)."""
    result = await db.execute(select(Business).where(Business.id == business_id, Business.owner_id == current_user.id))
    business = result.scalar_one_or_none()
    if not business:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")
    return {
        "connected": bool(business.paystack_subaccount_code),
        "bank_name": business.bank_name,
        "account_name": business.bank_account_name,
        "account_last4": (business.bank_account_number or "")[-4:] or None,
    }


@router.get("/{id}", response_model=BusinessRead)
async def read_business(
    id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(Business).where(
            Business.id == id,
            Business.owner_id == current_user.id
        )
    )
    business = result.scalars().first()
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    return business
