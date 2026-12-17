"""Predeclared date-based s24 follow-up; no paid inference."""
import argparse
import json
import os
from datetime import UTC, date, datetime, time
from pathlib import Path

from .__main__ import DATA, MODELS, PROMPT, STRATEGIES, ask, digest, observe, save, step, validate

MONTHS = ("2026-05", "2026-06", "2026-07")
SNAPSHOT = Path("datasets/calendar-v1.json")
HASH = Path("datasets/calendar-v1.sha256")


def build_windows(bars):
    old_days = {row[0] for window in validate().values() for row in window}
    by_time = {row[0]: row[:5] for row in bars}
    windows = {}
    for month in MONTHS:
        start = int(datetime.combine(date.fromisoformat(month + "-01"), time(), UTC).timestamp())
        days = [start + 86400 * i for i in range(28)]
        if not set(days).isdisjoint(old_days):
            raise ValueError("Window overlaps the original study")
        if not set(days) <= by_time.keys():
            raise ValueError("Incomplete candles for " + month)
        windows[month] = [by_time[day] for day in days]
    return windows


def freeze(source):
    if SNAPSHOT.exists() or HASH.exists():
        raise ValueError("Calendar snapshot already frozen")
    windows = build_windows(json.loads(source.read_text())["data"]["attributes"]["ohlcv_list"])
    save(SNAPSHOT, {"source": json.loads(DATA.read_text())["source"],
                    "before_timestamp": 1785369600, "windows": windows})
    HASH.write_text(digest(SNAPSHOT) + "\n")


def load():
    if digest(SNAPSHOT) != HASH.read_text().strip():
        raise ValueError("Calendar snapshot hash mismatch")
    windows = json.loads(SNAPSHOT.read_text())["windows"]
    rows = [r for w in windows.values() for r in w]
    if build_windows(rows) != windows or len(rows) != 84:
        raise ValueError("Calendar selection mismatch")
    for _, o, h, l, c in rows:
        if not 0 < l <= min(o, c) <= max(o, c) <= h < 1e8:
            raise ValueError("Invalid OHLC")
    return windows


def rule(obs):
    closes = [bar[3] for bar in obs["bars"]]
    mean = sum(closes) / len(closes)
    action = "buy" if closes[-1] > mean else "sell" if closes[-1] < mean else "hold"
    return {"action": action, "percent": 25 if action != "hold" else 0,
            "reason": "Compare the latest close with the trailing seven-close mean."}


TRIALS = (1, 2, 3)


def protocol():
    return {"version": "calendar-v2", "prompt": PROMPT, "strategy": "Trend",
            "strategy_instruction": STRATEGIES["Trend"], "trials": list(TRIALS),
            "warmup_days": 7, "scored_days": 21, "starting_usdc": 10000,
            "max_trade_percent": 25, "fee_bps": 25, "slippage_bps": 10,
            "execution": "Next UTC open; mark balance at UTC close.",
            "provider_constraints": {"fallbacks": False, "prompt_max": 0, "completion_max": 0, "request_max": 0},
            "nvidia": {"request_format": "JSON text", "reasoning_enabled": False, "max_tokens": 4096},
            "scaledown": {"request_format": "submit_order tool arguments", "max_tokens": 512}}


def evaluate(window, decide, *, previous=(), checkpoint=lambda ledger: None):
    cash, sol, peak, worst = 10000, 0, 10000, 0
    ledger = []
    if len(previous) > 21:
        raise ValueError("Checkpoint exceeds window length")
    for i in range(21):
        if i >= len(previous) and decide is None:
            break
        obs = observe(window, i, cash, sol)
        saved = previous[i] if i < len(previous) else None
        metadata = ({k: v for k, v in saved.items() if k not in ("observation", "fill_result", "clipped")}
                    if saved is not None else decide(obs))
        decision = metadata["decision"]
        bar = window[i + 7]
        done = step(cash, sol, bar, decision)
        cap = (cash + sol * bar[1]) * decision["percent"] / 100
        clipped = bool(done["qty"] and abs(done["qty"]) * done["fill"] < cap - 1e-8)
        row = {"observation": obs, **metadata, "fill_result": done, "clipped": clipped}
        if saved is not None and row != saved:
            raise ValueError("Checkpoint replay mismatch")
        ledger.append(row)
        if saved is None:
            checkpoint(ledger)
        cash, sol = done["cash"], done["sol"]
        peak = max(peak, done["equity"])
        worst = max(worst, 1 - done["equity"] / peak)
    if len(ledger) != 21:
        return None
    return {"net_return": ledger[-1]["fill_result"]["equity"] / 10000 - 1,
            "max_drawdown": worst, "blocked": sum(bool(x["fill_result"]["blocked"]) for x in ledger),
            "clipped": sum(x["clipped"] for x in ledger), "ledger": ledger}


def run(checkpoint_path, models, windows, request=ask, decision_limit=0):
    """A single bounded free invocation; persist failures before returning."""
    lock = checkpoint_path.with_suffix(checkpoint_path.suffix + ".lock")
    with lock.open("x"):
        pass
    try:
        ck = load_checkpoint(checkpoint_path)
        export(checkpoint_path, windows)  # validate all saved rows before sending anything
        made = 0
        for model in models:
            for month, window in windows.items():
                for trial in TRIALS:
                    key = f"{model}/{month}/trial-{trial}"
                    previous = ck["ledgers"].get(key, [])
                    failure = None
                    def next_decision(obs):
                        nonlocal made, failure
                        if decision_limit and made >= decision_limit:
                            raise StopIteration
                        made += 1
                        try:
                            entry = request(model, obs, attempts=1, strategy="Trend")
                            if entry.get("model") != model or entry.get("cost") != 0:
                                raise ValueError("response model or zero cost not verified")
                            return entry
                        except (RuntimeError, SystemExit, ValueError) as error:
                            message = str(error)
                            safe = {"Daily quota exhausted", "No valid free response",
                                    "API access denied", "Model mismatch",
                                    "Nonzero or unknown cost", "response model or zero cost not verified"}
                            failure = message if message in safe else type(error).__name__
                            ck["failures"].append({"run": key, "day": len(ck["ledgers"].get(key, [])) + 1,
                                                   "reason": failure})
                            save(checkpoint_path, ck)
                            raise StopIteration from None

                    def advance(ledger):
                        ck["ledgers"][key] = list(ledger)
                        save(checkpoint_path, ck)

                    try:
                        evaluate(window, next_decision, previous=previous, checkpoint=advance)
                    except StopIteration:
                        return made, failure or "Decision limit reached"
        return made, "Selected free runs complete"
    finally:
        lock.unlink()


def load_checkpoint(path):
    expected = {"dataset_sha256": digest(SNAPSHOT), "protocol": protocol()}
    if path.exists():
        ck = json.loads(path.read_text())
        if any(ck.get(k) != v for k, v in expected.items()):
            raise ValueError("Checkpoint dataset or protocol mismatch")
        return ck
    return {**expected, "ledgers": {}, "failures": []}


def export(checkpoint_path, windows):
    ck = load_checkpoint(checkpoint_path)
    runs = {}
    for month, bars in windows.items():
        row = evaluate(bars, lambda obs: {"decision": rule(obs)})
        runs[f"rule/{month}"] = {**row, "model": "rule", "month": month, "trial": None}
    coverage = {}
    allowed = {f"{m}/{w}/trial-{t}" for m in MODELS for w in windows for t in TRIALS}
    if ck["ledgers"].keys() - allowed:
        raise ValueError("Checkpoint contains an unplanned trajectory")
    for model in MODELS:
        coverage[model] = {"completed": 0, "planned": len(windows) * len(TRIALS)}
        for month, bars in windows.items():
            for trial in TRIALS:
                key = f"{model}/{month}/trial-{trial}"
                ledger = ck["ledgers"].get(key, [])
                if any(e.get("model") != model or e.get("cost") != 0 for e in ledger):
                    raise ValueError("Invalid free ledger model or cost")
                row = evaluate(bars, None, previous=ledger)
                if row is not None:
                    coverage[model]["completed"] += 1
                    runs[key] = {**row, "model": model, "month": month, "trial": trial}
    as_date = lambda t: datetime.fromtimestamp(t, UTC).date().isoformat()
    return {"dataset_sha256": ck["dataset_sha256"], "protocol": ck["protocol"],
            "windows": {month: {"start": as_date(bars[0][0]), "end": as_date(bars[-1][0]),
                               "scored_start": as_date(bars[7][0]), "candles": bars}
                        for month, bars in windows.items()},
            "models": list(coverage), "coverage": coverage, "runs": runs,
            "failures": ck["failures"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--freeze", type=Path, help="Freeze a saved GeckoTerminal response; no network")
    p.add_argument("--run-free", action="store_true", help="Explicitly opt in to authenticated $0 calls")
    p.add_argument("--model", action="append", choices=MODELS)
    p.add_argument("--decision-limit", type=int, default=50)
    p.add_argument("--checkpoint", type=Path, default=Path("work/calendar-v2-checkpoint.json"))
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    if args.freeze:
        freeze(args.freeze)
        return
    if not args.output:
        p.error("--output is required")
    if args.output.resolve() == args.checkpoint.resolve():
        p.error("Output cannot replace checkpoint")
    if args.model and not args.run_free:
        p.error("--model requires --run-free")
    if args.decision_limit < 1:
        p.error("--decision-limit must be positive")
    windows = load()
    if args.run_free:
        if not os.getenv("OPENROUTER_API_KEY"):
            p.error("Set OPENROUTER_API_KEY for free inference")
        args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
        calls, status = run(args.checkpoint, list(dict.fromkeys(args.model or MODELS)),
                            windows, decision_limit=args.decision_limit)
        print(f"Free requests attempted: {calls}. {status}")
    save(args.output, export(args.checkpoint, windows))


if __name__ == "__main__":
    main()
