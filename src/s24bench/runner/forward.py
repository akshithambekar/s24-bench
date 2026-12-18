"""Durable single-account paper schedule. The caller supplies completed bars."""
import json
import sqlite3
import time
from contextlib import closing, contextmanager
from decimal import Decimal

from s24bench.contracts import Account, Action, decode_event, encode
from s24bench.environment import execute


class PaperSchedule:
    def __init__(self, path, opens, *, clock=time.time):
        self.path = path
        self.clock = clock
        opens = tuple(opens)
        if not opens or tuple(sorted(set(opens))) != opens:
            raise ValueError("Expected increasing opening times")
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS slots (
                opening INTEGER PRIMARY KEY, recorded REAL, status TEXT,
                decision TEXT, event TEXT)""")
            existing = tuple(t for t, in db.execute("SELECT opening FROM slots ORDER BY opening"))
            if existing and existing != opens:
                raise ValueError("Cannot change a running schedule")
            db.executemany("INSERT OR IGNORE INTO slots(opening) VALUES (?)", [(t,) for t in opens])

    @contextmanager
    def transaction(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            yield db

    def receipts(self):
        with self.transaction() as db:
            return [dict(row) for row in db.execute("SELECT * FROM slots ORDER BY opening")]

    def submit(self, opening, action):
        if not isinstance(action, Action):
            raise ValueError("Invalid decision")
        with self.transaction() as db:
            slot = db.execute("SELECT * FROM slots WHERE opening=?", (opening,)).fetchone()
            if slot is None:
                raise ValueError("Unscheduled opening")
            if slot["status"]:
                if slot["decision"] != encode(action):
                    raise ValueError("Receipt already committed")
                return slot["status"]
            now = self.clock()
            status = "accepted" if now < opening else "missed"
            db.execute("UPDATE slots SET recorded=?, status=?, decision=? WHERE opening=?",
                       (now, status, encode(action), opening))
            return status

    def expire(self):
        with self.transaction() as db:
            now = self.clock()
            db.execute("""UPDATE slots SET recorded=?, status='missed', decision=?
                          WHERE opening<=? AND status IS NULL""", (now, encode(Action("hold")), now))

    def ingest(self, bar):
        self.expire()
        with self.transaction() as db:
            if self.clock() < bar.available:
                raise ValueError("Bar unavailable")
            slot = db.execute("SELECT * FROM slots WHERE opening=?", (bar.time,)).fetchone()
            if slot is None or not slot["status"]:
                raise ValueError("Missing receipt")
            if slot["event"]:
                prior = decode_event(slot["event"])
                if prior.bar != bar:
                    raise ValueError("Conflicting observation")
                return prior
            previous = db.execute(
                "SELECT event FROM slots WHERE opening < ? ORDER BY opening DESC LIMIT 1",
                (bar.time,)).fetchone()
            if previous and not previous["event"]:
                raise ValueError("Settle earlier observations first")
            account = decode_event(previous["event"]).account if previous else Account()
            data = json.loads(slot["decision"])
            action = Action("hold") if slot["status"] == "missed" else Action(
                data["side"], Decimal(data["size"]))
            event = execute(account, action, bar, str(bar.time))
            db.execute("UPDATE slots SET event=? WHERE opening=?", (encode(event), bar.time))
            return event
