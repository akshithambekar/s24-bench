import json
import os
import unittest
from unittest.mock import patch

from benchmark.__main__ import MODELS, ask, observe, run, step, validate
from benchmark.grade import baseline, grade


class TestBench(unittest.TestCase):
    def setUp(self):
        self.w = validate()["Rising"]

    def test_costs(self):
        b = baseline(self.w)
        last = b[-1]["state"]
        expected = 10000 * self.w[-1][-1] / (self.w[7][1] * 1.001 * 1.0025)
        self.assertAlmostEqual(last["equity"], expected)
        self.assertAlmostEqual(last["cash"], 0)
        sell = step(0, 1, [0, 100, 100, 100, 100], dict(action="sell", percent=25))
        self.assertAlmostEqual(sell["cash"], 25 * 0.9975)
        self.assertGreaterEqual(sell["sol"], 0)

    def test_risk(self):
        for a, n in [("buy", 26), ("sell", 5), ("buy", -1)]:
            r = step(10000, 0, self.w[7], dict(action=a, percent=n))
            self.assertTrue(r["blocked"])
            self.assertEqual(r["equity"], 10000)
        with self.assertRaises(ValueError):
            step(0, 0, self.w[7], dict(action="buy", percent=True))

    def test_timing(self):
        old = observe(self.w, 0, 10000, 0)
        self.w[7][1] *= 2
        self.assertEqual(old, observe(self.w, 0, 10000, 0))
        self.assertAlmostEqual(
            baseline(self.w)[0]["state"]["fill"], self.w[7][1] * 1.001
        )

    def test_tampering(self):
        events = baseline(self.w)
        events[2]["state"]["cash"] = 200
        with self.assertRaises(ValueError):
            grade(self.w, events, "Buy & hold")
        with self.assertRaises(ValueError):
            grade(self.w, events[:5], "Buy & hold")

    def test_key_required(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(SystemExit):
            run(False)

    def test_cost_guard(self):
        with (
            patch(
                "benchmark.__main__.get",
                return_value=dict(model=MODELS[0], usage=dict(cost=1)),
            ) as call,
            self.assertRaises(SystemExit),
        ):
            ask(MODELS[0], {})
        self.assertEqual(
            set(call.call_args.args[1]["provider"]["max_price"].values()), {0}
        )

    def test_model_guard(self):
        with patch("benchmark.__main__.get") as request, self.assertRaises(ValueError):
            ask("example/paid", {})
        request.assert_not_called()

    def test_response_retry(self):
        reply = {
            "model": MODELS[1],
            "usage": {"cost": 0, "total_tokens": 8},
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            dict(action="hold", percent=0, reason="Wait.")
                        )
                    }
                }
            ],
        }
        with (
            patch("benchmark.__main__.get", side_effect=[TimeoutError(), reply]),
            patch("benchmark.__main__.time.sleep"),
            patch("builtins.print"),
        ):
            result = ask(MODELS[1], {})
        self.assertEqual(result["attempts"], 2)
        self.assertEqual(result["cost"], 0)

    def test_missing_data(self):
        with (
            patch("benchmark.__main__.digest", return_value="corrupt"),
            self.assertRaises(ValueError),
        ):
            validate()

    def test_response_mismatch(self):
        with (
            patch(
                "benchmark.__main__.get",
                return_value={"usage": {"cost": 0}, "model": MODELS[2]},
            ),
            self.assertRaises(SystemExit),
        ):
            ask(MODELS[1], {})

    def test_tool_route(self):
        model = MODELS[-1]
        args = json.dumps(dict(action="hold", percent=0, reason="Wait"))
        call = {"function": {"name": "submit_order", "arguments": args}}
        result = dict(
            model=model,
            usage=dict(cost=0, total_tokens=23),
            choices=[dict(message=dict(tool_calls=[call]))],
        )
        with patch("benchmark.__main__.get", return_value=result) as req:
            self.assertEqual(
                ask(model, {}, strategy="Trend")["decision"]["action"], "hold"
            )
            self.assertEqual(
                req.call_args.args[1]["tools"][0]["function"]["name"], "submit_order"
            )
            self.assertIn(
                "trend following", req.call_args.args[1]["messages"][0]["content"]
            )

    def test_published(self):
        from pathlib import Path

        from benchmark.__main__ import DATA, digest, AGENTS, STRATEGIES

        report = json.loads(Path("site/public/results.json").read_text())
        self.assertEqual(report["sha256"], digest(DATA))
        self.assertEqual(DATA.read_bytes(), Path("site/public/v1.json").read_bytes())
        keys = {(r["model"], r["scenario"], r["rep"]) for r in report["runs"]}
        self.assertEqual(len(keys), len(report["runs"]))
        self.assertEqual(set(report["models"]), set(AGENTS))
        self.assertEqual(len(AGENTS), 15)
        self.assertEqual(report["strategies"], STRATEGIES)
        self.assertEqual(len(keys), 48)
        for r in report["runs"]:
            self.assertIn(r["model"], list(AGENTS) + ["Buy & hold"])
            self.assertEqual(r["rep"], 1)
            if r["model"] == "Buy & hold":
                self.assertEqual(r["events"], baseline(validate()[r["scenario"]]))
            metrics = grade(validate()[r["scenario"]], r["events"], r["model"])
            for k, v in metrics.items():
                self.assertEqual(v, r[k])
