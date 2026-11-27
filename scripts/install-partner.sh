#!/usr/bin/env bash
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
bash "$src/scripts/install-webview.sh"
cd /opt/luckyjet
python3 -m py_compile "$src/admin_history.py"
backup=$(mktemp /opt/luckyjet/admin_history.py.before-partner.XXXXXX)
cp -p admin_history.py "$backup"
install -m 644 "$src/admin_history.py" admin_history.py
if systemctl restart luckyjet-bot.service && sleep 3 && systemctl is-active --quiet luckyjet-bot.service; then
  echo "Открой /admin и задай партнёрскую ссылку."
else
  cp -p "$backup" admin_history.py
  systemctl restart luckyjet-bot.service
  exit 1
fi
