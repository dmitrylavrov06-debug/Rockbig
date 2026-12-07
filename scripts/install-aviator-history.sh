#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $EUID -eq 0 ]] || { echo "Run as root"; exit 1; }
getent passwd jetcollector >/dev/null
getent group jetcollector >/dev/null
test -d /opt/jet-monitor
test -f /home/jetcollector/aviator.db
if [[ ! -d /var/lib/aviator-history ]]; then
    install -d -o jetcollector -g jetcollector -m 0750 /var/lib/aviator-history
fi
# Do not change ownership of an existing authorized-import directory.
runuser -u jetcollector -- test -w /var/lib/aviator-history || { echo "Existing output directory is not writable by jetcollector; no ownership changes made"; exit 1; }
runuser -u jetcollector -- test -r /home/jetcollector/aviator.db
python3 -m unittest discover -s tests -p 'test_aviator_export.py'
install -o root -g root -m 0644 scripts/publish-aviator-history.py /opt/jet-monitor/publish-aviator-history.py
install -o root -g root -m 0644 deploy/aviator-history.service /etc/systemd/system/aviator-history.service
systemctl daemon-reload
systemctl enable aviator-history.service
systemctl restart aviator-history.service
systemctl --no-pager is-active aviator-history.service
echo "Aviator local exporter installed. Chromium untouched."
