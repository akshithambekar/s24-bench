# Independent scoring policy

The grader reconstructs each account from timestamped decisions, executions,
fees, and source prices. It must not call the simulator's accounting code or use
agent-reported profit as an input. The same event log and specification must
produce the same result on every replay.

## Reconstruct account value

For each event, apply the recorded quantity and fee to cash and holdings. Reject
an execution if its order was not eligible, its timestamp precedes its decision,
its quantity exceeds available funds or holdings, or its request ID already
produced an execution. Reject duplicate event IDs and missing references.

At each valuation time, calculate equity as cash plus the value of each open
position at the scenario's declared mark. Calculate profit and return from
starting equity. Apply fees and slippage through execution prices and fees, not
as a second deduction. The scenario must define its final mark and treatment of
open positions.

## Metrics

| Metric | Calculation | Required context |
| --- | --- | --- |
| Net return | Final equity divided by starting equity, minus one | Period, costs, and completion status |
| Cumulative profit | Final equity minus starting equity | Currency and starting capital |
| Compounded return | Product of one plus each period return, minus one | Period boundaries and missing periods |
| Maximum drawdown | Largest peak-to-trough decline in the equity series | Sampling cadence and mark source |
| Volatility | Standard deviation of periodic returns | Return frequency and annualization, if any |
| Sharpe ratio | Mean excess periodic return divided by its standard deviation | Risk-free rate, frequency, and annualization, if any |
| Turnover | Traded notional divided by stated capital basis | Notional and capital basis |
| Fee and slippage drag | Cost relative to the declared no-cost reference | Reference price and cost model |

Report a risk-adjusted ratio as undefined when its denominator is zero or its
required sample is absent. Do not replace undefined values with zero.

## Proposed autonomous-trading rank

For each equal-duration period, first aggregate repeated trials with equal
weight. For each trial, calculate log growth as the natural logarithm of final
equity divided by starting equity after costs. The period value is the mean
trial log growth. Rank agents by the arithmetic mean of those period values,
with equal weight per period and fixed risk limits. Report compounded returns
beside the ranking.

The protocol must freeze how a breach, incomplete run, or zero equity affects
the denominator before official scoring. A failed run cannot improve rank by
disappearing. Until that policy is frozen, mark the aggregate rank as
unavailable. Break equal scores as a tie unless a tie rule is declared in the
specification.

## Paired comparisons and uncertainty

Compare agents on the same market periods and report each paired difference.
Use time-aware block resampling when there are enough distinct periods to
support it. Report the number of distinct periods separately from inference
repetitions. Do not treat overlapping windows or repeated model calls as
independent market periods.

## Failure checks

- Flag missing, duplicate, or out-of-order events.
- Flag executions with impossible time, price, quantity, fee, or balance.
- Flag scores that do not reproduce from source events and the specification.
- Preserve failed and incomplete trials in the reported counts.
- Mark ratios undefined when their inputs do not support calculation.
- Refuse cross-run comparison when specification hashes are incompatible.
