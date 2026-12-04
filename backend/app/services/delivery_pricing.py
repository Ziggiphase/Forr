"""Delivery fees by area, set by the owner on the business's Settings page.

The same list prices checkout (api/pay.py) and is what the agent quotes in chat (services/agent.py),
so the customer is never told one fee and charged another.

Stored on Business.delivery_pricing:
  zones           areas the business delivers to and their fee, e.g. "Yaba, Surulere" ₦1,500
  elsewhere_kobo  fee for an address in none of the areas; empty = only the listed areas
  free_over_kobo  orders whose items cost at least this get free delivery; empty = never free
"""
import secrets

from pydantic import BaseModel, Field, field_validator, model_validator

from app.services.checkout import format_naira

# What the checkout's area picker sends for "Somewhere else".
ELSEWHERE = "elsewhere"
MAX_FEE_KOBO = 100_000_00  # ₦100,000: anything above is almost certainly a typo


class DeliveryZone(BaseModel):
    # Kept when the owner edits the list, so a customer's chosen area still means the same place.
    id: str | None = Field(default=None, max_length=20)
    name: str = Field(min_length=1, max_length=80)
    fee_kobo: int = Field(ge=0, le=MAX_FEE_KOBO)

    @field_validator("name", mode="before")
    @classmethod
    def tidy(cls, v):
        return " ".join(v.split()) if isinstance(v, str) else v


class DeliveryPricing(BaseModel):
    zones: list[DeliveryZone] = Field(default_factory=list, max_length=60)
    elsewhere_kobo: int | None = Field(default=None, ge=0, le=MAX_FEE_KOBO)
    free_over_kobo: int | None = Field(default=None, gt=0, le=1_000_000_000)

    @model_validator(mode="after")
    def distinct_names(self):
        seen = set()
        for zone in self.zones:
            key = zone.name.lower()
            if key in seen:
                raise ValueError(f'"{zone.name}" is listed twice.')
            seen.add(key)
            if not zone.id or zone.id == ELSEWHERE:
                zone.id = secrets.token_hex(4)
        return self


class DeliveryFeeError(Exception):
    """The customer's area can't be priced (not listed, and the business doesn't deliver elsewhere)."""


def pricing_of(business) -> DeliveryPricing | None:
    """The business's fees, or None if it hasn't set any (then checkout adds no fee)."""
    raw = getattr(business, "delivery_pricing", None) if business else None
    if not raw:
        return None
    pricing = DeliveryPricing.model_validate(raw)
    if not pricing.zones and pricing.elsewhere_kobo is None:
        return None
    return pricing


def quote(pricing: DeliveryPricing, area: str | None, items_kobo: int) -> tuple[int, str]:
    """(fee in kobo, area name) for delivering an order whose items cost items_kobo."""
    if area == ELSEWHERE and pricing.elsewhere_kobo is not None:
        fee, name = pricing.elsewhere_kobo, "Somewhere else"
    else:
        zone = next((z for z in pricing.zones if area and z.id == area), None)
        if zone is None:
            if not area:
                raise DeliveryFeeError("Choose your delivery area.")
            raise DeliveryFeeError("We don't deliver to that area. Choose pickup, or ask in the chat.")
        fee, name = zone.fee_kobo, zone.name
    if pricing.free_over_kobo is not None and items_kobo >= pricing.free_over_kobo:
        fee = 0
    return fee, name


def public_pricing(business) -> dict | None:
    """What the checkout page needs to show the area picker and the fee."""
    pricing = pricing_of(business)
    if pricing is None:
        return None
    return {
        "zones": [{"id": z.id, "name": z.name, "fee_kobo": z.fee_kobo} for z in pricing.zones],
        "elsewhere_kobo": pricing.elsewhere_kobo,
        "free_over_kobo": pricing.free_over_kobo,
    }


def pricing_text(business) -> str | None:
    """The fees as the agent tells customers, or None if none are set."""
    pricing = pricing_of(business)
    if pricing is None:
        return None
    lines = [f"- {z.name}: {format_naira(z.fee_kobo) if z.fee_kobo else 'Free'}" for z in pricing.zones]
    if pricing.elsewhere_kobo is not None:
        lines.append(f"- Anywhere else: {format_naira(pricing.elsewhere_kobo) if pricing.elsewhere_kobo else 'Free'}")
    else:
        lines.append("- Other areas: not delivered to (the customer can pick up if the shop offers it, or ask the owner)")
    if pricing.free_over_kobo is not None:
        lines.append(f"- Free delivery when the items cost {format_naira(pricing.free_over_kobo)} or more")
    return "\n".join(lines)
