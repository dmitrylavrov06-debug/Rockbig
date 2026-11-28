#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
install -d -m 0755 /opt/luckyjet-monitor
install -m 0644 backup-databases.py /opt/luckyjet-monitor/
install -d -m 0700 /var/backups/luckyjet
cat >/etc/systemd/system/luckyjet-backup.service <<'EOF'
[Unit]
Description=Verified Lucky Jet SQLite backups
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /opt/luckyjet-monitor/backup-databases.py
TimeoutStartSec=300
UMask=0077
NoNewPrivileges=true
ProtectSystem=strict
ReadWritePaths=/var/backups/luckyjet
PrivateTmp=true
EOF
cat >/etc/systemd/system/luckyjet-backup.timer <<'EOF'
[Unit]
Description=Lucky Jet backup every six hours
[Timer]
OnCalendar=*-*-* 00,06,12,18:00:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl start luckyjet-backup.service
systemctl enable --now luckyjet-backup.timer
systemctl list-timers luckyjet-backup.timer --all --no-pager
ls -lh /var/backups/luckyjet
