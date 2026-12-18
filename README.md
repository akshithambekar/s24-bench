# s24 Bench

<p align="center"><img src="site/public/bench-logo-light.svg" alt="s24 Bench" width="360"></p>

s24 Bench evaluates how AI agents trade SOL against USDC in simulation. Can an agent manage risk, learn from earlier decisions, and apply what it learned to a different market period?

[Explore the published model study](https://s24-bench.vercel.app/) or [run the historical pilot](#run-the-historical-pilot) to see how the simulator and independent grader work.

This is the follow-on to [s24](https://github.com/akshithambekar/s24), winner of Best Use of Solana at HackFax x PatriotHacks 2026. Supported by a $1,000 MLH Solana Microgrant.

## Run the historical pilot

Use Python 3.12 or newer from the repository root. The pilot runs offline with the Python standard library. You don't need a model API key or a wallet.

The example starts with 10,000 USDC, allocates 25% to SOL at the first open, and holds through the final close. It uses a fixed strategy so you can check the results without calling a model.

```sh
export PYTHONPATH=src
out=$(mktemp -d)
python3 -m s24bench.cli run "$out/report.json" --month 2026-05
python3 -m s24bench.cli verify "$out/report.json" --month 2026-05
```

Both commands should print the same metrics. The May example ends with **9,961.41 USDC** after fees and slippage. Verification checks the actions against the fixed strategy and reconstructs the account from the frozen market data.

To try June or July, use `2026-06` or `2026-07` in both commands and choose a fresh output path. Keep the checkpoint beside the report to [resume an interrupted run](docs/integration/pilot.md).

### Inspect the results

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory site/public
```

Open the [verified May replay](http://127.0.0.1:8000/pilot/?report=verified-2026-05.json) and select a daily event to inspect the order, execution price, fee, and closing equity. The viewer loads the [committed report](site/public/pilot/verified-2026-05.json). Your temporary output stays outside the site.

### What the pilot measures

| Component | What you can test |
| --- | --- |
| [Trading environment](docs/spec/pilot.md) | Buy, sell, hold, or target an allocation. Inspect fills with 0.10% adverse slippage and a 0.25% fee on executed value. |
| [Independent grader](src/s24bench/evaluation/grader.py) | Reconstruct balances, return, drawdown, fees, and rejected orders. Detect altered fills and incomplete runs. |
| [Learning experiment](src/s24bench/tasks/learning.py) | Compare a strategy that retains a learned threshold with a reset control on the same future prices. This tests the experiment design. It cannot establish that an LLM learned. |
| [Reference strategies](src/s24bench/evaluation/references.py) | Compare cash, fixed allocation, buy-and-hold, momentum, and seeded random allocations. A [frozen logistic model](docs/references/README.md) provides a separate ML reference. |
| [Forward paper trading](docs/integration/forward.md) | Record decisions in SQLite before settling later observations. The operator supplies the schedule and market data. |

The pilot uses [offline provider messages](src/s24bench/agents.py), private workspace snapshots, and a calculator limited to arithmetic expressions. The [market snapshots](docs/market/inventory.md) lack publication timestamps, so the pilot assumes each daily candle becomes available at the next UTC boundary. [Quote calibration](docs/market-calibration.md) requires separate timestamped quotes.

## Published calendar study

The [published report](https://s24-bench.vercel.app/) compares ten model configurations and three baselines. Each calendar window reserves seven days for context and scores 21 decisions. The historical pilot scores all 28 days, so the returns cover different periods.

With the local server running, open [the calendar study](http://127.0.0.1:8000). Compare the three windows, select a replay, and play or scrub through its daily decisions. Expand the model inputs, copy a replay link, or download the current run. The [calendar study data](site/public/calendar-v2.json) includes the prompt, model IDs, dataset checksum and accepted ledgers.

The 90 model replays comprise five Ollama and five hosted configurations, each evaluated three times per window in May, June and July 2026, with 21 decisions per replay. The all-cash, buy-and-hold and seven-close baselines add nine deterministic replays. The report includes return after fees, drawdown, SOL exposure, blocked orders and head-to-head baseline comparisons. The [frozen calendar data](datasets/calendar-v1.json) and dataset checksum make the simulator traceable.

The [original study archive](https://s24-bench.vercel.app/v1.html) retains the original 15-agent experiment and its separate [recorded data](site/public/results.json).

## Re-run the original evaluations

Set **OPENROUTER_API_KEY** in your shell using your own key. Never put it into a web form, tracked file, or deployment. In PowerShell 7, use `$env:OPENROUTER_API_KEY = Read-Host -MaskInput`. In Bash, use `read -rs OPENROUTER_API_KEY && export OPENROUTER_API_KEY`.

```sh
python -m benchmark smoke
python -m benchmark run
python -m benchmark export
python -m unittest
```

- Smoke collects the first decision in each agent’s first rising-market run. Run continues from these checkpoints. An already completed checkpoint is skipped. Use a fresh checkout for an independent study.
- The default study requests 945 accepted decisions. Free routes can throttle or disappear. The runner checks catalog prices, sets prompt, completion and request price caps to zero, disables fallback, and checks returned model and cost. An unavailable route pauses the study. Repeat the run command after capacity returns.
- Each step writes an atomic checkpoint under ignored `work/`. The runner rejects incompatible balances or observations when resuming. Use a single writer. Export requires all 45 complete agent runs and three baselines. If a free route is busy, the runner defers that model and continues independent runs. Repeating the command resumes incomplete runs.
- The site never calls a model. Archived ledger verification is deterministic. Fresh inference can change, even when the inputs are identical.

## Original study design

The [frozen dataset](datasets/v1.json) contains daily open, high, low and close prices for wrapped SOL quoted in USDC from [GeckoTerminal](https://www.geckoterminal.com/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE). On December 14, 2026 we excluded the unfinished UTC day and selected three disjoint windows from the available history. We chose the highest 21-day open-to-close return, then the lowest remaining return, then the remaining return closest to zero. Each window reserves seven earlier candles. The upstream history rolls over. Use the committed snapshot and checksum to reproduce the study.

Every model receives a strategy instruction, the same trading rules and seven completed bars without dates, its available USDC and its SOL balance. Each run starts with 10,000 USDC. The runner requests a JSON action, integer size as a percentage of equity, and a short public rationale. The study pairs five free routes with trend following, mean reversion and defensive positioning. Each agent runs once per market. The model ID before the # and the strategy after it identify a single agent. NVIDIA routes use a JSON reply with reasoning disabled and a 4,096-token cap. ScaleDown returns arguments to a submit_order function with a 512-token cap. This function records a simulation decision only. The logs record tokens and latency for accepted responses. The actual provider handling a decision appears in that decision’s provider field.

Orders fill at the next open with 10 basis points of adverse slippage and 25 basis points of fees. No leverage or shorting. Discretionary orders are limited to 25% of opening equity and clipped to the available balance. Buy-and-hold invests all cash once, so it can take exposure faster. Day 21 ends at the closing mark without a hypothetical liquidation.

The grader checks each input and fill, reconstructs the portfolio, and computes net return, maximum peak-to-close drawdown including starting equity, and rejected orders divided by proposed orders. Holds do not count. Returns give equal weight to each market. Figure 3 measures positive close-to-close days and days ahead of the baseline, starting each window at 10,000. A tie counts as neither a win nor outperformance. The Wilson interval uses 1.96 and 63 observations. Serial dependence makes it descriptive. Figure 4 subtracts baseline return from agent return in percentage points. Logs with fewer than 21 steps cannot enter the report.

These scenarios are selected after observing returns. One pool, a fixed cost model, shared base models, provider-specific response formats and no repeated trials limit generalization. Prices can appear in model training data. Explanations can cite unsupported indicators. No wallet, live execution, or financial recommendation is involved.

## Development and deployment

Run both test suites and validate the archived benchmark from the repository root.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests
python3 -m unittest
python3 -m benchmark validate
```

The browser tests also require Playwright and Chromium.

```sh
python -m pip install playwright==1.66.0
python -m playwright install chromium --only-shell
for test in browser_test*.py; do python "$test" || exit 1; done
```

Each browser test uses a temporary loopback port. CI tests the published report on desktop and mobile without credentials. Deploy the static `site` directory with its Vercel configuration. No build command or environment variables are required.

The MIT license covers our original code. Modified report components by Henrik66 retain the [Apache 2.0 license](site/public/Apache-2.0.txt). Oxygen Mono is distributed under its [SIL Open Font License](site/public/oxygen-license.txt). Market data, model responses and third-party marks retain their respective terms.
