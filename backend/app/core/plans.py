"""The one source of truth for subscription plans: price and monthly conversation limit.

Billing, the AI agent's limit check and Business.conversation_limit all read from here.
The public Pricing page shows the same numbers (frontend/src/lib/site.ts): keep them in step.
"""

PLANS: dict[str, dict[str, int]] = {
    "free": {"price_ngn": 0, "limit": 50},
    "pro": {"price_ngn": 10000, "limit": 500},
    "premium": {"price_ngn": 50000, "limit": 5000},
}

DEFAULT_PLAN = "free"


def conversation_limit_for(plan_tier: str | None) -> int:
    """Monthly conversation limit for a plan; unknown or missing plans get the free limit."""
    return PLANS.get(plan_tier or DEFAULT_PLAN, PLANS[DEFAULT_PLAN])["limit"]
