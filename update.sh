#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")"
[[ $EUID == 0 ]] || { echo "Run as root"; exit 1; }
exec 9>/run/lock/luckyjet-update.lock
flock -n 9 || { echo "Another update is running"; exit 1; }
git diff --quiet && git diff --cached --quiet || { echo "Local tracked changes; aborting"; exit 1; }
git pull --ff-only
bash scripts/preflight.sh
sources=(bot.py admin_history.py partner.py support.py telegram_panel.py analytics_bot.py admin_technical.py server_health.py main.py index.html assets/golden-kef.webp assets/onboarding/welcome.jpg assets/onboarding/registration.jpg assets/onboarding/deposit.jpg assets/onboarding/access.jpg scripts/monitor-history.py server_health.py scripts/backup-databases.py scripts/publish-round-view.py)
targets=(/opt/luckyjet/bot.py /opt/luckyjet/admin_history.py /opt/luckyjet/partner.py /opt/luckyjet/support.py /opt/luckyjet/telegram_panel.py /opt/luckyjet/analytics_bot.py /opt/luckyjet/admin_technical.py /opt/luckyjet/server_health.py /opt/luckyjet/main.py /opt/luckyjet/index.html /opt/luckyjet/assets/golden-kef.webp /opt/luckyjet/assets/onboarding/welcome.jpg /opt/luckyjet/assets/onboarding/registration.jpg /opt/luckyjet/assets/onboarding/deposit.jpg /opt/luckyjet/assets/onboarding/access.jpg /opt/luckyjet-monitor/monitor-history.py /opt/luckyjet-monitor/server_health.py /opt/luckyjet-monitor/backup-databases.py /opt/jet-monitor/publish-round-view.py)
owners=(bot bot 'bot web analytics' 'bot analytics' bot analytics analytics analytics web web web bot bot bot bot monitor monitor '' round-view)
# The Aviator exporter is installed separately on hosts with a local feed.
aviator_exporter=/opt/jet-monitor/publish-aviator-history.py
if [[ -f "$aviator_exporter" ]]; then
  sources+=(scripts/publish-aviator-history.py)
  targets+=("$aviator_exporter")
  owners+=('')
fi
declare -A restart=()
changed=()
for i in "${!sources[@]}"; do
  test -f "${sources[i]}" && test -f "${targets[i]}" || { echo "Missing file: ${sources[i]} or ${targets[i]}"; exit 1; }
  if ! cmp -s "${sources[i]}" "${targets[i]}"; then
    changed+=("$i")
    if [[ ${targets[i]} == "$aviator_exporter" ]]; then restart[aviator-history.service]=1; fi
    for unit in ${owners[i]}; do restart["luckyjet-$unit.service"]=1; done
  fi
done
# Do not overwrite locally injected handlers without explicit review.
if grep -q 'Command("average")' /opt/luckyjet/bot.py && ! grep -q 'Command("average")' bot.py; then echo "Local /average handler missing in repository; aborting"; exit 1; fi
if grep -q 'include_router(panel_router)' /opt/luckyjet/bot.py && ! grep -q 'include_router(panel_router)' bot.py; then echo "Local panel router missing in repository; aborting"; exit 1; fi
for unit in "${!restart[@]}"; do systemctl is-active --quiet "$unit" || { echo "Service not active: $unit"; exit 1; }; done
if (( ${#changed[@]} == 0 )); then echo "Already up to date"; exit 0; fi
install -d -m 0700 /var/backups/luckyjet-releases
backup=$(mktemp -d /var/backups/luckyjet-releases/release-XXXXXXXX)
git rev-parse HEAD > "$backup/target-commit"
for i in "${changed[@]}"; do cp -a --parents "${targets[i]}" "$backup"; done
rollback(){
  trap - ERR
  set +e
  echo "Update failed; restoring files from $backup" >&2
  failed=0
  for i in "${changed[@]}"; do cp -a "$backup${targets[i]}" "${targets[i]}" || failed=1; done
  for unit in "${!restart[@]}"; do systemctl restart "$unit" || failed=1; done
  if (( failed )); then echo "Rollback incomplete; manual recovery required" >&2; fi
  exit 1
}
trap rollback ERR
for i in "${changed[@]}"; do
  echo "Updating ${targets[i]}"
  install -m 0644 "${sources[i]}" "${targets[i]}"
done
for unit in "${!restart[@]}"; do systemctl restart "$unit"; done
sleep 8
for unit in "${!restart[@]}"; do systemctl is-active --quiet "$unit"; done
if [[ -v 'restart[luckyjet-web.service]' ]]; then
  curl --max-time 10 -fsS http://127.0.0.1:8765/openapi.json | python3 -c 'import json,sys; assert "/api/dashboard" in json.load(sys.stdin)["paths"]'
fi
if [[ -v 'restart[luckyjet-web.service]' ]]; then
  bash scripts/check-admin.sh
fi
trap - ERR
echo "Update complete. Previous files: $backup"
