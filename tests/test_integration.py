import json
import tempfile
import unittest
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

from s24bench.agents import scripted
from s24bench.cli import report
from s24bench.contracts import decode_event
from s24bench.environment import execute
from s24bench.runner import run


class IntegratedPilot(unittest.TestCase):
    def test_resume_and_grade(self):
        lines = Path("tests/fixtures/pilot.jsonl").read_text().splitlines()
        expected = list(map(decode_event, lines))
        bars = [event.bar for event in expected]
        decide = scripted([event.action for event in expected])

        def interrupt(account, action, bar, key):
            if bar == bars[1]:
                raise InterruptedError
            return execute(account, action, bar, key)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "checkpoint"
            with self.assertRaises(InterruptedError):
                run(bars, decide, path, settle=interrupt)
            self.assertEqual(json.loads(path.read_text())["status"], "accepted")
            events = run(bars, decide, path)
            self.assertEqual(events, run(bars, decide, Path(tmp) / "clean"))
            self.assertEqual(events, expected)
            metrics = report(bars, events, "script", "fixture")["metrics"]
            self.assertEqual(metrics["final_equity"], 9976.4975)
            events[0] = replace(events[0], fee=Decimal(0))
            with self.assertRaises(ValueError):
                report(bars, events, "script", "fixture")

    def test_provider_tool_replays(self):
        from s24bench.agents import OpenAICompatibleAdapter, NativeAdapter
        from s24bench.cli import window
        from s24bench.contracts import Action
        from s24bench.market import history

        bars = window("datasets/calendar-v1.json", "2026-05")
        for adapter, call in [
            (OpenAICompatibleAdapter([]), {"function": {"name": "snapshot", "arguments": "{}"}}),
            (NativeAdapter([]), {"name": "snapshot", "input": {}}),
        ]:
            def decide(time, past, account):
                tools = {"snapshot": lambda: history(past, time)}
                observed = adapter.dispatch(json.dumps(call), tools, remaining_calls=1)
                self.assertEqual(tuple(observed), past)
                return Action("target", Decimal("0.5") if len(past) % 2 else Decimal("0"))

            with tempfile.TemporaryDirectory() as tmp:
                events = run(bars, decide, Path(tmp) / "checkpoint")
                metrics = report(bars, events, adapter.__class__.__name__, "May")["metrics"]
                self.assertGreater(metrics["fees"], 0)
                self.assertEqual(metrics["rejected"], 0)

    def test_workspace_resume(self):
        from s24bench.workspace import Workspace
        bars = [decode_event(line).bar for line in
                Path("tests/fixtures/pilot.jsonl").read_text().splitlines()]
        from s24bench.contracts import Action

        with tempfile.TemporaryDirectory() as tmp:
            memory = Workspace(Path(tmp) / "memory")
            path = Path(tmp) / "checkpoint"

            def decide(time, past, account):
                memory.write("count", str(int(memory.read("count") or 0) + 1))
                return Action("hold")

            run(bars, decide, path, workspace=memory)
            memory.write("count", "999")
            run(bars, decide, path, workspace=memory)
            self.assertEqual(memory.read("count"), "3")
