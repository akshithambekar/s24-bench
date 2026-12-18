"""Run and verify one frozen SOL window using a deterministic control."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from s24bench.agents import scripted
from s24bench.contracts import Action, decode_event, encode
from s24bench.evaluation import grade
from s24bench.market import load_daily
from s24bench.runner import run


def window(dataset, month):
    bars = [b for b in load_daily(dataset)
            if datetime.fromtimestamp(b.time, timezone.utc).strftime("%Y-%m") == month]
    if not bars or any(b.time != a.available for a, b in zip(bars, bars[1:])):
        raise ValueError("Expected a continuous monthly sample")
    return bars


def report(bars, events, model, scenario):
    digest = hashlib.sha256(json.dumps(list(map(encode, bars))).encode()).hexdigest()
    return {"manifest": {"model": model, "scenario": scenario, "trials": 1,
                         "periods": 1, "bars_sha256": digest},
            "events": [json.loads(encode(e)) for e in events],
            "metrics": grade(events, bars)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["run", "verify"])
    parser.add_argument("output", type=Path)
    parser.add_argument("--dataset", type=Path, default=Path("datasets/calendar-v1.json"))
    parser.add_argument("--month", default="2026-05")
    args = parser.parse_args()
    bars = window(args.dataset, args.month)
    actions = [Action("target", Decimal("0.25"))] + [Action("hold")] * (len(bars) - 1)
    model = "fixed-entry-25"
    if args.command == "run":
        checkpoint = args.output.with_name(args.output.name + ".checkpoint")
        events = run(bars, scripted(actions), checkpoint, identity=model)
        result = report(bars, events, model, args.month)
        with args.output.open("x") as out:
            json.dump(result, out, indent=2)
    else:
        result = json.loads(args.output.read_text())
        events = [decode_event(json.dumps(e)) for e in result["events"]]
        if [e.action for e in events] != actions or result != report(bars, events, model, args.month):
            raise ValueError("Report mismatch")
    print(json.dumps(result["metrics"]))


if __name__ == "__main__":
    main()
