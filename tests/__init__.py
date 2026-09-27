import unittest
from decimal import Decimal as D

from app.engine.models import BUY, FILLED, LIMIT, PARTIAL, SELL, Order
from app.engine.order_book import OrderBook


def lim(oid, side, qty, price, user=1):
    return Order(
        oid,
        user,
        "ABC",
        side,
        LIMIT,
        qty,
        D(str(price)),
    )


class OrderBookTests(unittest.TestCase):

    def test_price_then_time_priority(self):
        book = OrderBook("ABC")

        for o in (
            lim(1, BUY, 10, 97),
            lim(2, BUY, 10, 99),
            lim(3, BUY, 10, 99),
            lim(4, BUY, 10, 98),
        ):
            book.add(o)

        self.assertEqual(book.best_bid().id, 2)

        book.add(lim(5, SELL, 25, 97, user=2))

        execs = book.match()

        self.assertEqual(
            [(e.buy.id, e.qty, e.price) for e in execs],
            [
                (2, 10, D("99")),
                (3, 10, D("99")),
                (4, 5, D("98")),
            ],
        )

        self.assertEqual(book.best_bid().id, 4)

    def test_asks_lowest_price_first(self):
        book = OrderBook("ABC")

        for o in (
            lim(1, SELL, 5, 103),
            lim(2, SELL, 5, 101),
            lim(3, SELL, 5, 102),
        ):
            book.add(o)

        self.assertEqual(book.best_ask().id, 2)

    def test_trade_price_is_the_earlier_orders_price(self):
        book = OrderBook("ABC")

        book.add(lim(1, SELL, 10, 100, user=1))
        book.add(lim(2, BUY, 10, 105, user=2))

        (ex,) = book.match()

        self.assertEqual(ex.price, D("100"))

    def test_partial_fill_keeps_remainder_resting(self):
        book = OrderBook("ABC")

        bid = lim(1, BUY, 10, 100)
        ask = lim(2, SELL, 4, 100, user=2)

        book.add(bid)
        book.add(ask)

        (ex,) = book.match()

        self.assertEqual(ex.qty, 4)
        self.assertEqual((bid.status, bid.remaining), (PARTIAL, 6))
        self.assertEqual(ask.status, FILLED)

        self.assertIs(book.best_bid(), bid)
        self.assertIsNone(book.best_ask())

    def test_lazy_cancel_skips_stale_heap_entries(self):
        book = OrderBook("ABC")

        book.add(lim(1, BUY, 10, 100))
        book.add(lim(2, BUY, 10, 99))

        self.assertIsNotNone(book.cancel(1))
        self.assertIsNone(book.cancel(1))

        self.assertEqual(book.best_bid().id, 2)
        self.assertEqual(len(book), 1)

    def test_exchange_liquidity_fills_marketable_limits_at_ltp(self):
        book = OrderBook("ABC")

        book.add(lim(1, BUY, 10, 101))
        book.add(lim(2, BUY, 10, 95))

        execs = book.match(ltp=D("100"))

        self.assertEqual(
            [
                (e.buy.id, e.sell, e.price)
                for e in execs
            ],
            [
                (1, None, D("100")),
            ],
        )

        self.assertEqual(book.best_bid().id, 2)

    def test_peer_match_takes_priority_over_exchange(self):
        book = OrderBook("ABC")

        book.add(lim(1, BUY, 10, 101, user=1))
        book.add(lim(2, SELL, 10, 99, user=2))

        (ex,) = book.match(ltp=D("100"))

        self.assertIsNotNone(ex.buy)
        self.assertIsNotNone(ex.sell)
        self.assertEqual(ex.price, D("101"))

    def test_depth_aggregates_levels(self):
        book = OrderBook("ABC")

        book.add(lim(1, BUY, 5, 99))
        book.add(lim(2, BUY, 7, 99))
        book.add(lim(3, BUY, 1, 98))
        book.add(lim(4, SELL, 3, 101))

        bids, asks = book.depth()

        self.assertEqual(
            bids,
            [
                (D("99"), 12),
                (D("98"), 1),
            ],
        )

        self.assertEqual(
            asks,
            [
                (D("101"), 3),
            ],
        )

    def test_rejects_market_orders(self):
        with self.assertRaises(ValueError):
            OrderBook("ABC").add(
                Order(
                    1,
                    1,
                    "ABC",
                    BUY,
                    "MARKET",
                    1,
                )
            )


if __name__ == "__main__":
    unittest.main()