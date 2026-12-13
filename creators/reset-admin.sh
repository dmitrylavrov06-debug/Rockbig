#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ $(id -u) = 0 && -t 1 ]] || { echo 'Запусти через sudo в интерактивном терминале.';exit 1; }
exec 9>/run/r50-creators-install.lock
flock -n 9
cd /opt/r50-creators/current
[[ -s /var/lib/r50-creators/app.sqlite ]] || exit 2
password=$(openssl rand -hex 16)
systemctl stop r50-creators
trap 'rm -f /run/r50-creators-init.env; systemctl start r50-creators' EXIT
printf 'ADMIN_INIT=%s\n' "$password" >/run/r50-creators-init.env
systemd-run --quiet --wait --pipe --collect --uid=r50-creators --gid=r50-creators -p WorkingDirectory=/opt/r50-creators/current -p EnvironmentFile=/etc/r50-creators/server.env -p EnvironmentFile=/run/r50-creators-init.env /opt/r50-creators/current/node /opt/r50-creators/current/server.mjs --reset-admin
printf 'Логин  admin\nНовый пароль  %s\n' "$password"
