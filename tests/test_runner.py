import json
import tempfile
import unittest
from pathlib import Path

from s24bench.contracts import decode_event
from s24bench.runner import run


class RunnerTest(unittest.TestCase):
    def setUp(self):
        source = Path(__file__).parent / "fixtures/pilot.jsonl"
        self.events = list(map(decode_event, source.read_text().splitlines()))
        self.bars = [e.bar for e in self.events]
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "checkpoint"
        self.calls = []

    def decide(self, time, history, account):
        self.assertTrue(all(b.available <= time for b in history))
        self.calls.append(time)
        return self.events[len(history)].action

    def settle(self, account, action, bar, key):
        event = self.events[self.bars.index(bar)]
        self.assertEqual((event.action, event.request_id), (action, key))
        return event

    def test_restart(self):
        def crash(*args):
            raise InterruptedError
        with self.assertRaises(InterruptedError):
            run(self.bars, self.decide, self.path, settle=crash)
        for _ in range(2):
            self.assertEqual(run(self.bars, self.decide, self.path, settle=self.settle), self.events)
        self.assertEqual(self.calls, [b.time for b in self.bars])
        with self.assertRaises(ValueError):
            run(self.bars[:-1], self.decide, self.path, settle=self.settle)

    def test_timeout(self):
        def timeout(*args):
            raise TimeoutError
        with self.assertRaises(TimeoutError):
            run(self.bars, timeout, self.path, settle=self.settle)
        self.assertEqual(json.loads(self.path.read_text())["status"], "incomplete")

    def test_task_boundaries(self):
        from s24bench.tasks import Task
        forecast = Task("forecast", 2)
        with self.assertRaises(ValueError):
            forecast.brier(.75, self.bars, self.bars[1].time)
        self.assertEqual(forecast.brier(.75, self.bars, self.bars[1].available), .0625)
        with self.assertRaises(ValueError):
            Task("allocation", 1).validate(self.events[0].action)
