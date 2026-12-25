#!/usr/bin/env bash
set -Eeuo pipefail
[[ $EUID == 0 ]] || exit 1
base=/opt/r50-creators
cd "$base/current"
saved=$base/studio-fix-backup
if [[ $PWD != "$base/current" || ! -s $saved/files ]];then exit 1;fi
if (( $# == 0 ));then
 exec 9>/run/r50-creators-install.lock
 flock -n 9 || exit 1
 sha256sum -c --quiet "$saved/new.sha"
fi
(cd "$saved/old" && sha256sum -c --quiet ../old.sha)
if [[ -f "$saved/active" ]]; then systemctl stop r50-autopilot;fi
while read -r f;do
 if [[ -f "$saved/old/$f" ]];then cp -p "$saved/old/$f" "$f"
 elif [[ $f == public/cut/r50fx.js || $f == r50media.py ]];then rm -f -- "$f"
 else exit 1
 fi
done <"$saved/files"
systemctl restart r50-creators
if [[ -f "$saved/active" ]];then systemctl start r50-autopilot;fi
mv "$saved" "$saved-restored-$(date +%s)"
echo 'Восстановлена предыдущая версия.'
