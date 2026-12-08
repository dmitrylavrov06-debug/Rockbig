#!/usr/bin/env python3
"""Local historical UI observations only, not operator-verified rounds or predictions."""
import argparse
import random
from collections import deque
from decimal import Decimal, ROUND_HALF_UP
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

MODEL_METHOD = "luckyjet_reference_replay_v1"
START = 100000
GOAL = 200000
LIMIT = 20000

def to_cents(value):
    return int((Decimal(str(value))*100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def reference_pick(recent, total, count):
    """Original ordinary formula and reproducible random branch; used for both settlement and the next model target."""
    if count % 20 == 0:
        return random.Random("aviator-replay-v1:" + str(count)).randint(6000, 20000), True
    n = len(recent)
    weights = n*(n+1)//2
    upper = total//count
    weighted = sum((n-i)*min(value,upper) for i,value in enumerate(recent))
    return max(100,min(upper,(weighted+weights//2)//weights)), False

def model_snapshot(rows, now):
    """Keep the public retrospective and the authenticated next-round plan separate."""
    day = now.astimezone(ZoneInfo("Europe/Kyiv")).date()
    recent = deque(maxlen=10)
    history = deque(maxlen=20)
    cycles = deque(maxlen=20)
    balance, previous_loss, total, count = START, 0, 0, 0
    settled = wins = skipped = closed = loss_cycles = closed_net = 0
    cycle_history_start = 0
    error_total = 0
    previous_at = None
    best_day = best_all = record_trade = None
    record_value = 0
    for seq,value,stamp in rows:
        at = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if at.tzinfo is None or at > now or not math.isfinite(value) or value < 1:
            raise ValueError("Invalid model observation")
        actual = to_cents(value)
        trade = None
        if count:
            gap = (at-previous_at).total_seconds()
            if 0 < gap <= 900:
                target, elevated = reference_pick(recent,total,count)
                requested = previous_loss*2 if previous_loss else max(1,balance//100)
                stake = min(LIMIT,balance,requested)
                win = actual >= target
                payout = stake*target//100 if win else 0
                net = payout-stake
                balance += net
                previous_loss = stake if net < 0 else 0
                settled += 1
                wins += int(win)
                error_total += abs(actual-target)
                trade = dict(observation_id=seq, observed_at=at.isoformat(),
                             target=target, actual=actual, stake=stake, net=net,
                             balance=balance, elevated=elevated)
                history.appendleft(trade)
                if net > 0 and (best_all is None or net > best_all["net"]):
                    best_all = trade
                if net>0 and at.astimezone(ZoneInfo("Europe/Kyiv")).date()==day and (best_day is None or net>best_day["net"]):
                    best_day=trade
                if balance==0 or balance>=GOAL:
                    closed += 1
                    loss_cycles += int(balance==0)
                    if balance == 0 and loss_cycles % 3 == 0:
                        cycle_history_start = closed
                    closed_net += balance-START
                    cycles.appendleft(dict(number=closed, observation_id=seq,
                                           observed_at=at.isoformat(), ending=balance,
                                           net=balance-START))
                    balance,previous_loss=START,0
            else:
                skipped += 1
                # No settlement across a known time discontinuity.
        if value >= record_value:
            record_value, record_trade = value, trade
        recent.appendleft(actual)
        total += actual
        count += 1
        previous_at=at
    replay = dict(method=MODEL_METHOD,mode="retrospective",currency="virtual_units",
                observations=count,balance=balance,settled=settled,wins=wins,
                skipped=skipped,closed_cycles=closed,loss_cycles=loss_cycles,
                cycle_history_start=cycle_history_start,
                closed_net=closed_net,total_net=closed_net+balance-START,
                mae=error_total/(settled*100) if settled else None,
                history=list(history),cycles=list(cycles),best_day=best_day,best_all=best_all,record_trade=record_trade)

    plan = None
    if count:
        target, _ = reference_pick(recent, total, count)
        requested = previous_loss * 2 if previous_loss else max(1, balance // 100)
        plan = dict(observation_id=seq, target=target, stake=min(LIMIT, balance, requested))
    return replay, plan


# Cache a replay on an append-only snapshot until a new observation or Kyiv date.
_replay_cache = None

def replay_snapshot(db,database,total,latest_seq,now):
    global _replay_cache
    key=(str(Path(database).resolve()),total,latest_seq,now.astimezone(ZoneInfo("Europe/Kyiv")).date())
    if _replay_cache is None or _replay_cache[0]!=key:
        rows=db.execute("SELECT seq,multiplier,observed_at FROM observations WHERE source=? ORDER BY seq",(SOURCE,))
        _replay_cache=(key,model_snapshot(rows,now))
    return _replay_cache[1]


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
        replay, plan = replay_snapshot(db,database,total,rows[0][0] if rows else None,now)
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
        "reference_replay": replay,
        "mini_app_plan": plan if items and age <= stale_after else None,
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
