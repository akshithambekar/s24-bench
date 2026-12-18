import unittest

from s24bench.cli import window
from s24bench.evaluation.frozen import fit, study

DATASET = "datasets/calendar-v1.json"


class FrozenTest(unittest.TestCase):
    def test_no_overlap(self):
        bars = window(DATASET, "2026-05")
        model = fit(bars)
        with self.assertRaises(ValueError):
            model(bars[-1].time, [], None)
        with self.assertRaises(ValueError):
            fit(bars[:3] + bars[4:])

    def test_repeatable(self):
        result = study(DATASET)
        self.assertEqual(result, study(DATASET))
        self.assertEqual(set(result["periods"]), {"2026-06", "2026-07"})
