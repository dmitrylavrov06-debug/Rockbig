#!/usr/bin/env bash
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
cd /opt/luckyjet
backup=$(mktemp -d /opt/luckyjet/web-backup-XXXXXX)
cp -p main.py index.html "$backup/"
python3 -m py_compile "$src/main.py" "$src/partner.py"
install -m 644 "$src/partner.py" /opt/luckyjet/partner.py
runuser -u luckyjet -- python3 - <<'INIT'
import os
from pathlib import Path
import secrets
import partner
partner.initialize()
key = Path("/var/lib/luckyjet-admin/postback.key")
try:
    fd = os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
except FileExistsError:
    pass
else:
    with os.fdopen(fd, "w") as out:
        out.write(secrets.token_hex(32))
INIT
install -m 644 "$src/scripts/publish-round-view.py" /opt/jet-monitor/publish-round-view.py
cat > /etc/systemd/system/luckyjet-round-view.service <<'UNIT'
[Unit]
Description=Publish per-round Web App values
[Service]
User=jetcollector
ExecStart=/usr/bin/python3 /opt/jet-monitor/publish-round-view.py
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable luckyjet-round-view.service
systemctl restart luckyjet-round-view.service
for attempt in {1..30}; do
  if runuser -u luckyjet -- test -r /var/lib/luckyjet-history/round-view.json; then break; fi
  sleep 1
done
runuser -u luckyjet -- test -r /var/lib/luckyjet-history/round-view.json
systemctl is-active --quiet luckyjet-round-view.service
restore(){
  cp -p "$backup/main.py" "$backup/index.html" .
  systemctl restart luckyjet-web.service
}
install -m 644 "$src/main.py" main.py
install -d -m 755 /opt/luckyjet/assets
install -m 644 "$src/assets/golden-kef.webp" assets/golden-kef.webp
install -m 644 "$src/index.html" index.html
systemctl restart luckyjet-web.service || { restore; exit 1; }
for attempt in {1..15}; do
  if curl -fsS http://127.0.0.1:8765/openapi.json | python3 -c 'import sys,json;sys.exit("/api/dashboard" not in json.load(sys.stdin)["paths"])' 2>/dev/null; then
    echo "Web App обновлён. Резервная копия: $backup"
    exit 0
  fi
  sleep 1
done
restore
echo "Восстановлена предыдущая версия Web App." >&2
exit 1
