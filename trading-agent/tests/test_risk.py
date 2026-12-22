import unittest
from app.risk import position_size


class RiskTests(unittest.TestCase):
    def test_risk_limit(self):
        self.assertEqual(position_size(100, 95, 10, 1000), 2)

    def test_notional_limit(self):
        self.assertEqual(position_size(100, 90, 1000, 250), 2)

    def test_invalid_inputs(self):
        self.assertEqual(position_size(0, 95, 10, 1000), 0)
        self.assertEqual(position_size(100, 100, 10, 1000), 0)


if __name__ == "__main__":
    unittest.main()
