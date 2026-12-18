import json
import tempfile
import unittest
from pathlib import Path

from s24bench.market import history, load_daily


class MarketTests(unittest.TestCase):
    def test_future_mutation_cannot_change_past_history(self):
        bars = load_daily(Path(__file__).parents[1] / "datasets/calendar-v1.json")
        decision = bars[10].time
        before = history(bars, decision)
        mutated = list(bars)
        future = bars[11]
        mutated[11] = type(future)(future.time, future.open * 9, future.close * 9, future.available)
        self.assertEqual(before, history(mutated, decision))
        self.assertTrue(all(bar.time < decision and bar.available <= decision for bar in before))

    def test_loads_sorted_and_available_one_day_later(self):
        bars = load_daily(Path(__file__).parents[1] / "datasets/calendar-v1.json")
        self.assertEqual(sorted(bars, key=lambda bar: bar.time), bars)
        self.assertTrue(all(bar.available == bar.time + 86400 for bar in bars))

    def test_history_excludes_unfinished_and_delayed_bars(self):
        from s24bench.contracts import Bar
        from decimal import Decimal
        bars = [Bar(10, Decimal("1"), Decimal("1"), 20), Bar(20, Decimal("2"), Decimal("2"), 30)]
        self.assertEqual((bars[0],), history(bars, 20))
        self.assertEqual((bars[0],), history(bars, 25))


if __name__ == "__main__":
    unittest.main()
