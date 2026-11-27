#!/usr/bin/env bash
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
bash "$src/scripts/install-webview.sh"
cd /opt/luckyjet
if grep -q 'Lucky Jet PRO —' bot.py; then
  cp -p bot.py "bot.py.before-brand-$(date +%s)"
  sed -i 's/Lucky Jet PRO —/GOLDEN KEF —/g' bot.py
  systemctl restart luckyjet-bot.service
fi
install -m 644 "$src/scripts/set-display-name.py" /opt/luckyjet/set-display-name.py
systemd-run --quiet --wait --pipe --collect -p User=luckyjet -p EnvironmentFile=/opt/luckyjet/.env /usr/bin/python3 /opt/luckyjet/set-display-name.py
