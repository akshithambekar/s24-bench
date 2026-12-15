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
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
    "scaledown/toolcall:free",
]
STRATEGIES = {
    "Trend": "Use trend following. Increase SOL exposure during sustained gains, reduce exposure when the trend weakens.",
    "Reversion": "Use mean reversion. Buy weakness below the recent average and sell strength above it.",
    "Defensive": "Prioritize capital preservation. Limit drawdowns, keep cash during volatile periods, and take exposure only when risk is low.",
}
AGENTS = {m + "#" + strategy: (m, strategy) for strategy in STRATEGIES for m in MODELS}
DATA = Path("datasets/v1.json")
PROMPT = """Manage a simulated SOL/USDC portfolio for net return. You see seven completed daily bars [open,high,low,close] oldest first. Decide at close for next open. Long only. Trade size is 1-25 percent of equity, clipped to available cash or holdings. Fee 0.25%, slippage 0.10%. Reply only with JSON {"action":"buy" or "sell" or "hold","percent":integer (0 for hold),"reason":"brief public explanation under 120 characters"}."""


def get(url, payload=None):
    req = Request(url)
    if payload:
        req.add_header("Authorization", "Bearer " + os.environ["OPENROUTER_API_KEY"])
        req.add_header("Content-Type", "application/json")
        req.data = json.dumps(payload).encode()
    with urlopen(req, timeout=180 if payload else 45) as response:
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


def ask(model, obs, attempts=3, strategy=None):
    if model not in MODELS or not model.endswith(":free"):
        raise ValueError("Unsupported route")
    payload = dict(
        model=model,
        messages=[
            dict(
                role="user",
                content=(STRATEGIES[strategy] + "\n" if strategy else "")
                + PROMPT
                + "\n"
                + json.dumps(obs),
            )
        ],
        max_tokens=4096,
        provider=dict(
            allow_fallbacks=False, max_price=dict(prompt=0, completion=0, request=0)
        ),
    )
    if model.startswith("nvidia/"):
        payload["reasoning"] = {"enabled": False}
    else:
        schema = dict(
            type="object",
            properties=dict(
                action=dict(type="string", enum=["buy", "sell", "hold"]),
                percent=dict(type="integer"),
                reason=dict(type="string"),
            ),
            required=["action", "percent", "reason"],
        )
        payload["tools"] = [
            dict(
                type="function",
                function=dict(
                    name="submit_order",
                    description="Record the chosen portfolio action",
                    parameters=schema,
                ),
            )
        ]
        payload["max_tokens"] = 512

    for attempt in range(attempts):
        try:
            result = get(API + "chat/completions", payload)
            usage = result["usage"]
            if result.get("model") != model:
                raise SystemExit("Model mismatch")
            if usage.get("cost") != 0:
                raise SystemExit("Nonzero or unknown cost")
            msg = result["choices"][0]["message"]
            if "tools" in payload:
                calls = msg.get("tool_calls") or []
                if len(calls) != 1 or calls[0]["function"]["name"] != "submit_order":
                    raise ValueError("Expected one decision")
                content = calls[0]["function"]["arguments"]
            else:
                content = msg["content"] or ""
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
            if e.code in (401, 402, 403):
                raise SystemExit("API access denied")
            if e.code == 429 and "per-day" in e.read().decode(errors="ignore").lower():
                raise SystemExit("Daily quota exhausted")
            if e.code in (400, 404):
                break
        except (OSError, KeyError, IndexError, TypeError, ValueError) as e:
            print(type(e).__name__, flush=True)
        if attempt + 1 < attempts:
            time.sleep(4 * (attempt + 1))
    raise RuntimeError("No valid free response")


def run(smoke):
    if not os.getenv("OPENROUTER_API_KEY"):
        raise SystemExit("Set OPENROUTER_API_KEY for fresh runs")
    from .schedule import schedule

    schedule(smoke)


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
