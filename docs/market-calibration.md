# Solana execution calibration

`src/s24bench/calibration.py` compares modeled fills with quote observations
only when their timestamps and trade sizes match exactly. It reports unmatched
fills rather than substituting a nearby quote, along with signed and relative
price error and mean absolute price error.

## Available data

The repository currently contains daily SOL/USDC OHLC candles from GeckoTerminal
and a synthetic execution replay. Neither is a timestamped Jupiter quote or a
pool swap observation at the execution time and order size. Therefore this
checkout cannot produce a real quote-calibration result. The tests use
hand-authored **synthetic offline quotes** to verify matching and arithmetic;
they are not empirical evidence and must not be presented as calibration.

To run a real comparison, supply fill and quote rows with `time` (UTC Unix
seconds), `size` (SOL), and `price` (USDC per SOL). Quote rows may include
`source` for provenance. The caller must preserve the quote's observed time and
availability time; only quotes available by the decision time are eligible.
Do not backfill missing times with the nearest observation. Jupiter quotes are
indicative and may not fill; on-chain pool swaps are realized trades but may
differ in route, size, priority fee, and transaction outcome. This utility
compares prices only and does not model those effects.
