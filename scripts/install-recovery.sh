#!/usr/bin/env bash
set -euo pipefail
units=(luckyjet-bot luckyjet-web luckyjet-analytics luckyjet-history luckyjet-round-view luckyjet-monitor nginx)
for unit in "${units[@]}"; do
  test "$(systemctl show "$unit.service" -p LoadState --value)" = loaded
done
for unit in "${units[@]}"; do
  dir="/etc/systemd/system/$unit.service.d"
  install -d -m 0755 "$dir"
  cat >"$dir/90-luckyjet-recovery.conf" <<'EOF'
[Unit]
StartLimitIntervalSec=300
StartLimitBurst=5
[Service]
RestartSec=10s
EOF
done
systemctl daemon-reload
for unit in "${units[@]}"; do
  echo "=== $unit ==="
  systemctl show "$unit.service" -p ActiveState -p Restart -p RestartUSec -p StartLimitIntervalUSec -p StartLimitBurst
done
