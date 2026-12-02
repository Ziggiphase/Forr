"""Forr takes no cut of sales; the business pays Paystack's fee (docs/adr/0002)."""
import pytest

from app.services import paystack
from app.services.paystack import estimate_fee, fee_from


@pytest.mark.parametrize(
    "naira, fee_naira",
    [
        (2_000, 30),  # under N2,500: no N100
        (2_500, 137.5),
        (8_500, 227.5),
        (25_000, 475),
        (200_000, 2_000),  # capped
    ],
)
def test_estimated_fee_follows_paystack_local_pricing(naira, fee_naira):
    assert estimate_fee(naira * 100) == int(fee_naira * 100)


def test_fee_from_reads_what_paystack_charged():
    assert fee_from({"fees": 47_500}) == 47_500
    assert fee_from({"fees": None}) is None
    assert fee_from({}) is None


async def test_checkout_sends_everything_to_the_business_who_pays_the_fee(monkeypatch):
    sent = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"status": True, "data": {}}

    class FakeClient:
        def __init__(self, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            pass

        async def post(self, url, headers, json):
            sent.update(json)
            return FakeResponse()

    monkeypatch.setattr(paystack, "PAYSTACK_SECRET_KEY", "sk_test_x")
    monkeypatch.setattr(paystack.httpx, "AsyncClient", FakeClient)
    await paystack.initialize_transaction("a@b.co", 2_500_000, {}, subaccount="ACCT_x")
    assert sent["subaccount"] == "ACCT_x"
    assert sent["transaction_charge"] == 0
    assert sent["bearer"] == "subaccount"
