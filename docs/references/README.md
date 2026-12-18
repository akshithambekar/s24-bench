# Frozen logistic reference

Run `PYTHONPATH=src python3 -m s24bench.evaluation.frozen` from the repository root. Compare the output with [the frozen metrics](logistic.json). The manifest hashes cover the selected pilot bars.

The model trains on 27 consecutive pairs in May 2026. It predicts whether the next daily close will exceed its open from the previous open-to-close percentage return. Each test window starts in cash. From the second bar onward, a probability above 0.5 targets full SOL exposure and any lower or equal probability targets cash. The pilot engine charges standard costs.

June and July each use a fresh account and the same frozen weights. Two windows are a reproducibility check only. Exclude this control from the LLM leaderboard.
