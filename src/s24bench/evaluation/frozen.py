"""Offline logistic control. Fit on past daily returns once per study."""
import hashlib
import json
import math
import tempfile
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path

from s24bench.cli import report, window
from s24bench.contracts import Action, encode
from s24bench.runner import run


def feature(bar):
    return float(bar.close / bar.open - 1) * 100


@dataclass(frozen=True)
class LogisticControl:
    bias: float
    weight: float
    available: int
    training_hash: str

    def __call__(self, time, history, account):
        if time < self.available or any(b.available > time for b in history):
            raise ValueError("Future information")
        if not history:
            return Action("hold")
        score = self.bias + self.weight * feature(history[-1])
        return Action("target", Decimal(int(score > 0)))


def fit(bars):
    pairs = list(zip(bars, bars[1:]))
    if not pairs or any(a.available != b.time for a, b in pairs):
        raise ValueError("Training requires consecutive bars")
    samples = [(feature(a), int(b.close > b.open)) for a, b in pairs]
    bias = weight = 0.0
    for _ in range(100):
        errors = []
        for x, y in samples:
            score = max(-40, min(40, bias + weight * x))
            probability = 1 / (1 + math.exp(-score))
            errors.append((x, y - probability))
        bias += .01 * sum(e for x, e in errors) / len(samples)
        weight += .01 * sum(x * e for x, e in errors) / len(samples)
    digest = hashlib.sha256(json.dumps(list(map(encode, bars))).encode()).hexdigest()
    return LogisticControl(bias, weight, bars[-1].available, digest)


def study(dataset):
    model = fit(window(dataset, "2026-05"))
    results = {"model": asdict(model), "track": "reference", "periods": {}}
    with tempfile.TemporaryDirectory() as folder:
        for month in ("2026-06", "2026-07"):
            bars = window(dataset, month)
            events = run(bars, model, Path(folder) / month, identity=asdict(model))
            result = report(bars, events, "logistic-control", month)
            results["periods"][month] = {k: result[k] for k in ("manifest", "metrics")}
    return results


if __name__ == "__main__":
    print(json.dumps(study("datasets/calendar-v1.json"), sort_keys=True, indent=2))
