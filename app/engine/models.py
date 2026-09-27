"""Pure domain types for the order engine. No I/O, no framework imports, so this
module is trivial to unit test and safe to reuse outside FastAPI (e.g. in a
notebook, a CLI, or a future matching microservice).

Money is represented with Decimal end-to-end (NFR-04: never use binary floats
for currency). Quantities are plain ints (share counts).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


BUY, SELL = "BUY", "SELL"
MARKET, LIMIT, STOP, STOP_LIMIT = "MARKET", "LIMIT", "STOP", "STOP_LIMIT"

PENDING_TRIGGER, OPEN, PARTIAL, FILLED, CANCELLED = (
    "PENDING_TRIGGER", "OPEN", "PARTIAL", "FILLED", "CANCELLED",
)

SIDES = (BUY, SELL)
ORDER_TYPES = (MARKET, LIMIT, STOP, STOP_LIMIT)

TWO_PLACES = Decimal("0.01")


def money(value) -> Decimal:
    """Coerce any numeric input to a 2-decimal-place Decimal (paise-accurate)."""
    if not isinstance(value, Decimal):
        value = Decimal(str(value))
    return value.quantize(TWO_PLACES)


class OrderError(Exception):
    """A user-facing reason an order (or cancel) was refused.

    Carries a machine-readable `code` so the API layer can map it to the
    standard {"error": {"code", "message", "details"}} response shape
    without string-matching the message.
    """

    def __init__(
        self,
        message: str,
        code: str = "ORDER_ERROR",
        details: dict | None = None,
    ):
        super().__init__(message)
        self.code = code
        self.details = details or {}


class PriceUnavailable(Exception):
    """The price service has no quote for the requested symbol."""


@dataclass
class Order:
    id: int
    user_id: int
    symbol: str
    side: str
    order_type: str
    quantity: int
    limit_price: Decimal | None = None
    trigger_price: Decimal | None = None
    filled_qty: int = 0
    status: str = OPEN

    @property
    def remaining(self) -> int:
        return self.quantity - self.filled_qty

    def fill(self, qty: int) -> None:
        if qty <= 0 or qty > self.remaining:
            raise ValueError(
                f"cannot fill {qty} of {self.remaining} remaining"
            )

        self.filled_qty += qty
        self.status = FILLED if self.remaining == 0 else PARTIAL


@dataclass
class Execution:
    """One matching event. A side is None when the counterparty is the
    simulated exchange rather than another user's resting order.
    """

    symbol: str
    qty: int
    price: Decimal
    buy: Order | None
    sell: Order | None
    match_id: str | None = None