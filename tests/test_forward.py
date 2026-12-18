import tempfile
import unittest
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

from s24bench.contracts import Action, Bar
from s24bench.runner.forward import PaperSchedule


class ForwardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.now = 99
        self.open_db = lambda: PaperSchedule(Path(tmp.name) / "run.db", [100, 200],
                                             clock=lambda: self.now)
        self.db = self.open_db()
        self.buy = Action("buy", Decimal(1))
        self.bar = Bar(100, Decimal(100), Decimal(101), 200)

    def test_durable_before_outcome(self):
        self.assertEqual(self.db.submit(100, self.buy), "accepted")
        db = self.open_db()
        self.assertEqual(db.receipts()[0]["recorded"], 99)
        self.assertEqual(db.submit(100, self.buy), "accepted")
        with self.assertRaises(ValueError):
            db.submit(100, Action("hold"))
        with self.assertRaises(ValueError):
            db.ingest(self.bar)
        self.now = 200
        event = db.ingest(self.bar)
        self.assertEqual(event.account.sol, 1)
        self.assertEqual(self.open_db().ingest(self.bar), event)
        with self.assertRaises(ValueError):
            db.ingest(replace(self.bar, close=Decimal(99)))

    def test_outage_and_missed_deadlines(self):
        self.now = 300
        self.assertEqual(self.db.submit(100, self.buy), "missed")
        later = replace(self.bar, time=200, available=300)
        with self.assertRaises(ValueError):
            self.db.ingest(later)
        self.assertEqual(self.db.ingest(self.bar).status, "held")
        self.assertEqual(self.db.ingest(later).account.cash, 10000)
        self.assertEqual([r["status"] for r in self.db.receipts()], ["missed"] * 2)
