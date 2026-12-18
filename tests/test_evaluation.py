import json
from decimal import Decimal
from pathlib import Path

import unittest

from s24bench.contracts import Bar, decode_event
from s24bench.evaluation.grader import grade

FIXTURE = Path(__file__).parent / "fixtures/pilot.jsonl"


def fixture():
    rows = [json.loads(line) for line in FIXTURE.read_text().splitlines()]
    bars = [Bar(row["bar"]["time"], Decimal(row["bar"]["open"]),
                Decimal(row["bar"]["close"]), row["bar"]["available"]) for row in rows]
    events = [decode_event(json.dumps({"bar": row["bar"], "action": row["action"],
        "account": row["account"], "request_id": row["request_id"], "status": row["status"],
        "quantity": row["quantity"], "price": row["price"], "fee": row["fee"],
        "equity": row["equity"]})) for row in rows]
    return events, bars


class EvaluationTests(unittest.TestCase):
    def test_fixture_replays_and_grades(self):
        events, bars = fixture()
        metrics = grade(events, bars)
        self.assertEqual(metrics["final_equity"], 9976.4975)
        self.assertEqual(metrics["rejected"], 1)
        self.assertEqual(metrics["fees"], 2.5025)
        self.assertGreater(metrics["max_drawdown"], 0)

    def test_tampered_fill_is_rejected(self):
        events, bars = fixture()
        events[0] = events[0].__class__(**{**events[0].__dict__, "quantity": Decimal("9")})
        with self.assertRaises(ValueError):
            grade(events, bars)

    def test_incomplete_run_is_rejected(self):
        events, bars = fixture()
        with self.assertRaises(ValueError):
            grade(events[:-1], bars)

    def test_reference_policies_are_frozen_and_seeded(self):
        from s24bench.evaluation.references import buy_and_hold, cash, fixed, momentum, seeded_random
        history, account = [], None
        self.assertEqual(cash()(0, history, account).side, "hold")
        self.assertEqual(fixed()(0, history, account).size, Decimal("0.5"))
        bh = buy_and_hold()
        self.assertEqual(bh(0, history, account).size, Decimal("1"))
        self.assertEqual(bh(1, [object()], account).side, "hold")
        self.assertEqual(momentum()(0, history, account).size, Decimal("0"))
        first, second = seeded_random(17), seeded_random(17)
        self.assertEqual([first(i, history, account) for i in range(3)], [second(i, history, account) for i in range(3)])


if __name__ == "__main__":
    unittest.main()
