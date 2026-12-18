"""Immutable inputs and outputs for the single-asset historical pilot."""
from dataclasses import dataclass, asdict
from decimal import Decimal
from typing import Literal
import json


@dataclass(frozen=True)
class Bar:
    time: int
    open: Decimal
    close: Decimal
    available: int

    def __post_init__(self):
        if self.available <= self.time or any(
            not p.is_finite() or p <= 0 for p in (self.open, self.close)
        ):
            raise ValueError("Invalid market bar")


@dataclass(frozen=True)
class Account:
    cash: Decimal = Decimal("10000")
    sol: Decimal = Decimal("0")

    def __post_init__(self):
        if any(not n.is_finite() or n < 0 for n in (self.cash, self.sol)):
            raise ValueError("Invalid account")


@dataclass(frozen=True)
class Action:
    side: Literal["buy", "sell", "hold", "target"]
    size: Decimal = Decimal("0")

    def __post_init__(self):
        if self.side not in ("buy", "sell", "hold", "target"):
            raise ValueError("Unknown side")
        if not self.size.is_finite() or self.size < 0:
            raise ValueError("Invalid size")
        if self.side == "target" and self.size > 1:
            raise ValueError("Target exceeds equity")
        if (self.side == "hold" and self.size) or (self.side in ("buy", "sell") and not self.size):
            raise ValueError("Invalid quantity")


@dataclass(frozen=True)
class Event:
    request_id: str
    bar: Bar
    action: Action
    account: Account
    status: Literal["filled", "rejected", "held"]
    quantity: Decimal
    price: Decimal
    fee: Decimal
    equity: Decimal


def encode(record):
    return json.dumps(asdict(record), sort_keys=True, default=str, allow_nan=False)


def decode_event(raw):
    data = json.loads(raw)
    bar = data.pop("bar")
    for key in ("open", "close"):
        bar[key] = Decimal(bar[key])
    action = data.pop("action")
    account = data.pop("account")
    for key in ("quantity", "price", "fee", "equity"):
        data[key] = Decimal(data[key])
    return Event(bar=Bar(**bar), action=Action(action["side"], Decimal(action["size"])),
                 account=Account(**{k: Decimal(v) for k, v in account.items()}), **data)
