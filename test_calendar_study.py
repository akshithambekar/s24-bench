import unittest

from benchmark.calendar_study import build_windows, evaluate, load, rule


class CalendarTest(unittest.TestCase):
    def test_date_windows_and_missing_day(self):
        windows = load()
        rows = [r for w in windows.values() for r in w]
        self.assertEqual(build_windows(rows), windows)
        with self.assertRaisesRegex(ValueError, "Incomplete candles"):
            build_windows(rows[1:])

    def test_baseline_uses_same_simulator_costs_and_is_deterministic(self):
        for window in load().values():
            decisions = lambda obs: {"decision": rule(obs)}
            result = evaluate(window, decisions)
            self.assertEqual(result, evaluate(window, decisions))
            self.assertEqual(len(result["ledger"]), 21)
            self.assertTrue(any(x["fill_result"]["fee"] > 0 for x in result["ledger"]))
            for i, x in enumerate(result["ledger"]):
                self.assertEqual(x["observation"]["bars"], [r[1:] for r in window[i:i+7]])
                self.assertEqual(x["fill_result"]["time"], window[i+7][0])
                self.assertIn(x["decision"]["percent"], (0, 25))
            self.assertGreaterEqual(result["max_drawdown"], 0)

    def test_checkpoint_resume_and_provider_failure(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from benchmark.calendar_study import export, load_checkpoint, run
        from benchmark.__main__ import MODELS
        model = MODELS[0]
        def mock(requested, obs, **kw):
            self.assertEqual(requested, model)
            self.assertEqual(kw, {"attempts": 1, "strategy": "Trend"})
            return {"model": model, "cost": 0, "provider": "test-fixture", "decision": rule(obs)}

        with TemporaryDirectory() as temp:
            cp = Path(temp) / "checkpoint.json"
            windows = load()
            self.assertEqual(run(cp, [model], windows, mock, 5)[0], 5)
            old_rows = next(iter(load_checkpoint(cp)["ledgers"].values()))
            self.assertEqual(len(old_rows), 5)
            self.assertEqual(export(cp, windows)["coverage"][model]["completed"], 0)
            self.assertEqual(run(cp, [model], windows, mock, 16)[0], 16)
            out = export(cp, windows)
            self.assertEqual(len(out["models"]), 5)
            self.assertEqual(out["coverage"][model], {"planned": 9, "completed": 1})
            self.assertEqual(out["runs"][f"{model}/2026-05/trial-1"]["ledger"][:5], old_rows)
            def rate_limit(*args, **kwargs):
                raise SystemExit("Daily quota exhausted")
            self.assertEqual(run(cp, [model], windows, rate_limit, 2), (1, "Daily quota exhausted"))
            self.assertEqual(export(cp, windows)["failures"][0]["day"], 1)
