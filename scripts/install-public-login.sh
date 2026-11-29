#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
[[ $EUID == 0 ]]
git pull --ff-only
python3 -m py_compile main.py web_login.py web_accounts.py scripts/build-public-site.py
python3 -m unittest discover -s tests -p "test_web*.py"
install -m 644 web_login.py /opt/luckyjet/web_login.py
install -m 644 web_accounts.py /opt/luckyjet/web_accounts.py
bash update.sh
bash scripts/install-public-stats.sh
conf=/etc/nginx/sites-available/goldenkef-public
backup=$(mktemp /var/backups/goldenkef-nginx.XXXXXX)
cp -a "$conf" "$backup"
trap 'cp -a "$backup" "$conf"; nginx -t && systemctl reload nginx' ERR
python3 - "$conf" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1])
s=p.read_text()
marker='    location /api/site/ {'
if marker not in s:
    anchor='    location / {'
    if s.count(anchor)!=1 or 'ssl_certificate' not in s:
        raise SystemExit('Unexpected nginx configuration; inspect manually')
    s=s.replace(anchor,'''    location /api/site/ {
        proxy_pass http://127.0.0.1:8765;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        client_max_body_size 16k;
        add_header Cache-Control "no-store" always;
    }
'''+anchor)
if "proxy_set_header X-Real-IP $remote_addr;" not in s:
    anchor="    location /api/site/ {"
    if s.count(anchor)!=1:
        raise SystemExit("Unexpected API proxy configuration")
    s=s.replace(anchor,anchor+"\n        proxy_set_header X-Real-IP $remote_addr;")
support_location='    location ^~ /api/site/app/support/ {'
if support_location not in s:
    s=s.replace(marker,support_location+"""
        proxy_pass http://127.0.0.1:8765;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        client_max_body_size 768k;
        add_header Cache-Control "no-store" always;
    }
"""+marker)
p.write_text(s)
PY
nginx -t
systemctl reload nginx
sleep 2
test "$(curl --max-time 15 -sS -o /dev/null -w '%{http_code}' https://goldenkef.xyz/api/site/profile)" = 401
test "$(curl --max-time 15 -sS -o /dev/null -w '%{http_code}' https://goldenkef.xyz/api/site/account/profile)" = 401
curl --max-time 15 -fsS https://goldenkef.xyz/app/profile/ | grep -F "Создать аккаунт" >/dev/null
trap - ERR
echo "Website accounts deployed; test registration, login and logout in browser."
