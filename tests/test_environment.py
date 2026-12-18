import unittest
from decimal import Decimal

from s24bench.contracts import Account, Action, Bar
from s24bench.environment import execute


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.bar = Bar(86400, Decimal("100"), Decimal("105"), 172800)

    def test_buy_matches_fixture_arithmetic(self):
        event = execute(Account(), Action("buy", Decimal("10")), self.bar, "buy-case")
        self.assertEqual(event.status, "filled")
        self.assertEqual(event.price, Decimal("100.100"))
        self.assertEqual(event.fee, Decimal("2.502500"))
        self.assertEqual(event.account.cash, Decimal("8996.497500"))
        self.assertEqual(event.equity, Decimal("10046.497500"))

    def test_oversell_rejected_without_costs(self):
        event = execute(Account(sol=Decimal("10")), Action("sell", Decimal("11")), self.bar, "sell-case")
        self.assertEqual((event.status, event.quantity, event.price, event.fee),
                         ("rejected", Decimal(0), Decimal(0), Decimal(0)))
        self.assertEqual(event.account.sol, Decimal("10"))

    def test_duplicate_request_does_not_execute_twice(self):
        action = Action("buy", Decimal("1"))
        first = execute(Account(), action, self.bar, "duplicate-case")
        second = execute(first.account, action, self.bar, "duplicate-case")
        self.assertEqual(first, second)

    def test_target_rounds_down_and_caps_buy_to_cash(self):
        event = execute(Account(), Action("target", Decimal("1")), self.bar, "target-case")
        self.assertLessEqual(event.account.cash, Decimal("0.000001"))
        self.assertEqual(event.quantity, Decimal("99.65097246"))


if __name__ == "__main__":
    unittest.main()
