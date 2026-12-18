"""Task-specific output validation and delayed forecast scoring."""
from dataclasses import dataclass
from math import isfinite

from s24bench.contracts import Action
from .learning import Checkpoint, matched_learning


@dataclass(frozen=True)
class Task:
    name: str
    horizon: int

    def __post_init__(self):
        if self.name not in {"forecast", "allocation", "trading", "continual",
                             "generalization", "stress"} or self.horizon < 1:
            raise ValueError("Invalid task")

    def validate(self, value):
        if self.name == "forecast":
            if not isfinite(value) or not 0 <= value <= 1:
                raise ValueError("Expected a probability")
        elif not isinstance(value, Action) or (
            self.name == "allocation" and value.side not in ("target", "hold")
        ):
            raise ValueError("Invalid trading decision")
        return value

    def brier(self, probability, bars, as_of):
        if self.name != "forecast" or len(bars) < self.horizon:
            raise ValueError("No mature forecast")
        end = bars[self.horizon - 1]
        if end.available > as_of:
            raise ValueError("Outcome unavailable")
        return (self.validate(probability) - int(end.close > bars[0].open)) ** 2
