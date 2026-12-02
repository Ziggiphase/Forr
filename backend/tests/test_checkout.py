import uuid
from types import SimpleNamespace

import pytest

from app.services.checkout import (
    CheckoutError,
    build_ref_map,
    format_naira,
    order_total_kobo,
    price_order,
)


def _product(name, price_kobo, quantity=10):
    return SimpleNamespace(id=uuid.uuid4(), name=name, price_kobo=price_kobo, quantity=quantity)


@pytest.fixture
def ref_map():
    return build_ref_map([_product("Red Bag", 1_500_000), _product("Ankara Fabric", 250_050, quantity=3)])


def test_total_comes_from_catalogue(ref_map):
    lines = price_order([{"ref": "P1", "quantity": 2}, {"ref": "p2", "quantity": 1}], ref_map)
    assert order_total_kobo(lines) == 2 * 1_500_000 + 250_050


def test_price_supplied_by_the_ai_is_ignored(ref_map):
    # Even if the model sneaks a price in, only ref + quantity are used.
    lines = price_order([{"ref": "P1", "quantity": 1, "price": 1, "amount_ngn": 1}], ref_map)
    assert order_total_kobo(lines) == 1_500_000


@pytest.mark.parametrize(
    "items",
    [
        [],
        [{"ref": "P9", "quantity": 1}],
        [{"ref": "P1", "quantity": 0}],
        [{"ref": "P1", "quantity": -3}],
        [{"ref": "P1", "quantity": "lots"}],
        [{"ref": "P2", "quantity": 4}],  # only 3 in stock
        [{"ref": "P1", "quantity": 1}, {"ref": "P1", "quantity": 1}],
    ],
)
def test_bad_orders_are_refused(ref_map, items):
    with pytest.raises(CheckoutError):
        price_order(items, ref_map)


def test_format_naira():
    assert format_naira(1_500_000) == "NGN 15,000"
    assert format_naira(250_050) == "NGN 2,500.50"
