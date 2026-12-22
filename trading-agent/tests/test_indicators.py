import unittest
import pandas as pd
from app.indicators import ema, rsi


class IndicatorTests(unittest.TestCase):
    def test_ema(self):
        values = ema(pd.Series([1, 2, 3, 4, 5]), 3)
        self.assertEqual(len(values), 5)
        self.assertGreater(values.iloc[-1], values.iloc[0])

    def test_rsi_range(self):
        values = rsi(pd.Series(range(1, 40)))
        self.assertTrue(((values >= 0) & (values <= 100)).all())


if __name__ == "__main__":
    unittest.main()
