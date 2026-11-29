import unittest

from app.patterns.strategies import (StrictCapacityStrategy, WaitlistStrategy,
                                     get_strategy)


class StrategyTests(unittest.TestCase):
    event = {"capacity": 2}

    def test_waitlist_strategy(self):
        s = WaitlistStrategy()
        self.assertEqual(s.decide(self.event, 1), "confirmed")
        self.assertEqual(s.decide(self.event, 2), "waitlisted")

    def test_strict_strategy(self):
        s = StrictCapacityStrategy()
        self.assertEqual(s.decide(self.event, 1), "confirmed")
        self.assertEqual(s.decide(self.event, 2), "rejected")

    def test_get_strategy_returns_right_class(self):
        self.assertIsInstance(get_strategy("waitlist"), WaitlistStrategy)
        self.assertIsInstance(get_strategy("strict"), StrictCapacityStrategy)

    def test_unknown_strategy(self):
        with self.assertRaises(ValueError):
            get_strategy("vip-only")


if __name__ == "__main__":
    unittest.main()
