# Execution and accounting examples

These examples give C2 a shared set of hand-calculated cases. They describe proposed behavior for the synthetic SOL/USDC market. They do not claim that the current benchmark implements these rules.

## Shared example rules

- The account starts with 10,000 USDC and no SOL.
- The account uses long-only spot trading. It cannot borrow cash or SOL.
- Market orders execute at the next eligible open.
- Apply 10 basis points of adverse slippage to the open. A buy pays above the open, and a sell receives below it.
- Charge a 25 basis point fee on executed notional, using the slipped execution price.
- Use decimal arithmetic. Keep full precision in these examples and round only for display.
- A rejected order changes no balances, positions, fees, or equity.
- A hold submits no order and changes no state.
- Mark open positions at the supplied market price. Equity equals cash plus marked position value.

## Buy, mark, and close the scenario

The agent submits a market buy for 10 SOL before the next open, which is $100 per SOL. The fill applies 10 basis points of adverse slippage.

| Step | Calculation | Cash (USDC) | SOL | Equity (USDC) |
|---|---|---:|---:|---:|
| Start | 10,000 USDC; no position | 10,000.0000 | 0 | 10,000.0000 |
| Buy fill | Fill price = 100 × 1.001 = 100.10; notional = 10 × 100.10 = 1,001.00; fee = 1,001 × 0.0025 = 2.5025 | 8,996.4975 | 10 | 9,997.4975 |
| Mark at $105 | Position value = 10 × 105 = 1,050 | 8,996.4975 | 10 | 10,046.4975 |
| Mark at $98 | Position value = 10 × 98 = 980 | 8,996.4975 | 10 | 9,976.4975 |

At the $98 mark, the position has a $21 unrealized loss against its $100.10 execution price. The account also paid a $2.5025 entry fee. Its total equity is $23.5025 below the starting balance.

The last mark does not close the position. If the scenario ends here, report closing equity of 9,976.4975 USDC and an open holding of 10 SOL. Do not add a hypothetical exit fee or slippage.
