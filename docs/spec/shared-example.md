# Shared example run

This synthetic SOL/USDC run shows a decision, an executed buy, an invalid sell,
a hold, a checkpoint, and the final score. It uses no external market data.

## Scenario

| Field | Value |
| --- | --- |
| Starting cash | 10,000 USDC |
| Starting SOL | 0 SOL |
| Decision | Buy 10 SOL at the next open |
| Next open | 100 USDC per SOL |
| Adverse slippage | 10 basis points |
| Fee | 25 basis points of executed value |
| Later marks | 105 USDC, then 98 USDC per SOL |

For this example, adverse slippage raises the buy price by 0.10%. The buy fills
at 100.10 USDC per SOL. The fee is 0.25% of the executed value. A2 still needs
to freeze general rounding and order eligibility rules.

## Decision and execution

At the first decision, the account has 10,000 USDC and no SOL. The agent submits
a market buy for 10 SOL. The environment fills it at the next open.

| Calculation | Amount |
| --- | ---: |
| Fill price | 100 × (1 + 0.001) = 100.10 USDC per SOL |
| Executed value | 10 × 100.10 = 1,001.00 USDC |
| Fee | 1,001.00 × 0.0025 = 2.5025 USDC |
| Cash debit | 1,001.00 + 2.5025 = 1,003.5025 USDC |
| Cash after fill | 10,000 − 1,003.5025 = 8,996.4975 USDC |
| SOL after fill | 10 SOL |

At the next decision, the agent submits a sell for 11 SOL. The account holds
only 10 SOL, so the environment rejects the order as an oversell. The rejection
does not change cash or holdings and incurs no fee.

The agent then submits a hold. A hold creates no order and changes no balance.

## Checkpoint and valuation

After the hold, the runner saves a checkpoint. It records the event offset,
simulation time, 8,996.4975 USDC cash, 10 SOL, pending orders, workspace
snapshot, random state, and remaining budgets. The pending-order list is empty.

At the first mark, SOL is worth 105 USDC. Equity is:

```text
8,996.4975 + (10 × 105) = 10,046.4975 USDC
```

At the final mark, SOL is worth 98 USDC. The agent still holds 10 SOL, so final
equity is:

```text
8,996.4975 + (10 × 98) = 9,976.4975 USDC
```

The starting equity was 10,000 USDC. Net profit is −23.5025 USDC, and net
return is −0.235025%. The score uses the final mark and includes the entry fee
and adverse slippage through the fill price. The intermediate rise to 105 does
not change final equity.

## Expected event checks

| Event | Expected result |
| --- | --- |
| Buy 10 SOL | Fill 10 SOL at 100.10 USDC per SOL; charge 2.5025 USDC fee |
| Sell 11 SOL | Reject for insufficient SOL; balances unchanged; no fee |
| Hold | No order; balances unchanged |
| Checkpoint | Save the post-hold account and run state |
| Final valuation | 9,976.4975 USDC equity; −23.5025 USDC net profit; −0.235025% return |

This example fixes its arithmetic for shared fixtures. It does not settle
general rules for precision, rounding, rejected-order errors, or other fill
models. A2 must resolve those rules before implementation and official runs.
