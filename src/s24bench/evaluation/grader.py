"""Reconstruct pilot events from trusted bars and recorded actions."""
from decimal import Decimal, ROUND_DOWN

from s24bench.contracts import Account

INITIAL_EQUITY = Decimal("10000")
FEE_RATE = Decimal("0.0025")
SLIPPAGE = Decimal("0.001")
QUANTITY = Decimal("0.00000001")


def grade(events: list, bars: list) -> dict:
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
        quantity = Decimal(0)
        price = fee = Decimal(0)
        status = "held"
        action = event.action
        if action.side == "buy":
            quantity = action.size
        elif action.side == "sell":
            quantity = -action.size
        elif action.side == "target":
            desired = (account.cash + account.sol * bar.open) * action.size / bar.open
            quantity = abs(desired - account.sol).quantize(QUANTITY, rounding=ROUND_DOWN)
            if desired < account.sol:
                quantity = -quantity
            if quantity > 0:
                cap = account.cash / (bar.open * (1 + SLIPPAGE) * (1 + FEE_RATE))
                quantity = min(quantity, cap.quantize(QUANTITY, rounding=ROUND_DOWN))
        next_account = account
        if quantity:
            price = bar.open * (1 + SLIPPAGE if quantity > 0 else 1 - SLIPPAGE)
            fee = abs(quantity) * price * FEE_RATE
            cash, sol = account.cash - quantity * price - fee, account.sol + quantity
            if cash < 0 or sol < 0:
                quantity = price = fee = Decimal(0)
                status = "rejected"
            else:
                status = "filled"
                next_account = Account(cash, sol)
        if (event.status, event.quantity, event.price, event.fee, event.account) != (
            status, quantity, price, fee, next_account
        ):
            raise ValueError("Event does not match replay")
        account = next_account
        equity = account.cash + account.sol * bar.close
        if event.equity != equity:
            raise ValueError("Equity mismatch")
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, (peak - equity) / peak)
        fees += fee
        rejected += status == "rejected"
    return {
        "net_return": float((equity - INITIAL_EQUITY) / INITIAL_EQUITY),
        "max_drawdown": float(max_drawdown),
        "final_equity": float(equity),
        "fees": float(fees),
        "rejected": rejected,
    }
