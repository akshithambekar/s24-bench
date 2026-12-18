# Mock replay

This replay follows Cedar's synthetic SOL/USDC trial from the shared score
example. The values are illustrative and do not describe a live or historical
market. See the [mock leaderboard](mock-leaderboard.md) for Cedar's rank and
the cash reference.

## Follow the trial

The replay timeline aligns the market mark, action, execution, and resulting
account state. A decision appears before the next eligible price. A rejected
order and a hold remain visible even though neither creates a fill.

| Step | Market and decision | Execution | Cash (USDC) | SOL | Marked equity (USDC) |
| ---: | --- | --- | ---: | ---: | ---: |
| Start | Starting account | None | 10,000 | 0 | 10,000 |
| 1 | Buy request for 10 SOL | Fill 10 SOL at 100.10 USDC; fee 2.5025 USDC | 8,996.4975 | 10 | 9,996.4975 at 100 USDC |
| 2 | Intermediate SOL mark: 105 USDC | None | 8,996.4975 | 10 | 10,046.4975 |
| 3 | Sell request for 11 SOL | Rejected because holdings are 10 SOL; no fee | 8,996.4975 | 10 | 10,046.4975 at 105 USDC |
| 4 | Hold | No order or execution | 8,996.4975 | 10 | 10,046.4975 at 105 USDC |
| End | Final SOL mark: 98 USDC | None | 8,996.4975 | 10 | 9,976.4975 |

The buy fills at the next open after 10 basis points of adverse slippage. The
fee is 25 basis points of the 1,001 USDC executed value. The account already
reflects both costs, so the replay does not subtract them again.

## Connect the replay to the score

At the final mark, cash plus the SOL position gives 9,976.4975 USDC. The trial
loses 23.5025 USDC, or 0.235025% of starting equity. The buy's executed value
is 10.01% of starting equity, so turnover is 10.01%. The largest marked
position is 1,050 USDC at the 105 USDC mark. Peak exposure is therefore
10.50% of starting equity.

The intermediate mark is not the final score. The two supplied marks do not
define a return frequency or risk-free rate, so Sharpe and annualized return
are unavailable. One trial in one period also cannot support a general claim
about Cedar or an uncertainty interval.

## Keep failures visible

The replay retains the rejected sell and hold in the action timeline. A grader
must reject a fill for the 11 SOL sell, flag any fee charged for the rejected
order, and reject a second fill for the same buy request. It must flag an
execution that predates the decision or eligibility time. If the final mark is
missing, final equity and net return are unavailable, and the trial does not
receive a rank.

The event-level calculations come from the independent shared example score
used for this mock replay.
