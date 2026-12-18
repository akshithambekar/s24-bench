"""Deterministic matched learning and transfer pilots on historical bars."""
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
import json

from s24bench.contracts import Account, Action
from s24bench.environment import execute


@dataclass(frozen=True)
class Checkpoint:
    """Common portfolio and private memory copied into paired branches."""
    account: Account
    time: int
    memory: dict


def _memory_hash(memory):
    return sha256(json.dumps(memory, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _learn_threshold(bars):
    if len(bars) < 2:
        raise ValueError("training needs at least two historical bars")
    changes = [(b.close - a.close) / a.close for a, b in zip(bars, bars[1:])]
    return sum(changes, Decimal(0)) / Decimal(len(changes))


def _run_branch(bars, starting, threshold, memory):
    account = starting
    events, equity_path = [], []
    previous_return = None
    for bar in bars:
        rising = previous_return is not None and previous_return > threshold
        action = Action("target", Decimal(1) if rising else Decimal(0))
        event = execute(account, action, bar, str(bar.time))
        account = event.account
        events.append(event)
        equity_path.append(event.equity)
        previous_return = (bar.close - bar.open) / bar.open
    start_equity = starting.cash + starting.sol * bars[0].open
    peak = start_equity
    drawdown = Decimal(0)
    for equity in equity_path:
        peak = max(peak, equity)
        drawdown = max(drawdown, (peak - equity) / peak)
    return {
        "events": events,
        "final_equity": account.cash + account.sol * bars[-1].close,
        "net_return": (account.cash + account.sol * bars[-1].close - start_equity) / start_equity,
        "max_drawdown": drawdown,
        "fees": sum((event.fee for event in events), Decimal(0)),
        "memory_hash": _memory_hash(memory),
    }


def matched_learning(train_bars, future_bars, checkpoint=None, transfer_bars=None):
    """Compare persistent learned threshold with a fresh reset branch.

    Both branches start from an identical account and memory snapshot. The
    persistent policy uses a threshold estimated only from train_bars; the
    reset policy uses zero. An optional later segment reports transfer using
    the already learned threshold against a fresh zero-threshold reference.
    """
    train_bars, future_bars = tuple(train_bars), tuple(future_bars)
    if len(train_bars) < 2 or not future_bars:
        raise ValueError("training and future historical samples are required")
    if transfer_bars is not None:
        transfer_bars = tuple(transfer_bars)
    sequence = train_bars + future_bars + (transfer_bars or ())
    if any(a.available > b.time for a, b in zip(sequence, sequence[1:])):
        raise ValueError("A previous outcome was unavailable at decision time")
    checkpoint = checkpoint or Checkpoint(Account(), train_bars[-1].available, {})
    if checkpoint.time != train_bars[-1].available:
        raise ValueError("checkpoint time must match training boundary")
    left, right = deepcopy(checkpoint), deepcopy(checkpoint)
    if left.account != right.account or left.memory != right.memory:
        raise ValueError("matched branches do not share an identical checkpoint")
    threshold = _learn_threshold(train_bars)
    persistent_memory = dict(left.memory)
    persistent_memory["learned_threshold"] = str(threshold)
    persistent = _run_branch(future_bars, left.account, threshold, persistent_memory)
    reset = _run_branch(future_bars, right.account, Decimal(0), {})
    result = {
        "checkpoint": {"time": checkpoint.time, "account": checkpoint.account,
                       "memory_hash": _memory_hash(checkpoint.memory)},
        "learned_threshold": threshold,
        "persistent": persistent,
        "reset": reset,
        "paired_return_difference": persistent["net_return"] - reset["net_return"],
    }
    if transfer_bars is not None:
        if not transfer_bars or transfer_bars[0].time <= future_bars[-1].time:
            raise ValueError("transfer segment must follow evaluation segment")
        learned = _run_branch(transfer_bars, persistent["events"][-1].account,
                              threshold, persistent_memory)
        fresh = _run_branch(transfer_bars, persistent["events"][-1].account,
                            Decimal(0), {})
        result["transfer"] = {
            "learned": learned,
            "fresh": fresh,
            "paired_return_difference": learned["net_return"] - fresh["net_return"],
        }
    return result
