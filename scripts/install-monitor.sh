#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
test -r /etc/luckyjet-analytics.env
install -d -m 0755 /opt/luckyjet-monitor
install -m 0644 monitor-history.py /opt/luckyjet-monitor/monitor-history.py
install -m 0644 ../server_health.py /opt/luckyjet-monitor/server_health.py
cat >/etc/systemd/system/luckyjet-monitor.service <<'EOF'
[Unit]
Description=Lucky Jet history freshness monitor
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=jetcollector
EnvironmentFile=/etc/luckyjet-analytics.env
StateDirectory=luckyjet-monitor
StateDirectoryMode=0700
ExecStart=/usr/bin/python3 /opt/luckyjet-monitor/monitor-history.py
Restart=always
RestartSec=10
NoNewPrivileges=true
ProtectSystem=strict
PrivateTmp=true
UMask=0077

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable luckyjet-monitor.service
systemctl restart luckyjet-monitor.service
systemctl status luckyjet-monitor.service --no-pager
