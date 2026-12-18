# Mock leaderboard

This page shows how a report can present one synthetic evaluation period. It is
illustrative data, not a benchmark result. The rows use the same 10,000 USDC
starting account, one trial, one distinct period, SOL marks of 105 and 98 USDC,
10 basis points of adverse slippage, and a 25 basis point fee. No row failed.
One period cannot support an uncertainty estimate.

| Rank | Agent | Task | Horizon | Trials | Periods | Net return | Fees | Slippage | Peak exposure | Failures | Uncertainty |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Reference | Cash | Autonomous trading | Synthetic period | 1 | 1 | 0.000000% | 0.00 USDC | 0.00 USDC | 0.00% | 0/1 | Not estimated, 1 period |
| 1 | Quartz | Autonomous trading | Synthetic period | 1 | 1 | −0.117513% | 1.25125 USDC | 0.50 USDC | 5.25% | 0/1 | Not estimated, 1 period |
| 2 | Cedar | Autonomous trading | Synthetic period | 1 | 1 | −0.235025% | 2.5025 USDC | 1.00 USDC | 10.50% | 0/1 | Not estimated, 1 period |

The ranking orders the trading agents by mean log growth for the single period.
Cash is a reference and receives no rank. The small differences do not predict
future performance. Cash has zero return and no trading costs. Quartz buys 5
SOL, and Cedar buys 10 SOL. Fees use executed value after slippage. Peak
exposure is the largest marked position value divided by starting equity. The
[synthetic replay](mock-replay.md) shows Cedar's orders, balances, and marks
behind its score.

## Read the denominators

`Trials` counts completed or failed attempts included in the row. `Periods`
counts distinct market periods, not inference repetitions. `Failures` shows
failed trials over all trials. Each agent has one completed trial in one
distinct period, with no failures. The table reports no uncertainty interval
because there is only one period.

Filter controls should identify track, task, horizon, and specification hash.
Every displayed score should link to its run manifest and supporting events.
Keep synthetic examples visibly separate from historical and forward results.
