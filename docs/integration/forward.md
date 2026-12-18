# Forward paper receipts

Use one local SQLite database per simulated account. Supply a frozen JSON array of increasing UTC opening seconds. A trusted operator or scheduler invokes these commands from the repository root with PYTHONPATH=src.

```sh
python3 -m s24bench.runner.forward account.db schedule.json submit "$OPENING" target 0.25
python3 -m s24bench.runner.forward account.db schedule.json status
python3 -m s24bench.runner.forward account.db schedule.json ingest completed-bar.json
```

The first decision for a slot is binding. Submit strictly before the opening. Status and ingestion mark overdue empty slots missed. Late submissions remain visible but settle as holds. Ingest observations in chronological order after publication. Each file contains integer time and available timestamps plus positive open and close prices as decimal strings. Retry the same observation after an outage.

The local clock, operator, and publication times are trusted. This mechanism supports an offline rehearsal. Independent public verification requires externally timestamped receipts and a trusted feed. No live schedule, wallet, or capital is configured.
