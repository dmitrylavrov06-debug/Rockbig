#!/usr/bin/env bash
set -euo pipefail
cd /opt/luckyjet
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cat > "$stage/publish_average.py" <<'PY'
import json
import os
import sqlite3
from itertools import groupby
from statistics import median, quantiles
from contextlib import closing
from pathlib import Path

out = Path("/var/lib/luckyjet-history/average.json")
with closing(sqlite3.connect("file:/home/jetcollector/history.db?mode=rw", uri=True, timeout=15)) as db:
    db.execute("PRAGMA query_only=ON")
    db.execute("BEGIN")
    count, mean, latest = db.execute("""
        SELECT count(*), avg(multiplier), max(observed_at)
        FROM rounds WHERE source='luckyjet_real'
    """).fetchone()
    reached = db.execute("""
        SELECT count(*) FROM rounds WHERE source='luckyjet_real' AND multiplier >= ?
    """, (mean,)).fetchone()[0]
    levels = (1.5, 2, 3, 5)
    columns = ", ".join("COUNT(CASE WHEN multiplier >= ? THEN 1 END)" for _ in levels)
    totals = db.execute(f"SELECT {columns} FROM rounds WHERE source='luckyjet_real'", levels).fetchone()
    hits = dict(zip(levels, totals))
    recent_count, recent_mean = db.execute("""
        SELECT count(*), avg(multiplier) FROM (
            SELECT multiplier FROM rounds WHERE source='luckyjet_real'
            ORDER BY observed_at DESC, rowid DESC LIMIT 1000
        )
    """).fetchone()
    sample = db.execute("""
        SELECT observed_at, multiplier, round_id FROM rounds WHERE source='luckyjet_real'
        ORDER BY observed_at DESC, rowid DESC LIMIT 1100
    """).fetchall()
forecast = None
if len(sample) >= 100:
    values = [v for _, v, _ in sample[:1000]]
    lo, _, hi = quantiles(values, n=4, method="inclusive")
    # Rows first seen together must not be used to predict one another.
    history, errors = [], []
    for _, batch in groupby(reversed(sample), key=lambda row: row[0]):
        batch_values = [v for _, v, _ in batch]
        if len(history) >= 100:
            prior = median(history[-1000:])
            errors.extend(abs(prior - actual) for actual in batch_values)
        history.extend(batch_values)
    errors = errors[-100:]
    forecast = dict(point=median(values), low=lo, high=hi, n=len(values),
                    error=median(errors) if errors else None, checks=len(errors),
                    last_id=sample[0][2])
tmp = out.with_suffix(".tmp")
tmp.write_text(json.dumps(dict(forecast=forecast, hits=hits, count=count, mean=mean, latest=latest,
                               reached=reached, recent_count=recent_count, recent_mean=recent_mean)))
tmp.chmod(0o640)
os.replace(tmp, out)
PY
python3 - "$stage" <<'PY'
import ast, sys
from pathlib import Path
from textwrap import indent
stage = Path(sys.argv[1])
compile((stage/"publish_average.py").read_text(), "publish_average.py", "exec")
source = Path("bot.py").read_text()
if 'Command("average")' not in source:
    tree = ast.parse(source)
    handler = next(n for n in ast.walk(tree) if isinstance(n, ast.AsyncFunctionDef) and n.name == "history")
    idx = handler.decorator_list[0].lineno - 1
    lines = source.splitlines(True)
    pad = lines[idx][:len(lines[idx])-len(lines[idx].lstrip())]
    code = r'''@dp.message(Command("average"))
async def average(message):
    if message.chat.type != "private" or message.from_user is None:
        return
    try:
        with closing(sqlite3.connect("file:/opt/luckyjet/data.db?mode=ro", uri=True)) as db:
            active = db.execute("SELECT 1 FROM users WHERE id=? AND active=1",
                                (message.from_user.id,)).fetchone()
        if not active:
            await message.answer("Статистика доступна после активации.")
            return
        data = json.loads(Path("/var/lib/luckyjet-history/average.json").read_text())
        n = data["count"]
        if not n:
            await message.answer("Сбор начался. Подтверждённых реальных раундов пока нет.")
            return
        text = (f"Средний коэффициент за {n} записанных раундов: {data['mean']:.2f}×\n"
                f"Достигли этого среднего: {data['reached']} из {n} ({data['reached']/n:.1%}).")
        if n > data["recent_count"]:
            text += f"\nЗа последние {data['recent_count']}: {data['recent_mean']:.2f}×."
        text += f"\nПоследняя запись (UTC): {data['latest'][:19].replace('T',' ')}"
        await message.answer(text + "\nЭто статистика завершённых раундов. Редкие высокие значения могут заметно поднять среднее.")
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError):
        logging.exception("Ошибка /average")
        await message.answer("Статистика временно недоступна.")

'''
    lines.insert(idx, indent(code,pad))
    source = "".join(lines)
    source = source.replace("Не прогнозирует исход игры.',reply_markup", "Не прогнозирует исход игры.\\nСредний коэффициент — /average',reply_markup")
compile(source, "bot.py", "exec")
(stage/"bot.py").write_text(source)
PY
install -m 644 "$stage/publish_average.py" /opt/jet-monitor/publish_average.py
cat > /etc/systemd/system/luckyjet-average.service <<'UNIT'
[Unit]
Description=Calculate Lucky Jet historical averages
[Service]
Type=oneshot
User=jetcollector
ExecStart=/usr/bin/python3 /opt/jet-monitor/publish_average.py
UNIT
cat > /etc/systemd/system/luckyjet-average.timer <<'UNIT'
[Unit]
Description=Refresh Lucky Jet historical averages
[Timer]
OnBootSec=15
OnUnitInactiveSec=60
AccuracySec=5
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl start luckyjet-average.service
runuser -u luckyjet -- test -r /var/lib/luckyjet-history/average.json
systemctl enable --now luckyjet-average.timer
backup=$(mktemp /opt/luckyjet/bot.py.before-average.XXXXXX)
cp -p bot.py "$backup"
install -m 644 "$stage/bot.py" bot.py
if systemctl restart luckyjet-bot.service && sleep 3 && systemctl is-active --quiet luckyjet-bot.service; then
  echo "Готово. Отправь /average в Telegram."
else
  cp -p "$backup" bot.py
  systemctl restart luckyjet-bot.service
  echo "Восстановлена предыдущая версия bot.py" >&2
  exit 1
fi
