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

## Matched comparisons

At each checkpoint, create branches from one verified snapshot. Copy the account, pending orders, simulation clock, remaining budgets, random state, and workspace state required by the comparison. Give paired branches the same future observations, schedule, execution model, resource limits, and evaluation window. Save the snapshot and branch ancestry in the manifest.

| Comparison | Change in the treatment branch | Keep equal | Estimate |
|---|---|---|---|
| Persistent vs reset | Clear private memory, prior messages, and research artifacts | Account, clock, pending orders, budget, future path, model and prompt | Persistent minus reset net return over the shared future window, in percentage points |
| Adaptive vs frozen | Allow strategy updates in one branch; hold the saved strategy fixed in the other | Checkpoint, account, market path, costs, and resources | Adaptive minus frozen outcome, paired by checkpoint and period |
| Experienced vs fresh | Transfer permitted knowledge to one agent; start the control without it | Target task, capital, future path, rules, model, and budget | Experienced minus fresh performance on the target task |
| Retention | Reintroduce a previously encountered regime on a distinct date | Checkpoint protocol, task rules, capital, and exposure limits | Change in behavior and performance relative to a fresh or reset control |

Define the contents of transferred experience before each run. Name whether it includes memory, code, learned predictors, or account history. Do not transfer hidden test outcomes or future market data. If the branches differ in anything beyond the listed intervention, record the difference and do not call the comparison causal.

Calculate adaptation gain as the persistent branch's net return minus the reset branch's net return on the same future interval. Report paired differences, including negative values. Also report forecast quality changes, repeated errors, recovery time, risk-limit breaches, and resource use. A later profit increase alone does not establish learning.

For portfolio references, run cash, buy-and-hold, fixed allocation, equal weight, seeded random allocation, momentum, mean reversion, and volatility targeting with the same dates, costs, and account constraints. Report exposure-matched comparisons as retrospective diagnostics because realized exposure is not known when a strategy starts. Keep non-LLM references outside the LLM leaderboard.

## Pilot and analysis rules

Keep pilots separate from official evaluation. Use development scenarios with known manifests to check event order, checkpoint restoration, branch equality, accounting, and output completeness. Use the pilot to estimate variance and expose protocol faults, not to select favorable market intervals or tune leaderboard rules against test outcomes.

Before an official run, freeze and hash the scenario list, start dates, task details, model and prompt settings, costs, risk limits, resource budgets, reference strategies, missing-data handling, and score definition. Keep held-out periods and task details private during evaluation. Historical prices may have appeared in model pretraining, so disclose that limitation.

Include every started trial in the denominator. Mark outages, incomplete runs, and missed deadlines with explicit statuses. Do not drop failed runs or let a failure improve rank by disappearing. Define zero-equity handling, incomplete-run treatment, ties, undefined ratios, and minimum sample requirements before scoring. Preserve negative outcomes.

For autonomous trading, pilot a ranking based on mean log growth after costs, with equal weight per equal-duration market period and fixed risk limits. Aggregate repetitions within each period before computing the across-period score. Report compounded returns beside the ranking. Report paired differences over common periods and use time-aware block resampling when the history supports it. State the number of distinct periods separately from the number of trial repetitions. Do not make strong claims from short histories or heavily overlapping windows.

Advance from pilot to official study only after the shared checkpoint restores all required state, matched branches receive identical future inputs, the independent grader reconstructs outcomes, and missing or failed runs remain visible in the report. If any condition fails, fix the protocol or implementation and repeat the pilot under a new manifest hash.

Forward paper trading is a separate study. Record timestamped decisions before ingesting later outcomes, use simulated funds, and preserve missed deadlines. Do not combine forward results with historical scores.
