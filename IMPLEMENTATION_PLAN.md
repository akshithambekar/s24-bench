# s24 Bench implementation plan

**Status** — Proposed rebuild. The paths, commands, and interfaces below describe planned work.

Can an autonomous LLM agent discover a profitable trading strategy, execute it under realistic constraints, learn from mistakes, and transfer what it learns to unfamiliar markets?

The benchmark must answer that question even if every current model loses money. Give agents the tools to investigate markets and choose their own strategies. Keep the environment, resource limits, and grading rules independent of the model. Preserve the published study as an archive and keep its results separate from the new benchmark.

## Parallel delivery map

Each row is a work package that one contributor can own. Letters identify workstreams, and numbers identify handoffs within a stream. **Start the first group together.** Later packages can begin as soon as their listed dependencies pass. No team needs to wait for an entire group to finish.

| Package | Owner and deliverable | Requires | Ready when |
|---|---|---|---|
| A1 | Specification and shared examples | Start now | A paper walkthrough covers one decision, fill, checkpoint, and score |
| B1 | Market data inventory | Start now | Coverage, availability times, gaps, and usage rights are documented |
| C1 | Execution and accounting examples | Start now | Hand calculations cover fills, costs, rejections, and valuation |
| D1 | Independent scoring examples | Start now | Expected metrics and failure cases are calculated independently |
| E1 | Agent interface and provider survey | Start now | Two providers can represent the proposed tool exchange on paper |
| F1 | Workspace and sandbox design | Start now | Isolation rules, threat model, and resource tests are specified |
| G1 | Task and experimental design | Start now | Scenario matrix, matched comparisons, and pilot rules are specified |
| H1 | Report design | Start now | Mock leaderboard and replay show denominators, costs, and uncertainty |
| A2 | Freeze shared contracts and fixtures | A1, B1, C1, D1, E1, F1, G1 | Producers and consumers accept the same example run |
| B2 | Market clock and data access | A2 | Future-data mutation tests pass |
| C2 | Portfolio and execution engine | A2 | Accounting examples pass against fixture prices |
| D2 | Replay grader and references | A2 | Grader reconstructs the example and rejects tampering |
| E2 | Agent runtime and tool dispatch | A2 | Scripted agent and provider adapters pass the same exchange |
| F2 | Memory and isolated computation | A2 | State survives restart and stays private to each agent |
| G2 | Task definitions and runner | A2 | Scripted episodes resume without repeating actions |
| H2 | Results viewer | A2, H1 | Fixture results render and link to supporting events |
| I1 | End-to-end historical run | B2, C2, D2, E2, F2, G2 | A complete run survives interruption and independent replay |
| G3 | Learning and generalization pilots | I1 | Matched branches start from verified states and report paired results |
| H3 | Public report validation | I1, H2 | Displayed values match independently graded artifacts |
| B3 | Solana execution calibration | B2, C2 | Quote comparisons quantify simulation error |
| I2 | Forward paper trading | I1, G3 | Decisions are recorded before outcomes and missed deadlines remain visible |
| D3 | Optional ML references | I1, G3 | Frozen reference runs use the same test data and costs |

If staffing is limited, combine A with G and I, B with C, and E with F. Keep D independent of the simulator. H can work from fixtures until I1. The first usable research milestone is **I1**. B3 and D3 do not block it.

### Ownership and handoffs

Proposed paths are relative to `src/s24bench/` unless they begin with `/`, which denotes the repository root.

| Owner | Exclusive write scope | Handoff |
|---|---|---|
| A — Contracts | `contracts/`, `/docs/spec/`, `/tests/fixtures/` | Schemas, example events, public interfaces, compatibility checks |
| B — Market data | `market/`, `/datasets/` | Point-in-time observations and data manifests |
| C — Simulation | `environment/` | Validated orders, fills, balances, and account snapshots |
| D — Evaluation | `evaluation/` | Independently verified results, baselines, and uncertainty estimates |
| E — Agents | `agents/`, `tools/` | Provider adapters, agent loop, and tool registry |
| F — Learning infrastructure | `workspace/`, `sandbox/` | Private storage, execution limits, snapshots, and restoration |
| G — Research protocol | `tasks/`, `runner/`, `/scenarios/` | Task definitions, schedules, checkpoints, and experiment manifests |
| H — Reporting | `/site/`, `/docs/reporting/` | Artifact reader, leaderboard, replay, and downloads |
| I — Integration | `cli.py`, `/tests/integration/`, `/configs/`, root project files and CI | Runnable commands, integration tests, release and archive procedures |

Each owner maintains matching unit tests under `/tests/<component>/` and writes their design notes under `/docs/<component>/`. A owns shared fixtures. I coordinates dependency changes, root documentation, and CI. B owns quote data and calibration for B3. C implements any resulting changes to fill logic.

Use a separate branch or worktree for each package. Merge small, validated changes. Record the package ID, input fixture checksum, checks run, and missing dependencies in each handoff. For a shared contract change, A updates the schema and examples with the affected consumers before dependent work merges. Keep historical manifests immutable.

## A. Define the benchmark contract

Draw on [SWE-bench](https://www.swebench.com/) for independently verifiable tasks, [DeepSWE](https://www.together.ai/blog/deepswe) for agent interaction, [LIBERO](https://libero-project.github.io/main.html) for transfer and retention, and [Agent Market Arena](https://arxiv.org/abs/2510.11695) for continuous market evaluation.

### Shared example run

Use a small synthetic SOL/USDC market so every team can work offline. Include a completed candle, an unfinished candle, a delayed publication, an order, a fill, an invalid order, a hold, a checkpoint, and a final valuation. Provide expected tool responses, account states, and scores. Include corrupted examples for negative tests.

| Contract | Required information |
|---|---|
| Scenario | Asset universe, starting account, calendar, warmup, decision cadence, horizons, limits, costs, and valuation rule |
| Observation | Asset, event time, availability time, source, units, precision, and values |
| Tool exchange | Request ID, current simulation time, typed arguments, result or error, resource usage |
| Decision | Agent and episode IDs, decision time, deadline, action, and optional public summary |
| Execution | Order ID, eligibility time, status, quantity, price, fees, rejection reason, resulting balances |
| Checkpoint | Event offset, clock, account, pending orders, workspace snapshot, random state, remaining budgets |
| Run manifest | Model revision when available, provider, agent code, prompts, tool schemas, seeds, data and specification hashes |
| Result | Task, horizon, trial, completion status, metrics, sample counts, uncertainty, and supporting event IDs |

A2 settles time ordering, rounding, missing data, retries, timeouts, budget exhaustion, partial failures, and terminal valuation. Lock the initial rules before collecting official results. Changes to tools or datasets create a new specification checksum. Compare submissions only under compatible specifications.

### Decision lifecycle

1. The runner opens a decision at simulation time T and supplies the task, account, and remaining budget.
2. The agent queries tools, runs experiments, and updates its workspace. Every response respects T.
3. The agent submits a decision or waits. The runner records the decision before exposing later prices.
4. The environment advances time, executes eligible orders, and reports fills, costs, and balances.
5. The runner records events and checkpoints. The agent can learn from outcomes as they become observable.
6. The grader reconstructs the episode from the manifest, market data, and recorded actions.

## B. Build a market environment with multiple time horizons

Start with SOL/USDC, hourly and daily data, and a daily decision schedule. Keep market resolution independent of decision cadence. Add 1-minute, 5-minute, 15-minute, 4-hour, and weekly observations where coverage supports them. Allow a daily agent to inspect hourly history.

- Store snapshots in Parquet and query them with DuckDB. Record source, checksum, time zone, publication delay, revisions, and coverage gaps.
- Make the market clock the sole authority for data visibility. Return only completed bars and information available by the decision time. Apply the same restriction to aggregates, caches, Python, and backtests.
- Expand to BTC, ETH, other Solana assets, stablecoins, and assets with different liquidity profiles. Construct each asset universe from what was listed at the time, including assets later delisted.
- Add volume, liquidity, spreads, market depth, correlations, DEX activity, token flows, supply, announcements, and timestamped news when provenance permits. Mark unavailable capabilities explicitly.

**Verification.** Replace every future observation and confirm earlier tool responses remain identical. Test candle boundaries, delayed releases, corrections, missing periods, and assets that enter or leave the universe.

## C. Simulate trading and portfolio accounting

The environment alone updates balances, positions, pending orders, and the market clock. Begin with long-only spot trading. Support market orders and target portfolio weights. Specify how weights translate into trades, including rounding, fees, minimum order sizes, and exposure limits.

Execute decisions at the next eligible price. Record partial fills, rejected orders, delays, slippage, fees, realized and unrealized profit, and closing equity. Use decimal accounting and deterministic rounding. Define the treatment of open positions at the end of each scenario.

For B3, compare simulated fills with timestamped Solana pool observations and Jupiter quotes across order sizes. Add liquidity-dependent price impact, automated market maker swaps, routing, priority fees, transaction failures, and stale quotes as data permits. Introduce limit, stop, and scheduled orders only when the available observations resolve execution order. Publish the limitations of each fill model.

**Verification.** Check buy, sell, hold, rebalance, insufficient funds, duplicate submissions, stale quotes, and end-of-run valuation against hand-calculated cases. Replaying a request ID must never create another fill.

## D. Grade results independently

Reconstruct cash, positions, fees, and equity from recorded actions and source prices. Do not call the simulator's accounting functions or accept agent-reported profit. Flag missing events, duplicate fills, impossible timestamps, and inconsistent balances.

| Dimension | Measures |
|---|---|
| Profitability | Net compounded return, cumulative profit, annualized return where justified |
| Risk | Maximum drawdown, volatility, downside deviation, exposure |
| Risk-adjusted performance | Sharpe, Sortino, and Calmar ratios with disclosed assumptions |
| Market timing | Excess return over passive strategies and exposure-matched diagnostics |
| Forecasting | Directional accuracy, Brier score, calibration, forecast error |
| Adaptation | Paired return difference, transfer, retention, repeated mistakes |
| Execution | Rejections, turnover, fees, slippage, transaction cost drag |
| Robustness | Worst period, stress outcomes, failures, missed decisions |
| Efficiency | Tokens, inference cost, tool calls, compute time, storage |

For autonomous trading, pilot a ranking by mean log growth after costs across equal-duration periods with equal weight per period and fixed risk limits. Aggregate repeated trials within each period first. Report compounded returns alongside the ranking. Predefine how to handle zero equity, incomplete runs, ties, undefined ratios, and insufficient samples. A failed run must never improve rank by disappearing from the denominator.

Report paired differences across common market periods. Use time-aware block resampling when coverage supports it. Disclose the number of distinct periods separately from inference repetitions. Avoid strong conclusions from overlapping windows or short histories.

Run cash, buy-and-hold, fixed allocation, equal weight, seeded random allocation, momentum, mean reversion, and volatility targeting as references. Label comparisons matched using realized exposure as retrospective diagnostics. Later, train and freeze XGBoost, PPO, or other ML references using only prior data. Reuse verified results for identical specifications. **Only LLM agents compete on the main leaderboards.**

## E. Give agents a common runtime and toolkit

Keep trading strategy out of the system prompt. Provide the task objective, market rules, available tools, budgets, and output requirements. Support native adapters and OpenAI-compatible endpoints. Test tool exchange against a scripted agent before spending inference credits.

Maintain separate leaderboards for standardized agents using the same runtime and open agents using participant-defined LLM orchestration. Both obey the same scenario constraints. Record model identity, prompts, decoding settings, resource usage, and tool availability. Disclose provider differences that affect comparability.

| Tool group | Proposed interface | Owner of underlying behavior |
|---|---|---|
| Market research | `get_market_history`, `get_market_snapshot`, `get_asset_info`, `get_liquidity`, `get_onchain_metrics`, `get_news` | B |
| Analysis | `calculate_indicator`, `calculate_statistics`, `estimate_volatility`, `get_correlations`, `analyze_returns` | B |
| Research workspace | `run_python`, `run_backtest`, `save_artifact`, `list_artifacts` | F, using B data and C execution |
| Portfolio | `get_portfolio`, `get_trade_history`, `get_performance`, `get_risk_metrics` | C |
| Order preview | `estimate_order`, `simulate_order` | C, using current information only |
| Execution | `submit_order`, `set_target_allocation`, `cancel_order`, `get_open_orders`, `wait` | C and G |
| Memory | `write_memory`, `read_memory`, `search_memory`, `update_memory` | F |

Expose machine-readable schemas, typed errors, cost accounting, and capability discovery. Agents can use standard indicators such as moving averages, RSI, MACD, ATR, and Bollinger Bands or implement their own. A more capable agent can combine forecasts, volatility estimates, and regime detection in its workspace. Keep those research choices optional.

Enforce budgets for tokens, requests, tool calls, bytes returned, CPU, memory, storage, and decision deadlines. Distinguish provider outages from invalid agent actions. Log retries and charge resources according to the frozen protocol.

## F. Support continuous learning

Give each agent a private workspace for observations, beliefs, strategy code, experiments, predictive models, and notebooks. Preserve it across decisions and checkpoints within an evaluation. Reset it between independent trials unless the task explicitly tests transfer.

An agent could retrieve losing trades, suspect that its momentum strategy fails in sideways markets, test that idea against past prices, save a classifier, and change its next allocation. Measure whether that change helps on subsequent unseen observations. Allow the agent to discard the idea, too.

Use isolated containers or microVMs for Python. Restrict network access, mounted data, packages, execution time, memory, and storage. Deny access to credentials, other agents, the grader, and future data. Backtests run on an isolated account and cannot advance the official clock. Charge research against the agent's resource budget.

Keep underlying LLM weights fixed in the standardized track. Permit agents to update memory, code, and predictive components trained on available data. Reserve underlying weight updates for a separately disclosed future track with explicit data and compute rules.

**Verification.** Restore a checkpoint and compare artifact hashes, history, pending orders, and unused budgets. Confirm that a reset agent cannot recover private state through caches, prior messages, or workspace files. Test sandbox isolation and resource exhaustion before accepting external agents.

## G. Design the task suite and learning experiments

| Task | Agent responsibility | Main evidence |
|---|---|---|
| Forecasting | Predict probability of a rise, expected return, and volatility at specified horizons | Calibration and errors after each forecast matures |
| Portfolio management | Select target weights under deterministic execution | Return, risk, diversification, and turnover |
| Autonomous trading | Research, decide, execute, and manage the account | Net growth under fixed risk and resource limits |
| Continual learning | Retain knowledge and adapt over time | Matched persistent and reset trials |
| Generalization | Apply experience to unseen assets, costs, liquidity, and decision schedules | Transfer relative to fresh agents |
| Stress testing | Handle crashes, missing data, delays, and failed transactions | Drawdown, recovery, and operational failures |

### Separate time, experience, and market conditions

Measure continuous runs at 7, 30, 90, 180, and 365 days, then extend to multiple years where reliable history exists. Carry the account and workspace through checkpoints. Include initial losses in cumulative performance. Start additional trials on different dates to avoid attributing one favorable market path to learning.

At predetermined checkpoints, copy the current account, pending orders, clock, and remaining budget into matched branches. All branches receive the same future observations as time advances. Record precisely which historical tools and account records each branch may inspect.

| Comparison | Intervention | Question |
|---|---|---|
| Persistent vs reset | Clear private memory, prior messages, and research artifacts in one branch | Does retained experience help? |
| Adaptive vs frozen | Freeze a saved strategy where it can be executed unchanged | Do further strategy updates help? |
| Experienced vs fresh | Start both on the same new task with equal capital, transferring knowledge to one | Does experience transfer? |
| Familiar conditions after a change | Reintroduce a previously encountered market regime on different dates | Did the agent retain useful behavior? |

Calculate **adaptation gain** as the persistent branch's net return minus the reset branch's net return over the same future period, in percentage points. Report negative outcomes, repeated errors, recovery time, changes in forecast quality, and compute consumed. A later profit alone cannot establish learning.

### Protect the evaluation

- Use public historical scenarios for development and reproduction. Keep held-out periods and task details private during evaluation.
- In walk-forward experiments, make prior outcomes available only after they occur. Never revise earlier decisions. Historical data may have appeared in pretraining.
- In forward paper trading, commit timestamped decisions before subsequent market outcomes become available. Use simulated funds throughout.
- Predefine calendars, trial counts, risk limits, resource budgets, reference strategies, missing-data policies, and scoring before official runs. Keep pilot data separate.
- Cover rising, falling, sideways, volatile, and low-liquidity periods. Report synthetic stress scenarios separately from historical observations.

## H. Publish auditable results

Build the viewer from graded artifacts. Begin with static reports and add hosted storage when forward runs require it. Keep private evaluation material and credentials out of public downloads.

- **Leaderboard.** Filter by track, task, horizon, and specification. Show costs, exposure, uncertainty, failures, and distinct market periods.
- **Replay.** Align market prices, orders, fills, balances, tool calls, agent-authored summaries, and recorded strategy changes on one timeline.
- **Learning analysis.** Compare matched branches from their shared checkpoint. Show early losses, later performance, strategy changes, and resources spent.
- **Research access.** Publish permitted artifacts, dataset provenance, scoring rules, reproduction instructions, and a machine-readable results interface.

Verify desktop and mobile layouts. Trace each displayed metric to a result field and supporting events. Clearly mark unavailable data and separate forward results from historical scores.

## I. Integrate, verify, and operate

Use Python for the core, Pydantic and JSON Schema for interfaces, NumPy, Polars, and SciPy for analysis, and SQLite for local run state. Use pytest and Hypothesis for examples and invariants. The proposed viewer uses TypeScript, React, and Next.js. Add PostgreSQL and object storage only when hosted workloads require them.

### First integrated run

Use one synthetic scenario and one scripted agent before introducing external providers. Run an uninterrupted episode, then repeat it with a forced restart between order submission and settlement. Compare event IDs, fills, balances, workspace snapshots, and scores. Alter a fill and verify the grader rejects it. Repeat with a historical scenario and two LLM adapters.

Proposed command-line workflow, once implemented:

```sh
s24 datasets fetch
s24 run --agent provider/model --task autonomous-trading --scenario sol-long-horizon
s24 evaluate --run run-id
s24 replay --run run-id
s24 compare --runs run-a run-b
```

### Run artifacts

| Artifact | Contents |
|---|---|
| `manifest.json`, `configuration.json` | Run identity, frozen rules, provider settings, checksums, and limits |
| `observations.jsonl`, `tool_calls.jsonl` | Timestamped inputs, requests, results, errors, and costs |
| `decisions.jsonl`, `executions.jsonl` | Actions, eligibility, fills, rejections, and event IDs |
| `portfolio.parquet` | Balances, holdings, and equity over time |
| `checkpoints/`, `workspace/` | Recovery state, branch ancestry, and private research artifacts |
| `metrics.json`, `verification.json` | Calculated results and independent verification status |

Recorded actions must replay exactly without new model calls. Fresh inference may produce different actions. For forward runs, persist a timestamped decision receipt before ingesting the next outcome. Exercise outage recovery, missed deadlines, and duplicate scheduling before publishing a live leaderboard.

## Readiness checklist

- [ ] A new LLM adapter completes a task without changing simulation or grading.
- [ ] Agents can research strategies, run isolated code, and retain knowledge across hundreds of decisions.
- [ ] Changing future data leaves earlier observations and tool responses unchanged.
- [ ] A restart never repeats an order or replenishes a budget.
- [ ] The independent grader reconstructs the portfolio and rejects corrupted events.
- [ ] Matched branches isolate the effects of memory and strategy updates.
- [ ] Passive references distinguish market exposure from timing ability.
- [ ] Incomplete runs and excessive risk cannot improve ranking through selective reporting.
- [ ] Every published result identifies its data, rules, resources, and verification status.
- [ ] Historical results remain reproducible after tools and datasets change.
- [ ] Forward decisions are recorded before outcomes and use simulated capital only.
