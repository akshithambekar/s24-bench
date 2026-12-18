"""Deterministic, frozen reference policies for pilot comparisons."""
from decimal import Decimal
import random

from s24bench.contracts import Action


class Reference:
    """Produce one long-only allocation action from information seen so far."""
    def __init__(self, name: str, seed: int = 0):
        if name not in {"cash", "fixed", "buy-and-hold", "momentum", "random"}:
            raise ValueError("Unknown reference policy")
        self.name = name
        self.rng = random.Random(seed)
        self.started = False

    def __call__(self, time: int, history: list, account) -> Action:
        if self.name == "cash":
            return Action("hold")
        if self.name == "buy-and-hold":
            if not self.started:
                self.started = True
                return Action("target", Decimal("1"))
            return Action("hold")
        if self.name == "fixed":
            return Action("target", Decimal("0.5"))
        if self.name == "momentum":
            rising = len(history) >= 2 and history[-1].close > history[-2].close
            return Action("target", Decimal("1") if rising else Decimal("0"))
        return Action("target", Decimal(str(self.rng.random())))


def cash():
    return Reference("cash")


def fixed():
    return Reference("fixed")


def buy_and_hold():
    return Reference("buy-and-hold")


def momentum():
    return Reference("momentum")


def seeded_random(seed: int):
    return Reference("random", seed)
