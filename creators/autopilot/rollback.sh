#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || exit 1
base=/opt/r50-creators
cd "$base/autopilot-backup"
sha256sum -c original.sha256
if [[ ${1:-} != --failed-install ]]; then
 exec 9>/run/r50-creators-install.lock
 flock -n 9 || exit 1
 (cd "$base/current" && sha256sum -c "$base/autopilot-backup/patched.sha256") || { echo 'Кабинет изменился после установки. Ручная проверка обязательна.';exit 1; }
fi
systemctl disable --now r50-autopilot.service 2>/dev/null || true
rm -f /etc/systemd/system/r50-autopilot.service
systemctl daemon-reload
cp -p server.mjs "$base/current/server.mjs"
cp -p public/client.js "$base/current/public/client.js"
stamp=$(date +%s)
if [[ -d "$base/current/autopilot" ]];then mv "$base/current/autopilot" "module-$stamp";fi
systemctl restart r50-creators
mv "$base/autopilot-backup" "$base/autopilot-rollback-$stamp"
echo 'Прежняя сборка кабинета восстановлена.'
