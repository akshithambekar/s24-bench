"""Point-in-time access to the frozen daily pilot calendar."""

import json
from decimal import Decimal
from pathlib import Path

from .contracts import Bar


def history(bars, time):
    """Return only completed bars whose publication time has arrived."""
    return tuple(bar for bar in bars if bar.time < time and bar.available <= time)


def load_daily(path):
    """Load calendar-v1 JSON windows, sorted by event time."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = [Bar(time=int(row[0]), open=Decimal(str(row[1])),
                close=Decimal(str(row[4])), available=int(row[0]) + 86400)
            for window in data["windows"].values() for row in window]
    rows.sort(key=lambda bar: bar.time)
    if len({bar.time for bar in rows}) != len(rows):
        raise ValueError("Duplicate bar time")
    return rows
