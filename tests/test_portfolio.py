import unittest
from decimal import Decimal as D

from app.engine.portfolio import Portfolio


class PortfolioTests(unittest.TestCase):

    def test_initial_cash(self):
        portfolio = Portfolio(
            user_id=1,
            cash=D("1000000.00"),
            starting_cash=D("1000000.00"),
        )

        self.assertEqual(portfolio.cash, D("1000000.00"))
        self.assertEqual(portfolio.available_cash, D("1000000.00"))

    def test_reserve_and_release_cash(self):
        portfolio = Portfolio(
            user_id=1,
            cash=D("1000000.00"),
            starting_cash=D("1000000.00"),
        )

        portfolio.reserve_cash(D("10000.00"))

        self.assertEqual(
            portfolio.blocked_cash,
            D("10000.00"),
        )
        self.assertEqual(
            portfolio.available_cash,
            D("990000.00"),
        )

        portfolio.release_cash(D("10000.00"))

        self.assertEqual(
            portfolio.blocked_cash,
            D("0.00"),
        )

    def test_buy_creates_position(self):
        portfolio = Portfolio(
            user_id=1,
            cash=D("1000000.00"),
            starting_cash=D("1000000.00"),
        )

        portfolio.apply_buy(
            symbol="ABC",
            qty=10,
            price=D("100.00"),
        )

        self.assertEqual(portfolio.cash, D("999000.00"))
        self.assertEqual(portfolio.positions["ABC"].quantity, 10)
        self.assertEqual(
            portfolio.positions["ABC"].avg_price,
            D("100.00"),
        )

    def test_multiple_buys_calculate_weighted_average(self):
        portfolio = Portfolio(
            user_id=1,
            cash=D("1000000.00"),
            starting_cash=D("1000000.00"),
        )

        portfolio.apply_buy("ABC", 10, D("100.00"))
        portfolio.apply_buy("ABC", 10, D("120.00"))

        self.assertEqual(portfolio.positions["ABC"].quantity, 20)
        self.assertEqual(
            portfolio.positions["ABC"].avg_price,
            D("110.00"),
        )

    def test_sell_calculates_realized_pnl(self):
        portfolio = Portfolio(
            user_id=1,
            cash=D("1000000.00"),
            starting_cash=D("1000000.00"),
        )

        portfolio.apply_buy("ABC", 10, D("100.00"))

        realized = portfolio.apply_sell(
            "ABC",
            10,
            D("120.00"),
        )

        self.assertEqual(realized, D("200.00"))
        self.assertNotIn("ABC", portfolio.positions)

    def test_sell_with_loss(self):
        portfolio = Portfolio(
            user_id=1,
            cash=D("1000000.00"),
            starting_cash=D("1000000.00"),
        )

        portfolio.apply_buy("ABC", 10, D("100.00"))

        realized = portfolio.apply_sell(
            "ABC",
            10,
            D("90.00"),
        )

        self.assertEqual(realized, D("-100.00"))

    def test_cannot_sell_more_than_holdings(self):
        portfolio = Portfolio(
            user_id=1,
            cash=D("1000000.00"),
            starting_cash=D("1000000.00"),
        )

        portfolio.apply_buy("ABC", 5, D("100.00"))

        with self.assertRaises(ValueError):
            portfolio.apply_sell("ABC", 10, D("100.00"))


if __name__ == "__main__":
    unittest.main()