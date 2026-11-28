#!/usr/bin/env bash
set -euo pipefail
cd /opt/luckyjet
test -r analytics_bot.py
conf=/etc/luckyjet-analytics.env
if [[ ! -s "$conf" || ${1:-} == --new-token ]]; then
  pid=$(systemctl show -p MainPID --value luckyjet-bot.service)
  python3 - "$pid" "$conf" <<'PY'
import getpass, json, os, re, sys, tempfile
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError
pid, name = sys.argv[1:]
if pid == "0":
    sys.exit("Сначала запусти luckyjet-bot.service.")
cfg = dict(item.split(b"=",1) for item in Path(f"/proc/{pid}/environ").read_bytes().split(b"\0") if b"=" in item)
admin = int(cfg[b"ADMIN_ID"])
token = getpass.getpass("Токен НОВОГО бота от BotFather (ввод скрыт): ").strip()
if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token) or token.split(":")[0] == cfg[b"BOT_TOKEN"].decode().split(":")[0]:
    sys.exit("Требуется токен отдельного бота.")
try:
    with urlopen("https://api.telegram.org/bot"+token+"/getMe",timeout=15) as response:
        user = json.load(response)["result"]["username"]
except (URLError,OSError,ValueError,KeyError):
    sys.exit("Не удалось подтвердить токен в Telegram.")
with tempfile.NamedTemporaryFile(mode="w",dir="/etc",delete=False) as f:
    f.write(f"ANALYTICS_BOT_TOKEN={token}\nADMIN_ID={admin}\n")
os.replace(f.name,name)
print(f"Бот аналитики: @{user}")
PY
fi
cat > /etc/systemd/system/luckyjet-analytics.service <<'UNIT'
[Unit]
Description=Golden Kef private analytics bot
After=network-online.target
[Service]
User=luckyjet
WorkingDirectory=/opt/luckyjet
EnvironmentFile=/etc/luckyjet-analytics.env
StateDirectory=luckyjet-analytics
ProtectSystem=strict
NoNewPrivileges=true
ExecStart=/usr/bin/python3 /opt/luckyjet/analytics_bot.py
Restart=on-failure
RestartSec=5
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable luckyjet-analytics.service
systemctl restart luckyjet-analytics.service
systemctl is-active luckyjet-analytics.service
