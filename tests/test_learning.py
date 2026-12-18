import unittest
from decimal import Decimal

from s24bench.contracts import Account
from s24bench.market import load_daily
from s24bench.tasks.learning import Checkpoint, matched_learning


class LearningPilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bars = load_daily("datasets/calendar-v1.json")

    def test_matched_branches_and_transfer_use_real_bars(self):
        train, future, transfer = self.bars[0:20], self.bars[20:35], self.bars[35:50]
        checkpoint = Checkpoint(Account(Decimal("10000"), Decimal("0")), train[-1].available,
                                {"notes": "train only"})
        result = matched_learning(train, future, checkpoint, transfer)
        self.assertEqual(len(result["persistent"]["events"]), len(future))
        self.assertEqual(len(result["reset"]["events"]), len(future))
        self.assertEqual(result["persistent"]["events"][0].bar, future[0])
        self.assertEqual(result["checkpoint"]["account"], checkpoint.account)
        self.assertEqual(result["persistent"]["memory_hash"] != result["reset"]["memory_hash"], True)
        self.assertEqual(result["paired_return_difference"],
                         result["persistent"]["net_return"] - result["reset"]["net_return"])
        self.assertEqual(len(result["transfer"]["learned"]["events"]), len(transfer))

    def test_delayed_publication(self):
        from dataclasses import replace
        delayed = replace(self.bars[1], available=self.bars[2].time + 1)
        with self.assertRaises(ValueError):
            matched_learning([self.bars[0], delayed], self.bars[2:5])

    def test_rejects_nonmatching_boundaries_and_missing_samples(self):
        with self.assertRaises(ValueError):
            matched_learning(self.bars[:1], self.bars[1:2])
        bad = Checkpoint(Account(), self.bars[2].available, {})
        with self.assertRaises(ValueError):
            matched_learning(self.bars[:2], self.bars[2:4], bad)
        with self.assertRaises(ValueError):
            matched_learning(self.bars[:4], self.bars[3:6])


if __name__ == "__main__":
    unittest.main()
