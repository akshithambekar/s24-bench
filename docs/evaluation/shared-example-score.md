# Independent score for the shared example

This score independently reconstructs the shared SOL/USDC example from its
starting account, order, fill, fee, rejection, hold, and marks. Values below use
the example's stated decimal arithmetic.

## Reconstruct the account

The agent starts with 10,000 USDC and 0 SOL. The buy order requests 10 SOL at
the next open of 100 USDC per SOL. Adverse slippage of 10 basis points gives a
fill price of 100.10 USDC. The executed value is 1,001 USDC, and the fee at 25
basis points is 2.5025 USDC.

| Event | Cash (USDC) | SOL | Check |
| --- | ---: | ---: | --- |
| Start | 10,000 | 0 | Starting equity is 10,000 USDC |
| Buy 10 SOL | 8,996.4975 | 10 | Debit 1,001 USDC value plus 2.5025 fee |
| Sell 11 SOL | 8,996.4975 | 10 | Reject because 11 SOL exceeds holdings |
| Hold | 8,996.4975 | 10 | No order and no balance change |

The rejected sell has no fill and no fee. The hold has no execution event. At
the final mark of 98 USDC per SOL, equity is:

```text
8,996.4975 + (10 × 98) = 9,976.4975 USDC
```

## Expected metrics

| Metric | Expected value | Derivation |
| --- | ---: | --- |
| Final equity | 9,976.4975 USDC | Cash plus 10 SOL marked at 98 USDC |
| Net profit | −23.5025 USDC | Final equity minus 10,000 USDC starting equity |
| Net return | −0.235025% | −23.5025 divided by 10,000 |
| Fee paid | 2.5025 USDC | 1,001 × 0.0025 |
| Turnover | 10.01% | 1,001 executed notional divided by 10,000 starting equity |
| Peak marked equity | 10,046.4975 USDC | Cash plus 10 SOL at the 105 USDC mark |
| Peak-to-final drawdown | 0.6968% | (10,046.4975 − 9,976.4975) divided by 10,046.4975 |

The two supplied marks do not define a return frequency or risk-free rate, so a
Sharpe ratio is undefined. They also do not support an annualized return. If
this single trial is the only trial in one equal-duration period, its mean log
growth is approximately −0.002353. One period is not enough to support a
general claim about an agent.

The 105 USDC mark is an intermediate value. It is not the final score. Do not
deduct the fee or slippage again because both already appear in the buy debit
and fill price.

## Failure cases the grader must reject or flag

| Corruption | Expected grader response |
| --- | --- |
| Record a fill for the 11 SOL sell | Reject the execution because holdings are only 10 SOL |
| Charge a fee on the rejected sell | Flag the fee because the order has no execution |
| Replay the buy request ID and add another fill | Reject the duplicate execution |
| Move the buy fill before its decision or eligibility time | Flag the impossible event order |
| Change the fee but keep the reported final equity | Recompute equity and flag the mismatch |
| Omit the rejected order or hold from the event log | Flag the missing action when the decision record references it |
| Omit the final mark | Mark final equity and net return unavailable; do not rank the incomplete run |

The grader must report event counts and completion status with the score. A
missing event or invalid balance must not improve a run's rank by removing a
loss from the calculation.
