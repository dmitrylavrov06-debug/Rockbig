#!/usr/bin/env bash
# Ubuntu 24.04, distro Nginx. Run after creators/install.sh, as root.
set -Eeuo pipefail
umask 022
export LC_ALL=C
fail() { echo "Ошибка. $*" >&2; exit 1; }
[[ $EUID == 0 ]] || fail 'Нужен запуск через sudo.'
[[ $# == 1 || ( $# == 2 && $2 == renew ) ]] || fail 'Укажи публичный IPv4.'
ip=$1
python3 - "$ip" <<'PY' || fail 'Нужен публичный IPv4.'
import ipaddress, sys
ip=ipaddress.IPv4Address(sys.argv[1])
if not ip.is_global or ip.is_multicast or str(ip)!=sys.argv[1]: sys.exit(1)
PY
base=/opt/r50-creators
envfile=/etc/r50-creators/server.env
venv=$base/ip-certbot
acme=/etc/r50-creators/acme
live=$acme/live/r50-ip
web=/var/www/r50-ip-acme
challenge=$web/.well-known/acme-challenge
sites=/etc/nginx/sites-enabled
http=$sites/zz-r50-ip-challenge.conf
tls=$sites/zz-r50-creators-tls.conf
helper=$base/enable-ip.sh
unit=/etc/systemd/system/r50-ip-renew
url=https://$ip:8443
exec 9>/run/r50-creators-install.lock
flock -n 9 || fail 'Другая настройка уже выполняется.'
[[ -f $envfile && -d $sites ]] || fail 'Нужны установленный кабинет и Nginx с sites-enabled.'
systemctl is-active --quiet nginx || fail 'Nginx не запущен.'
port=$(sed -n 's/^PORT=//p' "$envfile")
[[ $port =~ ^1309[0-9]$ ]] || fail 'Неверный локальный порт.'
grep -Fxq 'BIND=127.0.0.1' "$envfile" || fail 'Проверь локальный адрес кабинета.'
tmp=$(mktemp -d /run/r50-ip.XXXXXXXX)
temp_http=0 new_tls=0 new_timer=0 changed=0 probe=''
cleanup() {
  local rc=$?
  trap - EXIT INT TERM HUP
  set +e
  if [[ -n $probe ]]; then rm -f "$probe"; fi
  if (( temp_http )); then rm -f "$http"; fi
  if (( rc != 0 )); then
    if (( new_timer )); then
      systemctl disable --now r50-ip-renew.timer
      rm -f "$unit.timer" "$unit.service" "$helper"
      systemctl daemon-reload
    fi
    if (( new_tls )); then rm -f "$tls"; fi
    if (( changed )); then
      cp -p "$tmp/before" "$envfile" && systemctl restart r50-creators
      echo 'Проверь статус r50-creators после отката.' >&2
    fi
  fi
  if (( temp_http || (rc != 0 && new_tls) )); then nginx -t && systemctl reload nginx; fi
  rm -rf "$tmp"
  exit "$rc"
}
trap cleanup EXIT
trap 'exit 1' INT TERM HUP

reload_nginx() {
  nginx -t 2>"$tmp/check" || { cat "$tmp/check" >&2; fail 'Nginx не принял настройки.'; }
  if grep -Fq "conflicting server name \"$ip\"" "$tmp/check"; then fail 'IP уже используется в Nginx.'; fi
  systemctl reload nginx
}
verify_site() {
  for _ in {1..20}; do
    if curl --noproxy '*' --connect-to "$ip:8443:127.0.0.1:8443" -fsS --max-time 5 "$url/cabinet" -o "$tmp/page" 2>"$tmp/error" &&
        grep -q '/client.js' "$tmp/page" &&
        curl --noproxy '*' --connect-to "$ip:8443:127.0.0.1:8443" -fsS --max-time 5 "$url/healthz" 2>"$tmp/error" | grep -q '"ok":true'; then
      return 0
    fi
    sleep 1
  done
  cat "$tmp/error" >&2
  fail 'Не удалось проверить кабинет по HTTPS.'
}
get_certificate() {
  local token
  [[ ! -e $http && ! -L $http ]] || fail "Путь занят $http"
  install -d -m755 "$web" "$web/.well-known" "$challenge"
  cat > "$tmp/http" <<EOF
# Temporary R50 IP validation
server {
    listen 80;
    server_name $ip;
    location ^~ /.well-known/acme-challenge/ { root $web; try_files \$uri =404; }
    location / { return 404; }
}
EOF
  token=$(openssl rand -hex 24)
  probe=$challenge/$token
  printf '%s' "$token" > "$probe"
  chmod 644 "$probe"
  temp_http=1
  install -m644 "$tmp/http" "$http"
  reload_nginx
  for _ in {1..12}; do
    if curl -fs --noproxy '*' --max-time 3 -H "Host: $ip" "http://127.0.0.1/.well-known/acme-challenge/$token" -o "$tmp/token" &&
        cmp -s "$probe" "$tmp/token"; then break; fi
    sleep 1
  done
  cmp -s "$probe" "$tmp/token" || fail 'Nginx не обслуживает проверку IP на порту 80.'
  rm -f "$probe"
  probe=''
  local args=(--config /dev/null --config-dir "$acme" --work-dir /var/lib/r50-ip-acme --logs-dir /var/log/r50-ip-acme --cert-name r50-ip --no-directory-hooks)
  if [[ ${2:-} == renew ]]; then
    "$venv/bin/certbot" renew "${args[@]}" --non-interactive --no-random-sleep-on-renew
  else
    "$venv/bin/certbot" certonly "${args[@]}" --preferred-profile shortlived --webroot -w "$web" --ip-address "$ip" \
      --register-unsafely-without-email --no-eff-email --keep-until-expiring
  fi
  rm -f "$http"
  reload_nginx
  temp_http=0
  openssl x509 -in "$live/fullchain.pem" -noout -checkend 86400 || fail 'Сертификат не продлён.'
}

if [[ ${2:-} == renew ]]; then
  [[ -f $tls ]] || fail 'Конфигурация HTTPS не найдена.'
  grep -Fxq "ORIGIN=$url" "$envfile" || fail 'Адрес кабинета изменился.'
  if openssl x509 -noout -checkend 172800 -in "$live/fullchain.pem" >/dev/null; then exit 0; fi
  get_certificate "$ip" renew
  verify_site
  exit 0
fi
systemctl is-active --quiet r50-creators || fail 'Кабинет не запущен.'
if grep -Fxq "ORIGIN=$url" "$envfile" && [[ -f $tls && -f $helper ]]; then
  systemctl enable --now r50-ip-renew.timer
  verify_site
  echo "Готово  $url/cabinet"
  exit 0
fi
grep -Fxq TRUST_PROXY=0 "$envfile" || fail 'Прокси уже настроен.'
grep -Fxq "ORIGIN=http://127.0.0.1:$port" "$envfile" || fail 'В кабинете уже настроен другой адрес.'
curl --noproxy '*' -fsS --max-time 5 "http://127.0.0.1:$port/healthz" | grep -q '"ok":true' || fail 'Локальный кабинет не отвечает.'
for path in "$tls" "$http" "$helper" "$unit.timer" "$unit.service"; do
  [[ ! -e $path && ! -L $path ]] || fail "Путь занят $path"
done
nginx -t
ss -H -ltn 'sport = :8443' >"$tmp/listen"
[[ ! -s $tmp/listen ]] || fail 'Порт 8443 занят. Другие службы не менялись.'
if ! python3 -c 'import venv,ensurepip' 2>/dev/null; then
  apt-get update
  apt-get install -y --no-install-recommends python3-venv
fi
python3 -m venv "$venv"
"$venv/bin/python" -m pip install --disable-pip-version-check --quiet 'certbot==5.11.0'
install -d -m700 "$acme"
get_certificate "$ip"
cat > "$tmp/tls" <<EOF
# R50 creator dashboard
server {
    listen 8443 ssl;
    server_name $ip;
    ssl_certificate $live/fullchain.pem;
    ssl_certificate_key $live/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    location / {
        proxy_pass http://127.0.0.1:$port;
        proxy_set_header Host \$http_host;
        proxy_set_header X-Forwarded-For \$remote_addr;
        proxy_set_header X-Forwarded-Proto https;
    }
}
EOF
cat > "$tmp/service" <<EOF
[Unit]
Description=Renew creator dashboard IP certificate
After=network-online.target nginx.service
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=$helper $ip renew
TimeoutStartSec=10min
EOF
cat > "$tmp/timer" <<'EOF'
[Unit]
Description=Check creator dashboard certificate every six hours

[Timer]
OnCalendar=*-*-* 00,06,12,18:00:00
RandomizedDelaySec=15m
Persistent=true

[Install]
WantedBy=timers.target
EOF
cp -p "$envfile" "$tmp/before"
new_tls=1
install -m644 "$tmp/tls" "$tls"
nginx -t
changed=1
sed -i -e "s|^ORIGIN=.*|ORIGIN=$url|" -e 's/^TRUST_PROXY=.*/TRUST_PROXY=1/' "$envfile"
systemctl restart r50-creators
reload_nginx
verify_site
new_timer=1
install -m700 "$0" "$helper"
install -m644 "$tmp/service" "$unit.service"
install -m644 "$tmp/timer" "$unit.timer"
systemctl daemon-reload
systemctl enable --now r50-ip-renew.timer
systemctl is-active --quiet r50-ip-renew.timer
if command -v ufw >/dev/null && ufw status | grep -q '^Status: active'; then
  ufw allow from 0.0.0.0/0 to any port 8443 proto tcp comment 'R50 creators HTTPS'
fi
echo "Готово  $url/cabinet"
echo 'HTTPS проверен на сервере. Проверь открытие с телефона через мобильную сеть.'
