#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m py_compile bot.py
install -m 0644 bot.py /opt/luckyjet/bot.py
systemctl restart luckyjet-bot.service
systemctl is-active luckyjet-bot.service
