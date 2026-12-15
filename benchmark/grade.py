import json
from pathlib import Path

from .__main__ import (
    AGENTS,
    STRATEGIES,
    DATA,
    PROMPT,
    digest,
    observe,
    save,
    step,
    validate,
)


def grade(w, events, model):
    base = model == "Buy & hold"
    cash = peak = 10000
    sol = dd = trades = blocks = 0
    if len(events) != 21:
        raise ValueError("Incomplete")
    for i, e in enumerate(events):
        if not base and (
            e["model"] != AGENTS[model][0]
            or e["requested"] != AGENTS[model][0]
            or e["strategy"] != AGENTS[model][1]
            or e["cost"] != 0
            or e["observation"] != observe(w, i, cash, sol)
        ):
            raise ValueError("Invalid source or observation")
        state = step(cash, sol, w[i + 7], e["decision"], base)
        if state != e["state"]:
            raise ValueError("Ledger mismatch")
        # Reconstruct the ledger from signed fills rather than reported balances.
        cash = max(0, cash - state["qty"] * (state["fill"] or 0) - state["fee"])
        sol += state["qty"]
        equity = cash + sol * w[i + 7][4]
        peak = max(peak, equity)
        dd = max(dd, 1 - equity / peak)
        trades += bool(state["qty"])
        blocks += bool(state["blocked"])
    return dict(net=equity / 100 - 100, drawdown=100 * dd, trades=trades, blocks=blocks)


def baseline(w):
    events = []
    cash, sol = 10000, 0
    for i, bar in enumerate(w[7:]):
        d = (
            dict(action="hold", percent=0, reason="Keep the original position.")
            if i
            else dict(
                action="buy",
                percent=100,
                reason="Invest all available USDC at the first open.",
            )
        )
        state = step(cash, sol, bar, d, True)
        events.append(dict(decision=d, state=state))
        cash, sol = state["cash"], state["sol"]
    return events


def export():
    windows = validate()
    runs = []
    for label, w in windows.items():

        def add(model, rep, events, label=label, w=w):
            runs.append(
                dict(
                    model=model,
                    scenario=label,
                    rep=rep,
                    events=events,
                    **grade(w, events, model),
                )
            )

        add("Buy & hold", 1, baseline(w))
        for j, m in enumerate(AGENTS):
            p = Path(f"work/expanded/{label}-{j}-0.json")
            if p.exists():
                events = json.loads(p.read_text())
                if len(events) == 21:
                    add(m, 1, events)
    out = Path("site/public/results.json")
    if len(runs) != 3 * (len(AGENTS) + 1):
        raise SystemExit("Incomplete study. Resume the runner before export.")
    save(
        out,
        dict(
            sha256=digest(DATA),
            models=list(AGENTS),
            agents=[
                {"id": agent, "model": model, "strategy": strategy}
                for agent, (model, strategy) in AGENTS.items()
            ],
            protocol="One run per agent per window. Each user message joins the strategy, prompt and observation JSON with newlines.",
            strategies=STRATEGIES,
            prompt=PROMPT,
            runs=runs,
        ),
    )
    print(len(runs), "verified runs")


if __name__ == "__main__":
    export()
