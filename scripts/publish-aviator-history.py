#!/usr/bin/env python3
"""Local historical UI observations only, not operator-verified rounds or predictions."""
import argparse
import json
import math
import os
import sqlite3
import tempfile
import time
from contextlib import closing
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

SOURCE = "aviator_ui_observed"

import math
from decimal import Decimal, ROUND_HALF_UP

def cents(value):
    return int((Decimal(str(value))*100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def weighted_recent(values, upper):
    # Same ordinary formula as Lucky Jet: newest first, linearly decreasing weights.
    n = len(values)
    weights = n*(n+1)//2
    weighted = sum((n-i)*min(value,upper) for i,value in enumerate(values))
    return max(100,min(upper,(weighted+weights//2)//weights))

def evaluate(rows):
    """Newest-first completed observations. No current or future target is emitted."""
    ordered = list(reversed(rows))
    entries = []
    running = 0
    for i, row in enumerate(ordered):
        actual = cents(row["multiplier"])
        if i >= 10:
            prior = [cents(r["multiplier"]) for r in reversed(ordered[i-10:i])]
            target = weighted_recent(prior, running//i)
            entries.append(dict(observation_id=row["observation_id"],
                                observed_at=row["observed_at"], estimate=target/100,
                                actual=actual/100, error=abs(target-actual)/100))
        running += actual
    return {"method":"weighted_recent_v1_retrospective",
            "count":len(entries),
            "mae":sum(r["error"] for r in entries)/len(entries) if entries else None,
            "entries":list(reversed(entries[-20:]))}


def snapshot(database, now=None, stale_after=120):
    now = now or datetime.now(timezone.utc)
    with closing(sqlite3.connect(Path(database).resolve().as_uri()+"?mode=ro", uri=True, timeout=2)) as db:
        db.execute("BEGIN")
        total, all_average = db.execute("SELECT COUNT(*), AVG(multiplier) FROM observations WHERE source=?", (SOURCE,)).fetchone()
        day_start = now.astimezone(ZoneInfo("Europe/Kyiv")).replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        def record(today=False):
            sql = "SELECT seq,multiplier,observed_at FROM observations WHERE source=?"
            args = [SOURCE]
            if today:
                sql += " AND observed_at>=? AND observed_at<?"
                args.extend([day_start.astimezone(timezone.utc).isoformat(), day_end.astimezone(timezone.utc).isoformat()])
            row = db.execute(sql+" ORDER BY multiplier DESC, seq DESC LIMIT 1", args).fetchone()
            if not row:
                return None
            seq, value, stamp = row
            timestamp = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            if timestamp.tzinfo is None or timestamp > now or not math.isfinite(value) or value < 1:
                raise ValueError("Invalid record")
            return {"observation_id": seq, "multiplier": value, "observed_at": timestamp.astimezone(timezone.utc).isoformat()}
        highs = {"today": record(True), "all": record()}
        rows = db.execute(
            "SELECT seq,multiplier,observed_at FROM observations WHERE source=? ORDER BY seq DESC LIMIT 100",
            (SOURCE,)).fetchall()
    items = []
    for seq, value, stamp in rows:
        timestamp = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if timestamp.tzinfo is None or timestamp > now or not math.isfinite(value) or value < 1:
            raise ValueError("Invalid observation")
        items.append({"observation_id": seq, "multiplier": value,
                      "observed_at": timestamp.astimezone(timezone.utc).isoformat()})
    values = [item["multiplier"] for item in items]
    last = max((item["observed_at"] for item in items), default=None)
    age = (now-datetime.fromisoformat(last)).total_seconds() if last else None
    return {
        "schema_version": 1, "game": "aviator", "source": SOURCE,
        "operator_verified": False, "complete_history": False,
        "prediction": False, "generated_at": now.isoformat(),
        "last_observed_at": last, "age_seconds": round(age, 1) if age is not None else None,
        "stale_after_seconds": stale_after,
        "status": "empty" if not items else ("stale" if age > stale_after else "recent"),
        "total_observations": total, "all_average": all_average, "highs": highs,
        "model_check": evaluate(items),
        "statistics": {"scope": "latest_100_observations", "count": len(values),
                       "average": round(sum(values)/len(values),2) if values else None,
                       "minimum": min(values) if values else None,
                       "maximum": max(values) if values else None},
        "observations": items
    }

def publish(data, output):
    output = Path(output)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, delete=False) as f:
            tmp = Path(f.name)
            json.dump(data, f, ensure_ascii=False, allow_nan=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        tmp.chmod(0o640)
        tmp.replace(output)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default="/home/jetcollector/aviator.db")
    parser.add_argument("--output", default="/var/lib/aviator-history/latest.json")
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    previous = None
    while True:
        try:
            data = snapshot(args.database)
            publish(data, args.output)
            state = data["status"]
            if state != previous:
                print("AVIATOR EXPORT:", state, flush=True)
            previous = state
        except (OSError, sqlite3.Error, ValueError, TypeError, OverflowError) as exc:
            state = "unavailable: " + type(exc).__name__
            if state != previous:
                print("AVIATOR EXPORT:", state, flush=True)
            previous = state
            try:
                publish({"schema_version": 1, "game": "aviator", "source": SOURCE,
                         "operator_verified": False, "complete_history": False,
                         "prediction": False, "status": "unavailable",
                         "generated_at": datetime.now(timezone.utc).isoformat(),
                         "last_observed_at": None, "total_observations": None,
                         "statistics": None, "observations": []}, args.output)
            except OSError:
                pass
            if args.once:
                return 1
        if args.once:
            return 0
        time.sleep(2)

if __name__ == "__main__":
    raise SystemExit(main())
