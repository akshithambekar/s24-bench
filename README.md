# s24 Bench

<p align="center"><img src="site/public/bench-logo-light.svg" alt="s24 Bench" width="360"></p>

s24 Bench compares three AI agents and buy-and-hold on the same historical SOL/USDC candles. It records each model input, action, explanation, risk decision, fill and closing balance. All trading is simulated.

This is the follow-on to [s24](https://github.com/akshithambekar/s24), winner of Best Use of Solana at HackFax x PatriotHacks 2026. Supported by a $1,000 MLH Solana Microgrant.

## Explore the recorded study

From the repository root, use Python 3.12 or newer. No server credentials or Python packages are needed for the report.

```sh
python -m benchmark validate
python -m unittest
python -m http.server 8000 --bind 127.0.0.1 --directory site/public
```

Open [the report](http://127.0.0.1:8000). Choose a market and strategy, play or scrub through the days, then expand the model inputs. Copy a replay link or download the current run. The full [study](site/public/results.json) includes the prompt, model IDs and dataset checksum.

## Run fresh model evaluations

Set **OPENROUTER_API_KEY** in your shell using your own key. Never put it into a web form, tracked file, or deployment. In PowerShell 7, use `$env:OPENROUTER_API_KEY = Read-Host -MaskInput`. In Bash, use `read -rs OPENROUTER_API_KEY && export OPENROUTER_API_KEY`.

```sh
python -m benchmark smoke
python -m benchmark run
python -m benchmark export
python -m unittest
```

- Smoke collects the first decision in each model’s first rising-market run. Run continues from these checkpoints. An already completed checkpoint is skipped. Use a fresh checkout for an independent study.
- The default study requests 567 accepted decisions. Free routes can throttle or disappear. The runner checks catalog prices, sets prompt, completion and request price caps to zero, disables fallback, and checks returned model and cost. An unavailable route pauses the study. Repeat the run command after capacity returns.
- Each step writes an atomic checkpoint under ignored `work/`. The runner rejects incompatible balances or observations when resuming. Keep one writer per model. Set `ONLY` to 0, 1 or 2 to isolate Ultra, Lightning or Super VL. Set `REPS=1` for a pilot. Export refuses to replace a larger report with fewer runs.
- The site never calls a model. Archived ledger verification is deterministic. Fresh inference can change, even when the inputs are identical.

## Study design

The [frozen dataset](datasets/v1.json) contains daily open, high, low and close prices for wrapped SOL quoted in USDC from [GeckoTerminal](https://www.geckoterminal.com/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE). On December 14, 2026 we excluded the unfinished UTC day and selected three disjoint windows from the available history. We chose the highest 21-day open-to-close return, then the lowest remaining return, then the remaining return closest to zero. Each window reserves seven earlier candles. The upstream history rolls over. Use the committed snapshot and checksum to reproduce the study.

Every model receives the same prompt and seven completed bars without dates, its available USDC and its SOL balance. Each run starts with 10,000 USDC. The runner requests a JSON action, integer size as a percentage of equity, and a short public rationale. Sampling defaults come from each provider, with reasoning disabled and a 512-token response cap. We log the accepted response’s token count and the elapsed request time including any retries in that attempt sequence.

Orders fill at the next open with 10 basis points of adverse slippage and 25 basis points of fees. No leverage or shorting. Discretionary orders are limited to 25% of opening equity and clipped to the available balance. Buy-and-hold invests all cash once, so it can take exposure faster. Day 21 ends at the closing mark without a hypothetical liquidation.

The grader checks each input and fill, reconstructs the portfolio, and computes net return, maximum peak-to-close drawdown including starting equity, and rejected orders divided by proposed orders. Holds do not count. Results average three trials per window with equal weight for each market. An absent order denominator appears as a dash. Logs with fewer than 21 steps cannot enter the report.

These scenarios are selected after observing returns. One pool, a fixed cost model, three models from the same family, and a small number of repeats limit generalization. Prices can appear in model training data. Explanations can cite unsupported indicators. No wallet, live execution, or financial recommendation is involved.

## Development and deployment

```sh
python -m pip install playwright==1.66.0
python -m playwright install chromium --only-shell
python browser_test.py
```

The browser test uses a temporary loopback port. CI tests the published report on desktop and mobile without credentials. Deploy the static `site` directory with its Vercel configuration. No build command or environment variables are required.

The MIT license covers our original code. The publication layout, navigation and SVG figure helpers are adapted from [Henrik66/verity](https://github.com/Henrik66/verity/tree/5401363a81bef5faf9fe58992fbc11b4821d5600/site/public/bench) under [Apache 2.0](site/public/Apache-2.0.txt). The modified files retain their notices. Oxygen Mono is distributed under its [SIL Open Font License](site/public/oxygen-license.txt). Market observations, model output and third-party marks retain their respective terms.

The optional narrated review draft uses `study.mp4` and `study.vtt` in the public directory. The page links the still image to the interactive replay if the draft is absent.
