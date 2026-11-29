#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
[[ $EUID == 0 ]]
git pull --ff-only
python3 -m py_compile main.py web_login.py web_accounts.py scripts/build-public-site.py
python3 -m unittest discover -s tests -p "test_web*.py"
# Deploy the website API independently of the Telegram and collector services.
exec 9>/run/lock/luckyjet-update.lock
flock -w 60 9
api_backup=$(mktemp -d /var/backups/goldenkef-web.XXXXXX)
api_files=(main.py partner.py web_login.py web_accounts.py)
for f in "${api_files[@]}"; do
    if [[ -e "/opt/luckyjet/$f" ]]; then cp -a "/opt/luckyjet/$f" "$api_backup/"; fi
done
restore_api(){
    trap - ERR
    for f in "${api_files[@]}"; do
        if [[ -e "$api_backup/$f" ]]; then cp -a "$api_backup/$f" "/opt/luckyjet/$f"; fi
    done
    systemctl restart luckyjet-web.service
    echo "Не удалось обновить веб-API. Резервная копия: $api_backup" >&2
    exit 1
}
trap restore_api ERR
for f in "${api_files[@]}"; do install -m 644 "$f" "/opt/luckyjet/$f"; done
systemctl restart luckyjet-web.service
verify_dashboard(){
    local code
    code=$(curl --retry 6 --retry-connrefused --retry-delay 1 --max-time 10 -sS -o /dev/null -w '%{http_code}' "$1")
    [[ "$code" == 401 ]]
}
verify_dashboard http://127.0.0.1:8765/api/site/app/dashboard
trap - ERR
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
revision=$(git rev-parse --short HEAD)
curl --max-time 20 -fsSL "https://goldenkef.xyz/?release=$revision" | grep -F 'id="getSignal"' >/dev/null
for path in /app/; do
    curl --max-time 20 -fsSL "https://goldenkef.xyz${path}?release=$revision" | cmp - index.html || {
        echo "Домен отдаёт другую версию страницы $path" >&2
        exit 1
    }
done
verify_dashboard "https://goldenkef.xyz/api/site/app/dashboard?release=$revision"
echo "GOLDEN KEF $revision опубликован. Главная, /app/ и API проверены."
