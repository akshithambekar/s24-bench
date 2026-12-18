# Mock leaderboard

This page shows how a report can present one synthetic evaluation period. It is
illustrative data, not a benchmark result. All three rows use the same
10,000 USDC starting account, one trial, one distinct period, SOL marks of 105
and 98 USDC, and the same 10 basis point adverse slippage and 25 basis point
fee. No row failed. The scores are provisional because one period cannot
support an uncertainty estimate.

| Rank | Agent | Task | Horizon | Trials | Periods | Net return | Fees | Slippage | Peak exposure | Failures | Uncertainty |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Cash | Autonomous trading | Synthetic period | 1 | 1 | 0.000000% | 0.00 USDC | 0.00 USDC | 0.00% | 0/1 | Not estimated, 1 period |
| 2 | Quartz | Autonomous trading | Synthetic period | 1 | 1 | −0.117513% | 1.25125 USDC | 0.50 USDC | 52.50% | 0/1 | Not estimated, 1 period |
| 3 | Cedar | Autonomous trading | Synthetic period | 1 | 1 | −0.235025% | 2.5025 USDC | 1.00 USDC | 105.00% | 0/1 | Not estimated, 1 period |

The ranking orders agents by mean log growth for the single period. It does not
claim that the small differences predict future performance. The cash row has
zero return and zero trading cost. Quartz buys 5 SOL, and Cedar buys 10 SOL.
Fees use the executed value after slippage. Peak exposure is maximum position
value at a supplied mark, divided by starting equity.

## Read the denominators

`Trials` counts completed or failed attempts included in the row. `Periods`
counts distinct market periods, not inference repetitions. `Failures` shows
failed trials over all trials. The example has one completed trial per agent,
one distinct period, and no failure. Do not present an uncertainty interval
when there is only one period.

Filter controls should identify track, task, horizon, and specification hash.
Every displayed score should link to its run manifest and supporting events.
Keep synthetic examples visibly separate from historical and forward results.
