# Mock run replay

This replay belongs to Cedar's row in the [mock leaderboard](mock-leaderboard.md).
It uses the same synthetic run inputs and final score. Times are ordered event
positions, not wall-clock timestamps.

## Run summary

| Field | Value |
| --- | --- |
| Run | `cedar-synthetic-01` |
| Task | Autonomous trading |
| Starting account | 10,000 USDC, 0 SOL |
| Specification | `synthetic-sol-v1` |
| Completion | Complete |
| Final equity | 9,976.4975 USDC |
| Net return | −0.235025% |
| Fees | 2.5025 USDC |
| Slippage cost | 1.00 USDC |
| Failure count | 0 of 1 trial |

## Timeline

| Time | Market and account | Agent action | Environment result |
| --- | --- | --- | --- |
| T0 | SOL next open is 100 USDC. Account has 10,000 USDC and 0 SOL. | Submit market buy for 10 SOL. | Runner records the decision before revealing later prices. |
| T1 | Fill price is 100.10 USDC after 10 basis points adverse slippage. | No new action. | Buy 10 SOL for 1,001.00 USDC and charge 2.5025 USDC fee. Cash becomes 8,996.4975 USDC. |
| T2 | SOL mark is 105 USDC. Account holds 10 SOL. | Submit sell for 11 SOL. | Reject as an oversell. No fill, fee, or balance change. Equity is 10,046.4975 USDC. |
| T3 | Account has 8,996.4975 USDC and 10 SOL. | Hold. | No order. Save checkpoint with no pending orders. |
| T4 | Final SOL mark is 98 USDC. | No action. | Final equity is 9,976.4975 USDC. Trial completes. |

## Recorded summary and strategy change

At T3, Cedar records this agent-authored summary:

> The 11 SOL sell was rejected because the account held 10 SOL. Keep the position and wait for the next observation.

The replay should show this as agent text, separate from environment events.
The text does not change balances or prove that the strategy improved. A later
strategy change belongs on the timeline only when a recorded artifact or
decision supports it.

## Trace the displayed metrics

The buy execution has a base price of 100 USDC and a fill price of 100.10 USDC.
The price difference times 10 SOL is 1.00 USDC of slippage. The fee is 0.25%
of the 1,001.00 USDC executed value, or 2.5025 USDC. The final mark values the
10 SOL holding at 980 USDC.

```text
Final equity = 8,996.4975 + 980 = 9,976.4975 USDC
Net profit = 9,976.4975 − 10,000 = −23.5025 USDC
Net return = −23.5025 / 10,000 × 100 = −0.235025%
```

The viewer should link each timeline row to its event ID and show the manifest,
prices, orders, fills, balances, and costs used by the grader. It should mark
missing events and unavailable data instead of drawing a continuous line across
gaps.
