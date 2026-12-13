#!/usr/bin/env bash
# Set a custom admin password on an existing R50 creators installation.
set +x
set -euo pipefail
umask 077
die() { echo "$*" >&2; exit 1; }
[[ $EUID == 0 && -t 0 && -t 2 ]] || die 'Запусти через sudo в интерактивном терминале.'
cd /opt/r50-creators/current
cfg=/etc/r50-creators/server.env
[[ -x ./node && -s server.mjs && -s /var/lib/r50-creators/app.sqlite ]] || die 'Кабинет или база не найдены.'
grep -Fxq 'DATA=/var/lib/r50-creators' "$cfg" || die 'Проверь путь к базе.'
unset first second
IFS= read -r -s -p 'Новый пароль admin (16–128 символов): ' first
printf '\n' >&2
IFS= read -r -s -p 'Повтори пароль: ' second
printf '\n' >&2
[[ "$first" == "$second" ]] || die 'Пароли не совпали. Пароль не изменён.'
unset second
printf '%s' "$first" | ./node -e '
  const p=require("node:fs").readFileSync(0,"utf8");
  if(p.length<16 || p.length>128 || !p.trim() || /[\x00-\x1f\x7f]/.test(p)) process.exit(1)
' || die 'Нужен пароль длиной 16–128 символов без управляющих знаков. Пароль не изменён.'
exec 9>/run/r50-creators-install.lock
flock -n 9 || die 'Другая операция уже выполняется. Повтори позже.'
systemctl is-active --quiet r50-creators || die 'Служба кабинета не запущена.'
trap 'systemctl start r50-creators' EXIT
systemctl stop r50-creators
# Use stdin rather than placing the password in argv, a file or the unit configuration.
printf '%s' "$first" | systemd-run --quiet --wait --pipe --collect \
  --uid=r50-creators --gid=r50-creators \
  -p WorkingDirectory=/opt/r50-creators/current -p "EnvironmentFile=$cfg" \
  /opt/r50-creators/current/node -e '
    process.env.ADMIN_INIT=require("node:fs").readFileSync(0,"utf8");
    process.argv.push("--reset-admin");
    import("./server.mjs").catch(()=>process.exit(1))
  ' || die 'Не удалось выполнить смену пароля.'
unset first
echo 'Пароль admin изменён. Предыдущие сеансы администратора завершены.'
systemctl start r50-creators
trap - EXIT
port=$(sed -n 's/^PORT=//p' "$cfg")
[[ $port =~ ^1309[0-9]$ ]] || die 'Проверь порт службы.'
for _ in {1..15}; do
  if curl --noproxy '*' -fs --max-time 2 "http://127.0.0.1:$port/healthz" | grep -q '"ok":true'; then
    echo 'Кабинет запущен. Войди с новым паролем.'
    exit 0
  fi
  sleep 1
done
die 'Пароль сохранён. Проверь состояние службы через systemctl status r50-creators.'
