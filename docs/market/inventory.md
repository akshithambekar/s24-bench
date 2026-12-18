# Market data inventory

This inventory describes the market data committed in `datasets/`. It records what the benchmark has now. It does not promise that the upstream API will retain the same history.

## Frozen candle snapshots

Both files contain daily OHLC candles for one Solana pool. Each row is `[unix_seconds, open, high, low, close]`. Timestamps mark the start of a UTC day. The files contain no volume, trades, quotes, liquidity, depth, news, token supply, or pool-state history.

| File | Pool and pair | Coverage in snapshot | Rows | Interval gaps | Checksum |
| --- | --- | --- | ---: | --- | --- |
| [`datasets/v1.json`](../../datasets/v1.json) | `Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE`, SOL/USDC | 2026-07-31 through 2026-08-27; 2026-09-14 through 2026-10-11; 2026-10-18 through 2026-11-14 | 84 | 17 days between first and second windows; 6 days between second and third | `ce84005dd37a5dc5d1d2fba322a464be3200aa5b3c4da75a71d1755034242a09` |
| [`datasets/calendar-v1.json`](../../datasets/calendar-v1.json) | `Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE`, SOL/USDC | 2026-05-01 through 2026-05-28; 2026-06-01 through 2026-06-28; 2026-07-01 through 2026-07-28 | 84 | 4 days between May and June windows; 2 days between June and July windows | `4c1baf244c3ae02ed81bcd805bb9b47ab67b35defa6fdc0ecbf467f3a2f017f2` |

Each window has 28 consecutive daily rows. The gaps are intentional: these files store selected evaluation windows, not continuous history. The v1 file retains seven preceding candles per 21-decision evaluation window. The calendar file contains three fixed calendar windows and includes a `before_timestamp` cutoff of 2026-07-31 00:00 UTC.

The API request recorded in each file is GeckoTerminal's Solana pool daily OHLCV endpoint, with `aggregate=1`, `limit=365`, `currency=token`, and `token=base`. The snapshots store only the selected windows, not the full API response. The repository README describes the selection rule for v1 and the calendar study.

## Availability and limits

The committed files are frozen snapshots. The repository does not record the exact time each candle first became available from GeckoTerminal, any publication delay, revisions, or API response headers. The endpoint's current response cannot establish historical publication time. Treat bar timestamps as interval starts, not proof that a completed bar was available at that instant.

The files include every daily timestamp inside each listed 28-row window. They do not establish complete daily coverage outside those windows. Hourly and minute candles, historical liquidity, bid-ask spreads, order-book depth, DEX swaps, and token-flow data are absent. Do not claim that the current data supports those measurements.

The pool address identifies the source pool. The committed metadata does not identify the base and quote mint addresses, token decimals, or a validation of the pool's historical identity. Confirm these against an authoritative Solana or GeckoTerminal record before using the pair label as a production-grade asset identifier.

## Source and usage rights

Source endpoint: [GeckoTerminal API documentation](https://api.geckoterminal.com/docs/index.html). The API documents a pool OHLCV endpoint. The repository identifies the specific endpoint and pool in each snapshot.

The repository's MIT license covers original code. It does not by itself grant rights to redistribute GeckoTerminal data. GeckoTerminal's [website terms](https://www.geckoterminal.com/terms-conditions) say API use is subject to separate API terms. The website terms also reserve copying and redistribution rights unless those terms or the API terms permit it. They do not establish whether this repository's frozen API response may be redistributed or used commercially. The snapshot's reuse rights therefore remain unknown. Review the API terms that applied when the data was retrieved, and obtain permission if those terms do not clearly allow the intended use. Keep source attribution and the recorded endpoint with any permitted copy.
