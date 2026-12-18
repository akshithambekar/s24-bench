"""Single-writer pilot runner. Persist each accepted decision before settlement."""
import hashlib
import json
from decimal import Decimal

from s24bench.contracts import Account, Action, decode_event, encode


def run(bars, decide, checkpoint, *, settle=None, identity="pilot", workspace=None):
    if settle is None:
        from s24bench.environment import execute as settle

    bars = tuple(bars)
    if not bars or any(a.time >= b.time or a.available > b.time
                       for a, b in zip(bars, bars[1:])):
        raise ValueError("Expected ordered bars with observable prior closes")
    fingerprint = hashlib.sha256(json.dumps(
        [identity, list(map(encode, bars))], sort_keys=True
    ).encode()).hexdigest()
    state = {"fingerprint": fingerprint, "events": [], "pending": None}
    if checkpoint.exists():
        state = json.loads(checkpoint.read_text())
        if state["fingerprint"] != fingerprint or len(state["events"]) > len(bars):
            raise ValueError("Checkpoint inputs changed")
        if workspace is not None:
            workspace.restore(state["workspace"])

    def save(status):
        state["status"] = status
        if workspace is not None:
            state["workspace"] = workspace.snapshot()
        temp = checkpoint.with_name(checkpoint.name + ".tmp")
        temp.write_text(json.dumps(state, sort_keys=True))
        temp.replace(checkpoint)

    account = Account()
    events = []
    for i, bar in enumerate(bars):
        if i < len(state["events"]):
            event = decode_event(state["events"][i])
            if event != settle(account, event.action, bar, str(bar.time)):
                raise ValueError("Checkpoint event mismatch")
        else:
            if state["pending"] is None:
                try:
                    action = decide(bar.time, bars[:i], account)
                    if not isinstance(action, Action):
                        raise ValueError("Expected Action")
                except Exception:
                    save("incomplete")
                    raise
                state["pending"] = encode(action)
                save("accepted")
            data = json.loads(state["pending"])
            action = Action(data["side"], Decimal(data["size"]))
            event = settle(account, action, bar, str(bar.time))
            state["events"].append(encode(event))
            state["pending"] = None
            save("complete" if i + 1 == len(bars) else "running")
        account = event.account
        events.append(event)
    return events
