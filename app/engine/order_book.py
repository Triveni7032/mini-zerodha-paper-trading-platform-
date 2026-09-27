"""Per-symbol limit order book built on two heaps.

    bids: max-heap by price  -> stored as (-price, order_id) in Python's min-heap
    asks: min-heap by price  -> stored as (price, order_id)

Ties on price break on order_id. IDs are assigned in arrival order (a database
identity column), so (price, id) gives exchange-style price-time priority with
no extra bookkeeping field.

Cancels use lazy deletion: the order is removed from the `_live` hash map in
O(1), and its stale heap entry is discarded whenever it reaches the top
of the heap (`_top`).
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from decimal import Decimal
from heapq import heappop, heappush

from .models import BUY, LIMIT, Execution, Order


class OrderBook:
    def __init__(self, symbol: str):
        self.symbol = symbol
        self._bids: list[tuple[Decimal, int]] = []
        self._asks: list[tuple[Decimal, int]] = []
        self._live: dict[int, Order] = {}

    def __len__(self) -> int:
        return len(self._live)

    # -- mutation -------------------------------------------------------------

    def add(self, order: Order) -> None:
        """O(log n). Only LIMIT orders rest in the book."""
        if order.order_type != LIMIT or order.limit_price is None:
            raise ValueError("only LIMIT orders can rest in the book")

        self._live[order.id] = order

        if order.side == BUY:
            heappush(self._bids, (-order.limit_price, order.id))
        else:
            heappush(self._asks, (order.limit_price, order.id))

    def cancel(self, order_id: int) -> Order | None:
        """O(1). The heap entry is cleaned up lazily on next access."""
        return self._live.pop(order_id, None)

    # -- inspection -----------------------------------------------------------

    def _top(self, heap: list[tuple[Decimal, int]]) -> Order | None:
        while heap and heap[0][1] not in self._live:
            heappop(heap)

        return self._live[heap[0][1]] if heap else None

    def best_bid(self) -> Order | None:
        return self._top(self._bids)

    def best_ask(self) -> Order | None:
        return self._top(self._asks)

    def orders_for_user(self, user_id: int) -> list[Order]:
        return [o for o in self._live.values() if o.user_id == user_id]

    def depth(
        self,
        levels: int = 5,
    ) -> tuple[
        list[tuple[Decimal, int]],
        list[tuple[Decimal, int]],
    ]:
        """Aggregated (price, quantity) levels: bids high->low, asks low->high."""

        bids: dict[Decimal, int] = defaultdict(int)
        asks: dict[Decimal, int] = defaultdict(int)

        for o in self._live.values():
            (bids if o.side == BUY else asks)[o.limit_price] += o.remaining

        return (
            sorted(bids.items(), key=lambda kv: kv[0], reverse=True)[:levels],
            sorted(asks.items(), key=lambda kv: kv[0])[:levels],
        )

    # -- matching -------------------------------------------------------------

    def match(self, ltp: Decimal | None = None) -> list[Execution]:
        """Match until nothing more can trade, mutating order fill state in place.

        1. Peer matching: while best bid >= best ask, they trade at the price of
           whichever order arrived first (the "resting" order), FIFO within a
           price level.

        2. Exchange liquidity: if `ltp` is given, any bid at/above it or ask
           at/below it fills against the simulated exchange at `ltp`.
        """

        executions: list[Execution] = []

        while True:
            bid, ask = self.best_bid(), self.best_ask()

            if bid and ask and bid.limit_price >= ask.limit_price:
                qty = min(bid.remaining, ask.remaining)

                price = (
                    bid.limit_price
                    if bid.id < ask.id
                    else ask.limit_price
                )

                ex = Execution(
                    self.symbol,
                    qty,
                    price,
                    bid,
                    ask,
                    uuid.uuid4().hex,
                )

            elif ltp is not None and bid and bid.limit_price >= ltp:
                ex = Execution(
                    self.symbol,
                    bid.remaining,
                    ltp,
                    bid,
                    None,
                )

            elif ltp is not None and ask and ask.limit_price <= ltp:
                ex = Execution(
                    self.symbol,
                    ask.remaining,
                    ltp,
                    None,
                    ask,
                )

            else:
                return executions

            for order in (ex.buy, ex.sell):
                if order is not None:
                    order.fill(ex.qty)

                    if order.remaining == 0:
                        self._live.pop(order.id, None)

            executions.append(ex)