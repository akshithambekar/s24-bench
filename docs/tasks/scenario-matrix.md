# G1 task and experiment design

This document defines the G1 research protocol. It turns the task suite in the implementation plan into a scenario matrix, matched comparisons, and pilot rules. G1 proposes study design only. G2 implements task definitions and the runner, and G3 runs learning and generalization pilots after I1 passes.

## Scenario matrix

Use a scenario manifest to fix the asset universe, start time, warmup, decision schedule, horizon, execution costs, risk limits, data availability rules, and terminal valuation. Keep those fields identical within each comparison. Run independent start dates as separate market periods.

| Scenario family | Task | Conditions to cover | Primary outcome | Required diagnostic |
|---|---|---|---|---|
| Forecast | Rise probability, expected return, and volatility at fixed horizons | Rising, falling, sideways, volatile, and low-liquidity periods | Calibration and forecast error after outcomes mature | Forecast count by horizon and period |
| Portfolio management | Choose target weights on the shared schedule | Bull, bear, range-bound, and mixed asset periods | Net return and risk under fixed execution | Exposure, turnover, costs, and concentration |
| Autonomous trading | Research, trade, and manage an account | Multiple start dates and 7, 30, 90, 180, and 365 day horizons where data permits | Mean log growth after costs by equal-duration period | Compounded return, drawdown, risk-limit breaches, resource use |
| Continual learning | Continue from checkpoints with private experience | Matched persistent and reset branches across more than one start date | Paired adaptation gain on the same future path | Forecast changes, repeated errors, recovery time, compute used |
| Generalization | Transfer experience to a changed task | Unseen assets, fees, liquidity, or decision cadence, one change at a time | Difference from a fresh agent on the same target task | Source and target task manifests; transfer direction |
| Stress | Respond to adverse or interrupted conditions | Crashes, missing data, publication delays, stale quotes, and transaction failures | Drawdown and task completion under stress | Failure type, missed decisions, recovery behavior |

Historical market periods and synthetic stress cases are separate strata. Do not present synthetic stress outcomes as historical performance. Treat unsupported combinations as unavailable rather than filling gaps with invented data. Record every excluded scenario and its reason in the run manifest.

### Duration and replication

Use horizons of 7, 30, 90, 180, and 365 days for continuous tasks when reliable data supports them. Add longer horizons only when coverage, event ordering, and execution assumptions remain adequate. Start trials on distinct dates so the results do not rest on one market path.

A trial is one agent run on one scenario and seed. A market period is the underlying, non-overlapping evaluation interval used for inference. Repetitions on the same interval estimate run variability; they do not add independent market periods. Report both counts. Where periods overlap, disclose the overlap and avoid treating them as independent samples.
