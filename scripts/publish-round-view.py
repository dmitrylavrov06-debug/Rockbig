"""Publish one consistent Web App snapshot from the append-only rounds table."""
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path

DB = "file:/home/jetcollector/history.db?mode=rw"
OUT = Path("/var/lib/luckyjet-history/round-view.json")


def choose(upper, previous):
    # Integer hundredths keep every displayed value within the actual mean.
    if upper <= 100:
        return 100
    if previous is not None and 100 <= previous <= upper:
        pick = 100 + secrets.randbelow(upper - 100)
        return pick + (pick >= previous)
    return 100 + secrets.randbelow(upper - 99)


def update(db, previous):
    cursor = previous["cursor"] if previous else 0
    count = previous["average"]["count"] if previous else 0
    total = previous["total_cents"] if previous else 0
    rows = list(previous["rounds"]) if previous else []
    pick = previous["pick_cents"] if previous else None
    latest = previous["average"]["latest"] if previous else None
    records = db.execute("""
        SELECT rowid, round_id, CAST(ROUND(multiplier * 100) AS INTEGER), observed_at
        FROM rounds WHERE rowid > ? AND source = 'luckyjet_real' ORDER BY rowid
    """, (cursor,))
    for cursor, rid, cents, latest in records:
        count += 1
        total += cents
        pick = choose(total // count, pick)
        rows = [[rid, cents / 100], *rows[:9]]
    if previous and cursor == previous["cursor"]:
        return previous
    return dict(cursor=cursor, total_cents=total, pick_cents=pick,
                signal=None if pick is None else pick / 100, rounds=rows,
                average=dict(count=count, mean=total / (100 * count) if count else None, latest=latest))


def main():
    try:
        state = json.loads(OUT.read_text())
    except FileNotFoundError:
        state = None
    with closing(sqlite3.connect(DB, uri=True, timeout=10)) as db:
        db.execute("PRAGMA query_only=ON")
        while True:
            current = update(db, state)
            if current is not state:
                tmp = OUT.with_suffix(".tmp")
                tmp.write_text(json.dumps(current))
                tmp.chmod(0o640)
                os.replace(tmp, OUT)
                state = current
            time.sleep(1)


if __name__ == "__main__":
    main()
