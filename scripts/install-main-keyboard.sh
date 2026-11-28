#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m py_compile bot.py admin_history.py
install -m 0644 bot.py admin_history.py /opt/luckyjet/
systemctl restart luckyjet-bot.service
systemctl is-active luckyjet-bot.service
