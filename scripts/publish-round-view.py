"""Publish one consistent Web App snapshot from the append-only rounds table."""
from datetime import datetime
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from zoneinfo import ZoneInfo

DB = "file:/home/jetcollector/history.db?mode=rw"
OUT = Path("/var/lib/luckyjet-history/round-view.json")


METHOD = "weighted_recent_v1"
HIGH_MIN_CENTS = 6000
HIGH_MAX_CENTS = 20000
HIGH_INTERVAL = 20


def weighted_signal(rows, upper):
    """Newest first, linearly decreasing weights. All arithmetic in cents."""
    n = len(rows)
    weights = n * (n + 1) // 2
    weighted = sum((n - i) * min(round(value * 100), upper)
                   for i, (_, value) in enumerate(rows))
    return max(100, min(upper, (weighted + weights // 2) // weights))


START_CENTS = 100000
GOAL_CENTS = 200000


def trim_history(sim):
    losses = [i for i, event in enumerate(sim["cycles"]) if event["ending"] == 0]
    if len(losses) < 4:
        return
    groups = len(losses) // 4
    cutoff = losses[groups * 4 - 1]
    last_round = sim["cycles"][cutoff]["round_id"]
    for index, trade in enumerate(sim["history"]):
        if trade["round_id"] == last_round:
            sim["history"] = sim["history"][:index]
            break
    sim["cycles"] = sim["cycles"][cutoff + 1:]
    sim["history_resets"] += groups



def close_cycle(sim, at, rid):
    balance = sim["balance"]
    if 0 < balance < GOAL_CENTS:
        return False
    net = balance - START_CENTS
    event = dict(number=sim["completed_cycles"] + 1, ending=balance, net=net,
                 at=at, round_id=rid)
    sim["cycles"] = [*sim["cycles"], event]
    sim["completed_cycles"] += 1
    sim["closed_net"] += net
    trim_history(sim)
    sim["loss_stake"] = 0
    sim["balance"] = START_CENTS
    sim["pending"] = None
    return True


def simulate(previous, added, rows, pick, latest, now):
    old = previous.get("simulation") if previous else None
    sim = dict(old) if old else dict(balance=START_CENTS, settled=0, wins=0, skipped=0,
                                     history=[], pending=None)
    observed = datetime.fromisoformat(latest).timestamp() if latest else 0
    legacy = old is not None and "history_resets" not in old
    sim.setdefault("cycles", [])
    sim.setdefault("closed_net", 0)
    # Remove the obsolete seeded aggregate from legacy snapshots.
    sim.pop("model_profit_cents", None)
    sim.setdefault("history_resets", 0)
    sim.setdefault("completed_cycles", len(sim["cycles"]))
    if legacy:
        trim_history(sim)
        old_rows = previous.get("rounds", [])
        reset = close_cycle(sim, previous["average"]["latest"], old_rows[0][0] if old_rows else None)
        if not reset and not added and sim["pending"]:
            return sim
    if old and not legacy and not added:
        return sim
    plan = sim["pending"]
    if plan and added:
        if added == 1 and 0 < observed - plan["at"] <= 900:
            rid, value = rows[0]
            actual = round(value * 100)
            win = actual >= plan["target"]
            payout = plan["stake"] * plan["target"] // 100 if win else 0
            net = payout - plan["stake"]
            sim["loss_stake"] = plan["stake"] if net < 0 else 0
            sim["balance"] += net
            sim["settled"] += 1
            sim["wins"] += int(win)
            entry = dict(round_id=rid, actual=actual, target=plan["target"],
                         stake=plan["stake"], net=net, balance=sim["balance"])
            sim["history"] = [entry, *sim["history"][:19]]
            close_cycle(sim, latest, rid)
        else:
            sim["skipped"] += 1
    last_loss = sim.get("loss_stake", 0)
    requested = 2 * last_loss if last_loss else max(1, sim["balance"] // 100)
    stake = min(20000, sim["balance"], requested)
    sim["pending"] = (dict(stake=stake, target=pick, at=now)
                      if stake and pick and 0 <= now - observed <= 900 else None)
    return sim


KYIV = ZoneInfo("Europe/Kyiv")


def update_highs(db, previous, cursor, today):
    old = (previous or {}).get("highs") or {}
    highs = dict(day=today, today=old.get("today") if old.get("day")==today else None,
                 all=old.get("all"))
    after = previous["cursor"] if old else 0
    for rid, value, observed in db.execute("""
        SELECT round_id, multiplier, observed_at FROM rounds
        WHERE source='luckyjet_real' AND rowid>? AND rowid<=? ORDER BY rowid
    """, (after, cursor)):
        entry = dict(id=rid, value=value, observed=observed, trade=None)
        if not highs["all"] or value > highs["all"]["value"]:
            highs["all"] = entry
        if datetime.fromisoformat(observed).astimezone(KYIV).date().isoformat() == today:
            if not highs["today"] or value > highs["today"]["value"]:
                highs["today"] = entry
    return highs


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
    today = datetime.now(KYIV).date().isoformat()
    if (previous and "best_win" in previous.get("highs", {}) and previous["highs"]["day"]==today and cursor == previous["cursor"] and previous.get("method") == METHOD
            and "chart_rounds" in previous and "last100" in previous["average"] and "model_profit_cents" not in previous.get("simulation", {})
            and "history_resets" in previous.get("simulation", {})):
        return previous
    pick = weighted_signal(rows, total // count) if rows else None
    chart_rows = [[rid, cents / 100] for rid,cents in db.execute("""
        SELECT round_id, CAST(ROUND(multiplier * 100) AS INTEGER) FROM rounds
        WHERE source = 'luckyjet_real' AND rowid <= ? ORDER BY rowid DESC LIMIT 100
    """, (cursor,))]
    recent = [round(value * 100) for _,value in chart_rows]
    def recent_mean(size):
        return sum(recent[:size]) / (100 * size) if len(recent) >= size else None

    rare = None
    if count and count % HIGH_INTERVAL == 0:
        # Keep an already published ordinary target on a mid-round deployment.
        advanced = previous is None or count > previous["average"]["count"]
        prior_rare = previous and previous["average"].get("rare")
        if advanced or prior_rare:
            pick = (HIGH_MIN_CENTS + secrets.randbelow(HIGH_MAX_CENTS - HIGH_MIN_CENTS + 1)
                    if advanced else previous["pick_cents"])
            rare = dict(hits=sum(v >= pick for v in recent), sample=len(recent))
    simulation = simulate(previous, count - (previous["average"]["count"] if previous else 0),
                          rows, pick, latest, time.time())
    highs = update_highs(db, previous, cursor, today)
    old_sim = (previous or {}).get("simulation") or {}
    trades = {item["round_id"]: item for item in [*old_sim.get("history", []), *simulation["history"]]}
    # A fourth lost cycle clears the visible trade history during settlement.
    if rows and simulation["settled"] > old_sim.get("settled", 0) and rows[0][0] not in trades:
        plan = old_sim["pending"]
        trades[rows[0][0]] = dict(stake=plan["stake"], target=plan["target"], net=-plan["stake"])
    for period in ("today", "all"):
        entry = highs[period]
        if entry and not entry["trade"] and entry["id"] in trades:
            trade = trades[entry["id"]]
            highs[period] = dict(entry, trade={k: trade[k] for k in ("stake","target","net")})
    old_highs = (previous or {}).get("highs", {})
    best = old_highs.get("best_win") if old_highs.get("day") == today else None
    # Include trades still available during upgrade, including attached record trades.
    for record in (old_highs.get("today"), old_highs.get("all")):
        if record and record.get("trade"):
            trades.setdefault(record["id"], record["trade"])
    for rid, trade in trades.items():
        if trade["net"] <= (best["net"] if best else 0):
            continue
        row = db.execute("SELECT observed_at FROM rounds WHERE round_id=? AND source='luckyjet_real'",
                         (rid,)).fetchone()
        if row and datetime.fromisoformat(row[0]).astimezone(KYIV).date().isoformat() == today:
            best = dict(round_id=rid, observed=row[0], stake=trade["stake"],
                        target=trade["target"], net=trade["net"])
    highs["best_win"] = best
    return dict(highs=highs, simulation=simulation, method=METHOD, cursor=cursor, total_cents=total, pick_cents=pick,
                signal=None if pick is None else pick / 100, rounds=rows, chart_rounds=chart_rows,
                average=dict(count=count, mean=total / (100 * count) if count else None, latest=latest,
                             last100=recent_mean(100), last10=recent_mean(10), rare=rare))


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
