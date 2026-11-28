#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || exit 1
cd "$(dirname "$0")/.."
pid=$(systemctl show -p MainPID --value luckyjet-bot.service)
test "$pid" -gt 0
test -s /etc/luckyjet-analytics.env
python3 - "$pid" <<'PY'
import os,re,sys,tempfile
from pathlib import Path
env=dict(x.split(b'=',1) for x in Path('/proc/'+sys.argv[1]+'/environ').read_bytes().split(b'\0') if b'=' in x)
domain=env[b'DOMAIN'].decode()
if not re.fullmatch(r'[A-Za-z0-9.-]+',domain): sys.exit('Invalid DOMAIN')
with tempfile.NamedTemporaryFile(mode='w',dir='/etc',delete=False) as f:
    f.write('DOMAIN='+domain+'\n')
os.replace(f.name,'/etc/luckyjet-support-domain.env')
PY
install -d /etc/systemd/system/luckyjet-web.service.d /etc/systemd/system/luckyjet-analytics.service.d
printf '[Service]\nEnvironmentFile=/etc/luckyjet-analytics.env\n' > /etc/systemd/system/luckyjet-web.service.d/96-support-admin.conf
printf '[Service]\nEnvironmentFile=/etc/luckyjet-support-domain.env\n' > /etc/systemd/system/luckyjet-analytics.service.d/96-support-admin.conf
systemctl daemon-reload
bash update.sh
systemctl restart luckyjet-web.service luckyjet-analytics.service
sleep 5
systemctl is-active luckyjet-web.service luckyjet-analytics.service
