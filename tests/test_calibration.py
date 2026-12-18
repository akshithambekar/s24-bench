"""Offline synthetic calibration checks; not evidence of real-world accuracy."""

import unittest

from s24bench.calibration import compare_quotes


class SyntheticQuoteCalibrationTests(unittest.TestCase):
    def test_exact_timestamp_and_size_comparison(self):
        fills = [{"time": 100, "size": "1", "price": "100.10"},
                 {"time": 200, "size": "2", "price": "99.90"}]
        synthetic_quotes = [{"time": 100, "size": "1", "price": "100", "source": "synthetic"},
                            {"time": 201, "size": "2", "price": "99", "source": "synthetic"}]
        report = compare_quotes(fills, synthetic_quotes)
        self.assertEqual((report["matched"], report["unmatched"]), (1, 1))
        self.assertEqual(report["mean_absolute_price_error"], "0.10")
        self.assertFalse(report["comparisons"][1]["matched"])

    def test_no_silent_timestamp_truncation_or_invalid_price(self):
        row = {"time": 1, "size": "1", "price": "100"}
        for bad in [dict(row, time=1.9), dict(row, price="0"), dict(row, size="NaN")]:
            with self.assertRaises(ValueError):
                compare_quotes([row], [bad])

    def test_duplicate_quote_key_rejected(self):
        quotes = [{"time": 1, "size": "0.5", "price": "2"},
                  {"time": 1, "size": "0.50", "price": "3"}]
        with self.assertRaises(ValueError):
            compare_quotes([], quotes)


if __name__ == "__main__":
    unittest.main()
