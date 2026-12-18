"""Reconstruct pilot events from trusted bars and recorded actions."""
from decimal import Decimal

from s24bench.contracts import Account, Event
from s24bench.environment import execute

INITIAL_EQUITY = Decimal("10000")


def grade(events: list[Event], bars: list) -> dict:
    """Verify a complete event ledger and return JSON-ready performance metrics."""
    if len(events) != len(bars) or not events:
        raise ValueError("Incomplete run")
    account = Account()
    equity = INITIAL_EQUITY
    peak = equity
    max_drawdown = Decimal(0)
    fees = Decimal(0)
    rejected = 0
    for event, bar in zip(events, bars):
        if event.bar != bar or event.request_id != str(bar.time):
            raise ValueError("Event does not match trusted bar")
        expected = execute(account, event.action, bar, event.request_id)
        if event != expected:
            raise ValueError("Event does not match replay")
        if event.account != expected.account:
            raise ValueError("Account chain mismatch")
        account = expected.account
        equity = account.cash + account.sol * bar.close
        if event.equity != equity:
            raise ValueError("Equity mismatch")
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, (peak - equity) / peak)
        fees += event.fee
        rejected += event.status == "rejected"
    return {
        "net_return": float((equity - INITIAL_EQUITY) / INITIAL_EQUITY),
        "max_drawdown": float(max_drawdown),
        "final_equity": float(equity),
        "fees": float(fees),
        "rejected": rejected,
    }
