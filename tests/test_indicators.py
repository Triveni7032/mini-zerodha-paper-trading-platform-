import unittest

from app.engine.indicators import (
    SlidingWindowSMA,
    ema,
    sliding_window_max,
    sliding_window_min,
    sma,
    trend_signal,
)


class IndicatorTests(unittest.TestCase):

    def test_sliding_sma(self):
        values = [10, 20, 30, 40]

        result = sma(values, 3)

        self.assertEqual(
            result,
            [None, None, 20.0, 30.0],
        )

    def test_streaming_sma(self):
        indicator = SlidingWindowSMA(3)

        self.assertIsNone(indicator.update(10))
        self.assertIsNone(indicator.update(20))
        self.assertEqual(indicator.update(30), 20.0)
        self.assertEqual(indicator.update(40), 30.0)

    def test_ema(self):
        values = [10, 20, 30, 40]

        result = ema(values, 3)

        self.assertEqual(result[0], None)
        self.assertEqual(result[1], None)
        self.assertEqual(result[2], 20.0)
        self.assertEqual(result[3], 30.0)

    def test_sliding_window_max(self):
        values = [1, 3, 2, 5, 4]

        result = sliding_window_max(values, 3)

        self.assertEqual(
            result,
            [None, None, 3, 5, 5],
        )

    def test_sliding_window_min(self):
        values = [5, 2, 4, 1, 3]

        result = sliding_window_min(values, 3)

        self.assertEqual(
            result,
            [None, None, 2, 1, 1],
        )

    def test_trend_signal(self):
        closes = list(range(1, 51))

        result = trend_signal(
            closes,
            short=5,
            long=10,
        )

        self.assertEqual(
            result,
            "Uptrend (short average above long)",
        )

    def test_not_enough_data(self):
        closes = [10, 11, 12]

        result = trend_signal(
            closes,
            short=5,
            long=10,
        )

        self.assertEqual(
            result,
            "Not enough data",
        )


if __name__ == "__main__":
    unittest.main()