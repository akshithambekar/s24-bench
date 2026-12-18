"""Deterministic long-only spot execution for the pilot contract."""

from decimal import Decimal, ROUND_DOWN

from .contracts import Account, Action, Event

SLIPPAGE = Decimal("0.001")
FEE_RATE = Decimal("0.0025")
QUANTITY_STEP = Decimal("0.00000001")
_processed = {}


def execute(account, action, bar, request_id):
    """Apply one action at the bar open and mark the resulting account at close."""
    if not isinstance(account, Account) or not isinstance(action, Action):
        raise TypeError("account and action must use pilot contracts")
    if request_id in _processed:
        return _processed[request_id]

    status, quantity, price, fee = "held", Decimal(0), Decimal(0), Decimal(0)
    cash, sol = account.cash, account.sol
    side, size = action.side, action.size
    if side == "target":
        desired_sol = (cash + sol * bar.open) * size / bar.open
        delta = (desired_sol - sol).copy_abs().quantize(QUANTITY_STEP, rounding=ROUND_DOWN)
        side = "buy" if desired_sol > sol else "sell"
        if side == "buy":
            target_price = bar.open * (1 + SLIPPAGE)
            affordable = (cash / (target_price * (1 + FEE_RATE))).quantize(
                QUANTITY_STEP, rounding=ROUND_DOWN
            )
            delta = min(delta, affordable)
        size = delta
        if not size:
            side = "hold"

    if side in ("buy", "sell"):
        price = bar.open * (1 + SLIPPAGE if side == "buy" else 1 - SLIPPAGE)
        quantity = size if side == "buy" else -size
        fee = size * price * FEE_RATE
        if side == "buy" and size * price + fee > cash:
            status, quantity, price, fee = "rejected", Decimal(0), Decimal(0), Decimal(0)
        elif side == "sell" and size > sol:
            status, quantity, price, fee = "rejected", Decimal(0), Decimal(0), Decimal(0)
        else:
            status = "filled"
            cash += -size * price - fee if side == "buy" else size * price - fee
            sol += quantity

    updated = Account(cash=cash, sol=sol)
    event = Event(request_id=request_id, bar=bar, action=action, account=updated,
                  status=status, quantity=quantity, price=price, fee=fee,
                  equity=cash + sol * bar.close)
    _processed[request_id] = event
    return event
