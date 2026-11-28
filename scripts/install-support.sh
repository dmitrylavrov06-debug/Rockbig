#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m py_compile support.py bot.py analytics_bot.py
install -m 0644 support.py bot.py analytics_bot.py /opt/luckyjet/
systemctl restart luckyjet-bot.service luckyjet-analytics.service
systemctl is-active luckyjet-bot.service luckyjet-analytics.service
