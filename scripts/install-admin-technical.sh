#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m py_compile admin_technical.py analytics_bot.py server_health.py
install -m 0644 admin_technical.py server_health.py analytics_bot.py /opt/luckyjet/
systemctl restart luckyjet-analytics.service
systemctl is-active luckyjet-analytics.service
systemctl status luckyjet-analytics.service --no-pager -l
