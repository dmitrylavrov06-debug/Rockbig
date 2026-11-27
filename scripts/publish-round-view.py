"""Publish one consistent Web App snapshot from the append-only rounds table."""
import json
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path

DB = "file:/home/jetcollector/history.db?mode=rw"
OUT = Path("/var/lib/luckyjet-history/round-view.json")


METHOD = "weighted_recent_v1"


def weighted_signal(rows, upper):
    """Newest first, linearly decreasing weights. All arithmetic in cents."""
    n = len(rows)
    weights = n * (n + 1) // 2
    weighted = sum((n - i) * min(round(value * 100), upper)
                   for i, (_, value) in enumerate(rows))
    return max(100, min(upper, (weighted + weights // 2) // weights))


def update(db, previous):
    cursor = previous["cursor"] if previous else 0
    count = previous["average"]["count"] if previous else 0
    total = previous["total_cents"] if previous else 0
    rows = list(previous["rounds"]) if previous else []
    latest = previous["average"]["latest"] if previous else None
    records = db.execute("""
        SELECT rowid, round_id, CAST(ROUND(multiplier * 100) AS INTEGER), observed_at
        FROM rounds WHERE rowid > ? AND source = 'luckyjet_real' ORDER BY rowid
    """, (cursor,))
    for cursor, rid, cents, latest in records:
        count += 1
        total += cents
        rows = [[rid, cents / 100], *rows[:9]]
    if (previous and cursor == previous["cursor"] and previous.get("method") == METHOD
            and "last100" in previous["average"]):
        return previous
    pick = weighted_signal(rows, total // count) if rows else None
    recent = [cents for (cents,) in db.execute("""
        SELECT CAST(ROUND(multiplier * 100) AS INTEGER) FROM rounds
        WHERE source = 'luckyjet_real' AND rowid <= ? ORDER BY rowid DESC LIMIT 100
    """, (cursor,))]
    def recent_mean(size):
        return sum(recent[:size]) / (100 * size) if len(recent) >= size else None

    return dict(method=METHOD, cursor=cursor, total_cents=total, pick_cents=pick,
                signal=None if pick is None else pick / 100, rounds=rows,
                average=dict(count=count, mean=total / (100 * count) if count else None, latest=latest,
                             last100=recent_mean(100), last10=recent_mean(10)))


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
