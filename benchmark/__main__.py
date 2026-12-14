import hashlib
import json
import os
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

POOL = "Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE"
URL = f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{POOL}/ohlcv/day?aggregate=1&limit=365&currency=token&token=base"
API = "https://openrouter.ai/api/v1/"
MODELS = [
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "nvidia/nemotron-3.5-lightning:free",
    "nvidia/nemotron-3.5-super-vl:free",
]
DATA = Path("datasets/v1.json")
PROMPT = """Manage a simulated SOL/USDC portfolio for net return. You see seven completed daily bars [open,high,low,close] oldest first. Decide at close for next open. Long only. Trade size is 1-25 percent of equity, clipped to available cash or holdings. Fee 0.25%, slippage 0.10%. Reply only with JSON {"action":"buy" or "sell" or "hold","percent":integer (0 for hold),"reason":"brief public explanation under 120 characters"}."""


def get(url, payload=None):
    req = Request(url)
    if payload:
        req.add_header("Authorization", "Bearer " + os.environ["OPENROUTER_API_KEY"])
        req.add_header("Content-Type", "application/json")
        req.data = json.dumps(payload).encode()
    with urlopen(req, timeout=75) as response:
        return json.load(response)


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(json.dumps(obj, indent=2, allow_nan=False).encode())
    tmp.replace(path)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch():
    if DATA.exists():
        raise SystemExit("Snapshot already frozen")
    bars = sorted(
        row[:5]
        for row in get(URL)["data"]["attributes"]["ohlcv_list"]
        if row[0] < 1797206400
    )
    candidates = [bars[i : i + 28] for i in range(len(bars) - 27)]
    windows = {}
    for label, sign in [("Rising", -1), ("Falling", 1), ("Sideways", 0)]:

        def score(w, sign=sign):
            r = w[-1][4] / w[7][1] - 1
            return r * sign if sign else abs(r)

        w = min(candidates, key=score)
        windows[label] = w
        candidates = [v for v in candidates if v[-1][0] < w[0][0] or v[0][0] > w[-1][0]]
    save(DATA, dict(source=URL, windows=windows))
    Path("datasets/sha256").write_text(digest(DATA))


def validate():
    if digest(DATA) != Path("datasets/sha256").read_text().strip():
        raise ValueError("Changed snapshot")
    windows = json.loads(DATA.read_text())["windows"]
    if set(windows) != {"Rising", "Falling", "Sideways"}:
        raise ValueError("Expected all three markets")
    seen = set()
    for w in windows.values():
        if len(w) != 28:
            raise ValueError("Wrong length")
        for i, (t, o, h, l, c) in enumerate(w):
            if (
                t in seen
                or t != w[0][0] + 86400 * i
                or not 0 < l <= min(o, c) <= max(o, c) <= h < 1e8
            ):
                raise ValueError("Bad candle")
            seen.add(t)
    return windows


def observe(w, i, cash, sol):
    return dict(
        bars=[r[1:] for r in w[i : i + 7]], cash=round(cash, 4), sol=round(sol, 7)
    )


def step(cash, sol, bar, d, base=False):
    t, p, _, _, close = bar
    a, n = d.get("action"), d.get("percent")
    qty = fee = 0
    blocked = ""
    if a not in ("buy", "sell", "hold") or type(n) != int or (a == "hold" and n != 0):
        raise ValueError("Invalid decision")
    if a != "hold":
        if not 1 <= n <= (100 if base else 25):
            blocked = "Size limit"
        else:
            price = p * (1.001 if a == "buy" else 0.999)
            size = (cash + sol * p) * n / 100 / price
            qty = min(size, cash / (price * 1.0025)) if a == "buy" else -min(size, sol)
            if abs(qty) < 1e-10:
                qty = 0
                blocked = "Insufficient balance"
            fee = abs(qty) * price * 0.0025
            cash = max(0, cash - qty * price - fee)
            sol += qty
    return dict(
        time=t,
        close=close,
        qty=qty,
        fee=fee,
        fill=price if qty else None,
        blocked=blocked,
        cash=cash,
        sol=sol,
        equity=cash + sol * close,
    )


def ask(model, obs):
    if model not in MODELS or not model.endswith(":free"):
        raise ValueError("Unsupported route")
    payload = dict(
        model=model,
        messages=[dict(role="user", content=PROMPT + "\n" + json.dumps(obs))],
        max_tokens=512,
        provider=dict(
            allow_fallbacks=False, max_price=dict(prompt=0, completion=0, request=0)
        ),
    )
    payload["reasoning"] = {"enabled": False}
    for attempt in range(3):
        try:
            result = get(API + "chat/completions", payload)
            usage = result["usage"]
            if result.get("model") != model:
                raise SystemExit("Model mismatch")
            if usage.get("cost") != 0:
                raise SystemExit("Nonzero or unknown cost")
            content = result["choices"][0]["message"]["content"] or ""
            d = json.loads(content[content.index("{") : content.rindex("}") + 1])
            if not isinstance(d, dict) or not isinstance(d.get("reason"), str):
                raise ValueError()
            step(1, 0, [0, 1, 1, 1, 1], d)
            return dict(
                decision={k: d[k] for k in ("action", "percent", "reason")},
                tokens=usage["total_tokens"],
                cost=0,
                provider=result.get("provider"),
                model=result["model"],
                attempts=attempt + 1,
            )
        except HTTPError as e:
            print("HTTP", e.code, flush=True)
            if e.code in (400, 401, 402, 403, 404):
                break
        except (OSError, KeyError, IndexError, TypeError, ValueError) as e:
            print(type(e).__name__, flush=True)
        time.sleep(4 * (attempt + 1))
    raise RuntimeError("No valid free response")


def run(smoke):
    if not os.getenv("OPENROUTER_API_KEY"):
        raise SystemExit("Set OPENROUTER_API_KEY for fresh runs")
    if os.getenv("ONLY") not in (None, "0", "1", "2") or os.getenv("REPS", "3") not in (
        "1",
        "2",
        "3",
    ):
        raise SystemExit("ONLY must be 0, 1 or 2 and REPS must be 1, 2 or 3")
    catalog = {m["id"]: m for m in get(API + "models")["data"]}
    windows = validate()
    Path("work").mkdir(exist_ok=True)
    for rep in range(int(os.getenv("REPS", "3"))):
        for label, w in windows.items():
            for j, model in enumerate(MODELS):
                if os.getenv("ONLY") and str(j) != os.environ["ONLY"]:
                    continue
                if not model.endswith(":free") or any(
                    float(catalog[model]["pricing"][k])
                    for k in ("prompt", "completion")
                ):
                    raise SystemExit("Free model required")
                path = Path(f"work/{label}-{j}-{rep}.json")
                log = json.loads(path.read_text()) if path.exists() else []
                if log:
                    for k, entry in enumerate(log):
                        prev = log[k - 1]["state"] if k else dict(cash=10000, sol=0)
                        c, q = prev["cash"], prev["sol"]
                        if (
                            entry["requested"] != model
                            or entry["model"] != model
                            or entry["cost"] != 0
                            or entry["observation"] != observe(w, k, c, q)
                            or entry["state"] != step(c, q, w[k + 7], entry["decision"])
                        ):
                            raise ValueError("Incompatible checkpoint")
                for i in range(len(log), 1 if smoke else 21):
                    prev = log[-1]["state"] if log else dict(cash=10000, sol=0)
                    cash, sol = prev["cash"], prev["sol"]
                    obs = observe(w, i, cash, sol)
                    start = time.monotonic()
                    try:
                        entry = ask(model, obs)
                    except RuntimeError:
                        print("Paused", model, flush=True)
                        raise
                    entry.update(
                        latency=round(time.monotonic() - start, 2),
                        requested=model,
                        observation=obs,
                        state=step(cash, sol, w[i + 7], entry["decision"]),
                    )
                    log.append(entry)
                    save(path, log)
                    print(path, i + 1, entry["decision"]["action"], flush=True)
                    time.sleep(
                        max(0, float(os.getenv("PACE", "3.3")) - entry["latency"])
                    )
            if smoke:
                return


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "fetch":
        fetch()
    elif command in ("run", "smoke"):
        run(command == "smoke")
    elif command == "validate":
        validate()
    elif command in ("export", "grade"):
        from .grade import export

        export()
    else:
        raise SystemExit("Use fetch, validate, smoke, run or export")
