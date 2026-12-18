# Benchmark contract

This document defines the proposed contract for an agent run. It describes the
events and evidence that a runner and an independent grader need to exchange.
The shared example in [Shared example run](shared-example.md) shows one decision
through final valuation.

## Run records

Each run records the following information:

| Record | Required fields |
| --- | --- |
| Scenario | Asset universe, starting account, calendar, warmup, decision cadence, horizons, limits, costs, and valuation rule |
| Observation | Asset, event time, availability time, source, units, precision, and values |
| Tool exchange | Request ID, simulation time, typed arguments, result or error, and resource use |
| Decision | Agent and episode IDs, decision time, deadline, action, and optional public summary |
| Execution | Order ID, eligibility time, status, quantity, price, fees, rejection reason, and resulting balances |
| Checkpoint | Event offset, clock, account, pending orders, workspace snapshot, random state, and remaining budgets |
| Run manifest | Provider, model revision when available, agent code, prompts, tool schemas, seeds, data hashes, and specification hash |
| Result | Task, horizon, trial, completion status, metrics, sample counts, uncertainty, and supporting event IDs |

Record the decision before the runner reveals later prices. The environment
advances the clock and processes eligible orders after the decision. The grader
reconstructs the account from the manifest, market data, and recorded actions.

## Decision lifecycle

1. The runner opens a decision at simulation time T and provides the task,
   account, and remaining budget.
2. The agent queries tools and may run experiments. Every response uses only
   information available by T.
3. The agent submits an action or waits. The runner records the action before
   revealing later prices.
4. The environment advances time, processes eligible orders, and reports fills,
   costs, and balances.
5. The runner records events and checkpoints. The agent can use outcomes only
   after they become available.
6. The grader independently reconstructs the episode and calculates its score.

## Independent grading

The grader rebuilds cash, positions, fees, and equity from the event log and
source prices. It does not use simulator accounting functions or agent-reported
profit. It reports failed and incomplete runs in the declared sample counts.

For autonomous trading, the proposed primary ranking is mean log growth after
costs across equal-duration periods, with equal weight per period and fixed risk
limits. Aggregate repeated trials within each period first. Publish compounded
returns alongside the ranking. A2 must define zero-equity, incomplete-run, tie,
undefined-ratio, and insufficient-sample handling before official results.

## Rules that A2 must settle

The following details remain open until dependent workstreams accept the same
contract:

- event ordering, price and quantity precision, rounding, and missing data
- retries, timeouts, budget exhaustion, and partial failures
- order eligibility, partial fills, and terminal valuation
- score handling for zero equity, incomplete runs, ties, and small samples

Record a specification hash in each run manifest. A change to tools, datasets,
or frozen rules creates a new hash. Compare results only when their hashes are
compatible.
