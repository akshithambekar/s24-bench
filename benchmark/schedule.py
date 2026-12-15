"""Interleave independent portfolios while honoring a single free-key request budget."""

import json, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from .__main__ import API, AGENTS, MODELS, ask, get, validate, save, step, observe

ROOT = Path("work/expanded")


def advance(job):
    model, strategy, w, path, log = job
    i = len(log)
    last = log[-1]["state"] if log else {"cash": 10000, "sol": 0}
    cash, sol = last["cash"], last["sol"]
    obs = observe(w, i, cash, sol)
    start = time.monotonic()
    entry = ask(model, obs, attempts=1, strategy=strategy)
    entry.update(
        strategy=strategy,
        requested=model,
        latency=round(time.monotonic() - start, 2),
        observation=obs,
        state=step(cash, sol, w[i + 7], entry["decision"]),
    )
    log.append(entry)
    save(path, log)
    print(path.name, len(log), flush=True)


def schedule(smoke=False):
    catalog = {m["id"]: m for m in get(API + "models")["data"]}
    windows = validate()
    ROOT.mkdir(exist_ok=True, parents=True)
    jobs = []
    for label, w in windows.items():
        for j, (model, strategy) in enumerate(AGENTS.values()):
            if not model.endswith(":free") or any(
                float(catalog[model]["pricing"][k]) for k in ("prompt", "completion")
            ):
                raise SystemExit("Free model required")
            path = ROOT / f"{label}-{j}-0.json"
            log = json.loads(path.read_text()) if path.exists() else []
            cash, sol = 10000, 0
            for k, e in enumerate(log):
                if (
                    e["model"] != model
                    or e["requested"] != model
                    or e["strategy"] != strategy
                    or e["cost"] != 0
                    or e["observation"] != observe(w, k, cash, sol)
                    or e["state"] != step(cash, sol, w[k + 7], e["decision"])
                ):
                    raise ValueError("Incompatible checkpoint")
                cash, sol = e["state"]["cash"], e["state"]["sol"]
            if len(log) < (1 if smoke else 21):
                jobs.append((model, strategy, w, path, log))
        if smoke:
            break
    running = {}
    failures = {m: 0 for m in MODELS}
    cooldown = {m: 0 for m in MODELS}
    count = 0
    with ThreadPoolExecutor(10) as pool:
        while jobs or running:
            for future, job in list(running.items()):
                if not future.done():
                    continue
                del running[future]
                model = job[0]
                try:
                    future.result()
                    failures[model] = 0
                except RuntimeError:
                    failures[model] += 1
                    cooldown[model] = time.monotonic() + min(120, 10 * failures[model])
                    print("Deferred", model, failures[model], flush=True)
                if len(job[-1]) < (1 if smoke else 21):
                    jobs.append(job)
            ready = next(
                (
                    i
                    for i, j in enumerate(jobs)
                    if failures[j[0]] < 6 and cooldown[j[0]] <= time.monotonic()
                ),
                None,
            )
            if ready is None or len(running) >= 10:
                if not running and all(failures[j[0]] >= 6 for j in jobs):
                    break
                time.sleep(0.5)
                continue
            if count >= 975:
                raise SystemExit(
                    "Stopped at the free request budget. Resume after reset."
                )
            job = jobs.pop(ready)
            running[pool.submit(advance, job)] = job
            count += 1
            time.sleep(3.12)
    if jobs:
        raise SystemExit("Provider unavailable. Checkpoints saved.")
