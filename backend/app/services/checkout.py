"""Server-side order pricing for AI checkout links.

The AI only says *which* products and *how many*. Prices always come from the
catalogue here, so a customer can't talk the AI into charging a different amount.
"""
from dataclasses import dataclass
from typing import Iterable, Sequence


class CheckoutError(ValueError):
    """The requested order can't be priced (unknown product, bad quantity, not enough stock)."""


@dataclass(frozen=True)
class OrderLine:
    product_id: str
    name: str
    quantity: int
    unit_price_kobo: int

    @property
    def total_kobo(self) -> int:
        return self.unit_price_kobo * self.quantity


def product_ref(index: int) -> str:
    """Short reference shown to the AI for the product at this position (P1, P2, ...)."""
    return f"P{index + 1}"


def build_ref_map(products: Sequence) -> dict:
    return {product_ref(i): p for i, p in enumerate(products)}


def naira_to_kobo(amount_naira: float) -> int:
    return int(round(float(amount_naira) * 100))


def price_order(items: Iterable[dict], ref_map: dict) -> list[OrderLine]:
    """Turn the AI's [{"ref": "P1", "quantity": 2}, ...] into priced order lines."""
    lines: list[OrderLine] = []
    seen = set()
    for item in items or []:
        ref = str(item.get("ref", "")).strip().upper()
        product = ref_map.get(ref)
        if product is None:
            raise CheckoutError(f"Unknown product reference {ref!r}")
        if ref in seen:
            raise CheckoutError(f"Product {ref} listed twice")
        seen.add(ref)

        try:
            quantity = int(item.get("quantity", 1))
        except (TypeError, ValueError):
            raise CheckoutError(f"Invalid quantity for {ref}")
        if quantity < 1:
            raise CheckoutError(f"Quantity for {ref} must be at least 1")
        if product.quantity is not None and quantity > product.quantity:
            raise CheckoutError(f"Only {product.quantity} of {product.name} in stock")

        lines.append(OrderLine(str(product.id), product.name, quantity, naira_to_kobo(product.price)))

    if not lines:
        raise CheckoutError("No items in the order")
    return lines


def order_total_kobo(lines: Sequence[OrderLine]) -> int:
    return sum(line.total_kobo for line in lines)


def format_naira(kobo: int) -> str:
    naira = kobo / 100
    return f"NGN {naira:,.0f}" if kobo % 100 == 0 else f"NGN {naira:,.2f}"
