"""Input validation for trading orders.

All checks happen before any network call is made. Keeping this in
one place means the CLI, a future web layer, or tests can all reuse
the exact same rules.
"""

from dataclasses import dataclass
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT"}


class ValidationError(Exception):
    """Raised when user-supplied order parameters fail validation."""


@dataclass(frozen=True)
class OrderRequest:
    """A validated, ready-to-submit order."""

    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float] = None


def validate_order(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
) -> OrderRequest:
    """Validate raw order inputs and return a normalized OrderRequest.

    Args:
        symbol: Trading pair, e.g. "BTCUSDT".
        side: "BUY" or "SELL" (case-insensitive).
        order_type: "MARKET" or "LIMIT" (case-insensitive).
        quantity: Order quantity, must be > 0.
        price: Required and must be > 0 when order_type is LIMIT.

    Returns:
        A normalized OrderRequest with upper-cased symbol/side/type.

    Raises:
        ValidationError: with a human-readable message describing the
            first validation rule that failed.
    """
    symbol = (symbol or "").strip().upper()
    side = (side or "").strip().upper()
    order_type = (order_type or "").strip().upper()

    if not symbol:
        raise ValidationError("Symbol cannot be empty.")

    if not symbol.isalnum():
        raise ValidationError("Symbol must contain only letters and numbers, e.g. BTCUSDT.")

    if side not in VALID_SIDES:
        raise ValidationError("Side must be BUY or SELL.")

    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError("Order type must be MARKET or LIMIT.")

    if quantity is None or quantity <= 0:
        raise ValidationError("Quantity must be greater than 0.")

    if order_type == "LIMIT":
        if price is None:
            raise ValidationError("Price is required for LIMIT orders.")
        if price <= 0:
            raise ValidationError("Price must be greater than 0.")
    else:
        # MARKET orders ignore a supplied price entirely.
        price = None

    return OrderRequest(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
    )
