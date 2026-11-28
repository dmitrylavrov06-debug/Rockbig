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
    src = updated
if "await send_invitation(m)" not in src:
    lines = src.splitlines(True)
    i, = [i for i, line in enumerate(lines) if "partner.visit(m.from_user.id" in line]
    indent = lines[i][:len(lines[i])-len(lines[i].lstrip())]
    lines.insert(i+1, indent+"from admin_history import send_invitation\n"+indent+"await send_invitation(m)\n")
    src = "".join(lines)
lines = src.splitlines(True)
for i, line in enumerate(lines):
    if line.strip() == "await send_invitation(m)":
        indent = line[:len(line)-len(line.lstrip())]
        lines[i] = indent+"if await send_invitation(m):\n"+indent+"    return\n"
src = "".join(lines)
compile(src, str(path), "exec")
path.write_text(src)
PATCH
install -d -m 755 assets/onboarding
for stage in welcome registration deposit access; do
  install -m 644 "$src/assets/onboarding/$stage.jpg" "assets/onboarding/$stage.jpg"
done
install -m 644 "$src/admin_history.py" admin_history.py
if [ -f telegram_panel.py ]; then
  cp -p telegram_panel.py "$backup.panel"
  install -m 644 "$src/telegram_panel.py" telegram_panel.py
fi
if systemctl restart luckyjet-bot.service && sleep 3 && systemctl is-active --quiet luckyjet-bot.service; then
  install -m 644 "$src/analytics_bot.py" /opt/luckyjet/analytics_bot.py
  install -m 755 "$src/scripts/install-analytics.sh" /opt/luckyjet/install-analytics.sh
  if systemctl is-active --quiet luckyjet-analytics.service; then systemctl restart luckyjet-analytics.service; fi
  echo "Открой /admin и задай партнёрскую ссылку."
else
  if [ -f "$backup.panel" ]; then cp -p "$backup.panel" telegram_panel.py; fi
  cp -p "$backup.bot" bot.py
  cp -p "$backup" admin_history.py
  systemctl restart luckyjet-bot.service
  exit 1
fi
