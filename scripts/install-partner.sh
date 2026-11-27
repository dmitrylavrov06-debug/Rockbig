#!/usr/bin/env bash
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
bash "$src/scripts/install-webview.sh"
cd /opt/luckyjet
python3 -m py_compile "$src/admin_history.py"
backup=$(mktemp /opt/luckyjet/admin_history.py.before-partner.XXXXXX)
cp -p admin_history.py "$backup"
cp -p bot.py "$backup.bot"
python3 - <<'PATCH'
import ast
from pathlib import Path
path = Path("bot.py")
src = path.read_text()
if "partner.visit(m.from_user.id" not in src:
    start, = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.AsyncFunctionDef) and n.name=="start"]
    if start.args.args[0].arg != "m":
        raise SystemExit("Неизвестный обработчик /start")
    lines = src.splitlines(True)
    index = start.body[0].lineno-1
    pad = lines[index][:len(lines[index])-len(lines[index].lstrip())]
    lines.insert(index, pad+'import partner\n'+pad+'if m.chat.type == "private":\n'+pad+
                 '    partner.visit(m.from_user.id, start_tag=(m.text or "").partition(" ")[2].strip())\n')
    updated = "".join(lines)
    compile(updated, str(path), "exec")
    path.write_text(updated)
PATCH
install -m 644 "$src/admin_history.py" admin_history.py
if systemctl restart luckyjet-bot.service && sleep 3 && systemctl is-active --quiet luckyjet-bot.service; then
  echo "Открой /admin и задай партнёрскую ссылку."
else
  cp -p "$backup.bot" bot.py
  cp -p "$backup" admin_history.py
  systemctl restart luckyjet-bot.service
  exit 1
fi
