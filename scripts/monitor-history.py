#!/usr/bin/env python3
"""Read-only database freshness monitor; no automatic restarts."""
import json
import server_health
import os
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

STATE = Path("/var/lib/luckyjet-monitor/state.json")

def check():
    try:
        with sqlite3.connect("file:/home/jetcollector/history.db?mode=ro", uri=True, timeout=5) as db:
            latest = db.execute("SELECT observed_at FROM rounds WHERE source='luckyjet_real' ORDER BY rowid DESC LIMIT 1").fetchone()
        if not latest:
            return "critical", "Нет записей реального источника"
        stamp = datetime.fromisoformat(latest[0])
        if stamp.tzinfo is None:
            raise ValueError("Missing timezone")
        age = (datetime.now(timezone.utc)-stamp).total_seconds()
        status = "critical" if age >= 300 or age < -30 else "warning" if age >= 180 else "ok"
        return status, f"Возраст последней записи: {age:.0f} сек."
    except (sqlite3.Error, ValueError, TypeError, OSError):
        return "critical", "Ошибка чтения истории или времени записи"

def notify(message):
    token = os.environ["ANALYTICS_BOT_TOKEN"]
    data = urlencode({"chat_id": os.environ["ADMIN_ID"], "text": message}).encode()
    with urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=15) as response:
        if not json.load(response).get("ok"):
            raise RuntimeError("Telegram rejected notification")

def main():
    try:
        saved = json.loads(STATE.read_text())
        previous = saved.get("status")
        previous_health = saved.get("health", [])
    except (OSError, ValueError):
        previous = None
        previous_health = []
    while True:
        status, detail = check()
        health = sorted(name for name,(ok,detail) in server_health.inspect().items() if not ok)
        if status != previous or health != previous_health:
            label = {"ok": "🟢 Сбор данных доступен", "warning": "🟠 Задержка сбора", "critical": "🔴 Критическая ошибка сбора"}[status]
            try:
                notify(label + "\n" + detail + "\n\n" + server_health.report())
                temp = STATE.with_suffix(".tmp")
                temp.write_text(json.dumps({"status": status, "health": health}))
                temp.replace(STATE)
                previous = status
                previous_health = health
                print(status, detail, flush=True)
            except Exception:
                print("Notification or state write failed; will retry", flush=True)
        time.sleep(30)

if __name__ == "__main__":
    main()
