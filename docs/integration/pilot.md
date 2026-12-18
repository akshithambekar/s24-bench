# Reproduce the historical pilot

From the repository root, use Python 3.12 or newer. The control buys a 25% allocation at the first eligible open and holds through the last close. Choose one of the three 28-day samples (May, June, or July 2026). Each starts with 10,000 USDC. All 28 bars count. These results cannot be compared directly to the archived 21-decision study.

```sh
export PYTHONPATH=src
python3 -m unittest discover -s tests
out=$(mktemp -d)
python3 -m s24bench.cli run "$out/report.json" --month 2026-05
python3 -m s24bench.cli verify "$out/report.json" --month 2026-05
```

Keep the adjacent checkpoint for recovery. Use one writer per output. Repeating an interrupted run restores accepted actions, checks settled events and continues the remaining bars. A completed report is write-once. Verify it or choose a fresh output path.

Verification checks the control actions and independent accounting against the supplied dataset. Protect that dataset separately. A matching report does not prove when it was created.

The integration tests use offline OpenAI-style and native tool messages. No model credentials or live trading are involved. The workspace calculator supports bounded arithmetic only. The pilot assumes daily bars are available at the next UTC boundary because original publication timestamps are missing.
