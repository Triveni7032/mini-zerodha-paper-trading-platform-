"""In-memory per-user portfolio. A hash map of symbol -> Position gives O(1)
lookups for order validation, fills and valuation. The order service writes
every change through to the database in the same transaction as the fill.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from .models import money


@dataclass
class Position:
    quantity: int
    avg_price: Decimal


class Portfolio:
    def __init__(self, user_id: int, cash: Decimal, starting_cash: Decimal):
        self.user_id = user_id
        self.cash = money(cash)
        self.starting_cash = money(starting_cash)
        self.positions: dict[str, Position] = {}

        # Funds / shares promised to resting limit orders.
        # They stay counted in cash / positions but cannot be spent twice.
        self.blocked_cash: Decimal = Decimal("0.00")
        self.blocked_qty: dict[str, int] = defaultdict(int)

    # -- availability -----------------------------------------------------------

    @property
    def available_cash(self) -> Decimal:
        return money(self.cash - self.blocked_cash)

    def available_qty(self, symbol: str) -> int:
        pos = self.positions.get(symbol)
        return (pos.quantity if pos else 0) - self.blocked_qty[symbol]

    def reserve_cash(self, amount: Decimal) -> None:
        self.blocked_cash = money(self.blocked_cash + amount)

    def release_cash(self, amount: Decimal) -> None:
        self.blocked_cash = money(
            max(
                Decimal("0.00"),
                self.blocked_cash - amount,
            )
        )

    def reserve_shares(self, symbol: str, qty: int) -> None:
        self.blocked_qty[symbol] += qty

    def release_shares(self, symbol: str, qty: int) -> None:
        self.blocked_qty[symbol] = max(
            0,
            self.blocked_qty[symbol] - qty,
        )

    # -- fills --------------------------------------------------------------------

    def apply_buy(
        self,
        symbol: str,
        qty: int,
        price: Decimal,
    ) -> None:
        self.cash = money(self.cash - qty * price)

        pos = self.positions.get(symbol)

        if pos is None:
            self.positions[symbol] = Position(
                qty,
                money(price),
            )
        else:
            # Weighted-average cost
            total_qty = pos.quantity + qty

            pos.avg_price = money(
                (
                    pos.quantity * pos.avg_price
                    + qty * price
                )
                / total_qty
            )

            pos.quantity = total_qty

    def apply_sell(
        self,
        symbol: str,
        qty: int,
        price: Decimal,
        fees: Decimal = Decimal("0.00"),
    ) -> Decimal:
        """Returns realised P&L for this fill (after fees)."""

        pos = self.positions.get(symbol)

        if pos is None or qty > pos.quantity:
            raise ValueError(
                f"cannot sell {qty} {symbol}; "
                f"hold {pos.quantity if pos else 0}"
            )

        realized = money(
            (price - pos.avg_price) * qty - fees
        )

        self.cash = money(
            self.cash + qty * price - fees
        )

        pos.quantity -= qty

        if pos.quantity == 0:
            del self.positions[symbol]

        return realized

    # -- valuation ------------------------------------------------------------------

    def valuation(self, prices: dict[str, Decimal]) -> dict:
        """Mark positions to market. Symbols with no quote are valued at cost."""

        rows: list[dict] = []

        invested = Decimal("0.00")
        current = Decimal("0.00")

        for symbol, pos in self.positions.items():
            ltp = prices.get(symbol, pos.avg_price)

            inv = pos.quantity * pos.avg_price
            cur = pos.quantity * ltp

            invested += inv
            current += cur

            rows.append(
                {
                    "symbol": symbol,
                    "quantity": pos.quantity,
                    "avg_price": pos.avg_price,
                    "ltp": ltp,
                    "invested": money(inv),
                    "current_value": money(cur),
                    "pnl": money(cur - inv),
                    "pnl_pct": (
                        float((cur / inv - 1) * 100)
                        if inv
                        else 0.0
                    ),
                }
            )

        rows.sort(
            key=lambda r: r["pnl"],
            reverse=True,
        )

        return {
            "cash": self.cash,
            "available_cash": self.available_cash,
            "invested": money(invested),
            "current_value": money(current),
            "unrealized_pnl": money(current - invested),
            "net_worth": money(self.cash + current),
            "holdings": rows,
        }