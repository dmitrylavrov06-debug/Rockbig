#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/install-public-site.sh
install -d -m 755 /opt/goldenkef-public
install -m 644 index.html /opt/goldenkef-public/mini-app.html
install -m 644 scripts/public-ui.css /opt/goldenkef-public/public-ui.css
install -m 644 scripts/public-home.html /opt/goldenkef-public/public-home.html
install -m 644 scripts/build-public-site.py /opt/goldenkef-public/build.py
cat >/etc/systemd/system/goldenkef-public.service <<'EOF'
[Unit]
Description=Refresh public historical statistics
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /opt/goldenkef-public/build.py /var/www/goldenkef
UMask=0022
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/www/goldenkef
PrivateTmp=true
EOF
cat >/etc/systemd/system/goldenkef-public.timer <<'EOF'
[Unit]
Description=Refresh public website every minute
[Timer]
OnBootSec=30s
OnUnitActiveSec=60s
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl start goldenkef-public.service
systemctl enable --now goldenkef-public.timer
systemctl is-active goldenkef-public.timer
