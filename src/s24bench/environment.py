"""Deterministic spot execution rules for the historical pilot."""
from decimal import Decimal, ROUND_DOWN

from s24bench.contracts import Account, Action, Event

FEE_RATE = Decimal("0.0025")
SLIPPAGE = Decimal("0.001")
QUANTITY = Decimal("0.00000001")


def execute(account: Account, action: Action, bar, request_id: str) -> Event:
    """Apply one action at the bar open and value the resulting account at close."""
    quantity = Decimal(0)
    price = Decimal(0)
    fee = Decimal(0)
    status = "held"
    open_price = bar.open
    if action.side == "buy":
        quantity = action.size
    elif action.side == "sell":
        quantity = -action.size
    elif action.side == "target":
        desired = (account.cash + account.sol * open_price) * action.size / open_price
        quantity = (desired - account.sol).copy_abs().quantize(QUANTITY, rounding=ROUND_DOWN)
        if desired < account.sol:
            quantity = -quantity
        if quantity > 0:
            quantity = min(quantity, (account.cash / (open_price * (1 + SLIPPAGE + FEE_RATE))).quantize(QUANTITY, rounding=ROUND_DOWN))
    if quantity:
        price = open_price * (1 + SLIPPAGE if quantity > 0 else 1 - SLIPPAGE)
        fee = abs(quantity) * price * FEE_RATE
        cash = account.cash - quantity * price - fee
        sol = account.sol + quantity
        if cash < 0 or sol < 0:
            quantity = price = fee = Decimal(0)
            status = "rejected"
        else:
            status = "filled"
            account = Account(cash, sol)
    equity = account.cash + account.sol * bar.close
    return Event(request_id, bar, action, account, status, quantity, price, fee, equity)
