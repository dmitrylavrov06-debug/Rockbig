#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m py_compile server_health.py analytics_bot.py scripts/monitor-history.py
install -m 0644 server_health.py /opt/luckyjet/server_health.py
install -m 0644 analytics_bot.py /opt/luckyjet/analytics_bot.py
bash scripts/install-monitor.sh
systemctl restart luckyjet-analytics.service
systemctl is-active luckyjet-analytics.service luckyjet-monitor.service
