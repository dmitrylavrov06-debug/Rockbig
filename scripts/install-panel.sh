#!/usr/bin/env bash
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
cd /opt/luckyjet
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp "$project/telegram_panel.py" "$stage/"
python3 - "$stage" <<'PY'
import ast
import sys
from pathlib import Path
stage = Path(sys.argv[1])
compile((stage/"telegram_panel.py").read_text(), "telegram_panel.py", "exec")
src = Path("bot.py").read_text()
if "from telegram_panel import router as panel_router" not in src:
    tree = ast.parse(src)
    start, = [n for n in ast.walk(tree) if isinstance(n, ast.AsyncFunctionDef) and n.name == "start"]
    inline, = [k.value for k in ast.walk(start) if isinstance(k, ast.keyword) and k.arg == "inline_keyboard"]
    if not isinstance(inline, ast.List):
        sys.exit("Неизвестная разметка кнопок /start")
    code = src.encode()
    lines = code.splitlines(True)
    end = sum(map(len,lines[:inline.end_lineno-1])) + inline.end_col_offset-1
    code = code[:end] + ',[InlineKeyboardButton(text="Статистика раундов",callback_data="panel:home")]'.encode() + code[end:]
    src = code.decode()
    polling, = [n for n in ast.walk(ast.parse(src)) if isinstance(n,ast.Await)
                and isinstance(n.value,ast.Call) and getattr(n.value.func,"attr","")=="start_polling"]
    lines = src.splitlines(True)
    i = polling.lineno-1
    pad = lines[i][:len(lines[i])-len(lines[i].lstrip())]
    lines.insert(i,pad+"from telegram_panel import router as panel_router\n"+pad+"dp.include_router(panel_router)\n")
    src = "".join(lines)
compile(src,"bot.py","exec")
(stage/"bot.py").write_text(src)
PY
backup=$(mktemp -d /opt/luckyjet/before-panel-XXXXXX)
cp -p bot.py "$backup"
if [ -f telegram_panel.py ]; then cp -p telegram_panel.py "$backup"; fi
install -m 644 "$stage/telegram_panel.py" telegram_panel.py
install -m 644 "$stage/bot.py" bot.py
if systemctl restart luckyjet-bot && sleep 3 && systemctl is-active --quiet luckyjet-bot; then
  echo "Панель установлена. Отправь /menu в Telegram."
else
  cp -p "$backup/bot.py" bot.py
  if [ -f "$backup/telegram_panel.py" ]; then cp -p "$backup/telegram_panel.py" telegram_panel.py; fi
  systemctl restart luckyjet-bot
  exit 1
fi
