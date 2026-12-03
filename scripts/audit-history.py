#!/usr/bin/env python3
"""Private read-only audit of history quality and simulation transparency."""
import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sqlite3
import sys

UTC = timezone.utc


def audit_history(path, gap_seconds=300, now=None):
    if gap_seconds <= 0:
        raise ValueError("Gap threshold must be positive")
    now = now or datetime.now(UTC)
    counts = Counter()
    first = latest = previous = None
    max_gap = 0
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro", uri=True, timeout=5)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        for source, n in db.execute("SELECT source, count(*) FROM rounds GROUP BY source"):
            counts["source_labelled_rows" if source == "luckyjet_real" else "other_source_rows"] += n
        duplicates = db.execute(
            "SELECT count(*), coalesce(sum(n-1),0) FROM "
            "(SELECT count(*) AS n FROM rounds WHERE source=? "
            "AND round_id IS NOT NULL GROUP BY round_id HAVING count(*)>1)",
            ("luckyjet_real",)).fetchone()
        for rid, value, observed in db.execute(
                "SELECT round_id, multiplier, observed_at FROM rounds "
                "WHERE source=? ORDER BY rowid", ("luckyjet_real",)):
            valid = True
            if rid is None or not str(rid).strip():
                counts["invalid_ids"] += 1
                valid = False
            try:
                value = float(value)
                if not math.isfinite(value) or value < 1:
                    raise ValueError()
            except (ValueError, TypeError, OverflowError):
                counts["invalid_values"] += 1
                valid = False
            try:
                moment = datetime.fromisoformat(observed)
                if moment.tzinfo is None:
                    raise ValueError()
                moment = moment.astimezone(UTC)
                if moment > now:
                    counts["future_timestamps"] += 1
                    valid = False
            except (ValueError, TypeError, OverflowError):
                counts["invalid_timestamps"] += 1
                valid = False
            if not valid:
                counts["invalid_rows"] += 1
                continue
            counts["valid_rows_before_deduplication"] += 1
            first = moment if first is None else min(first, moment)
            latest = moment if latest is None else max(latest, moment)
            if previous is not None:
                delta = (moment - previous).total_seconds()
                if delta < 0:
                    counts["out_of_order_rows"] += 1
                elif delta > gap_seconds:
                    counts["long_observation_intervals"] += 1
                    max_gap = max(max_gap, delta)
            previous = moment
    keys = ("source_labelled_rows", "other_source_rows", "invalid_ids", "invalid_values",
            "invalid_timestamps", "future_timestamps", "invalid_rows",
            "valid_rows_before_deduplication", "out_of_order_rows", "long_observation_intervals")
    return {
        **{key: counts[key] for key in keys},
        "duplicate_id_groups": duplicates[0], "excess_duplicate_rows": duplicates[1],
        "gap_threshold_seconds": gap_seconds, "largest_flagged_interval_seconds": max_gap,
        "first_valid_observation_utc": first.isoformat() if first else None,
        "last_valid_observation_utc": latest.isoformat() if latest else None,
        "limitations": ["Source label is not independent provenance.",
                        "Intervals are in insertion order and do not establish missing round counts.",
                        "Valid row count is before deduplication; field error counts can overlap."],
    }


def audit_simulation(snapshot):
    sim = snapshot.get("simulation")
    if not isinstance(sim, dict):
        return {"status": "unavailable", "predictive_accuracy_verified": False}
    history, cycles = sim.get("history"), sim.get("cycles")
    visible = len(history) if isinstance(history, list) else None
    visible_cycles = len(cycles) if isinstance(cycles, list) else None
    settled, completed = sim.get("settled"), sim.get("completed_cycles")
    resets = sim.get("history_resets")
    return {
        "status": "not_independently_verified",
        "predictive_accuracy_verified": False,
        "obsolete_profit_field_present": "model_profit_cents" in sim,
        "visible_history_rows": visible,
        "settled_counter": settled if type(settled) is int else None,
        "visible_cycles": visible_cycles,
        "completed_cycle_counter": completed if type(completed) is int else None,
        "history_reset_counter": resets if type(resets) is int else None,
        "history_policy": ("recent_by_count_v1" if sim.get("history_policy") == "recent_by_count_v1" else "legacy_or_unknown"),
        "history_shorter_than_settled_counter": (
            visible < settled if visible is not None and type(settled) is int else None),
        "limitations": ["Old snapshots may contain an obsolete seeded profit field; the updated publisher removes it.",
                        "Legacy snapshots could prune history after losing cycles; the new publisher uses outcome-neutral recent-record limits.",
                        "Snapshot is not an immutable or independent evaluation.",
                        "No real earnings or forecast accuracy can be inferred."],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--snapshot")
    parser.add_argument("--gap-seconds", type=int, default=300)
    args = parser.parse_args()
    try:
        result = {"history": audit_history(args.db, args.gap_seconds)}
        if args.snapshot:
            data = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("Snapshot must be a JSON object")
            result["simulation"] = audit_simulation(data)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, sqlite3.Error, ValueError, TypeError) as exc:
        sys.exit("Audit failed: " + type(exc).__name__)


if __name__ == "__main__":
    main()
