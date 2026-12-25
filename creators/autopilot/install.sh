#!/usr/bin/env bash
# RAKETKA50 · additive installation on the MP4-sharing release only
set -Eeuo pipefail
umask 077
fail(){ echo "$*" >&2;exit 1; }
[[ $EUID == 0 && -d /run/systemd/system ]] || fail 'Запусти через sudo на VPS Ubuntu 24.04.'
base=/opt/r50-creators
backup=$base/autopilot-backup
data=/var/lib/r50-creators
cfg=/etc/r50-creators/server.env
unit=/etc/systemd/system/r50-autopilot.service
release=https://raw.githubusercontent.com/dmitrylavrov06-debug/Rockbig/f1866f35f0fda70207f02ec1273898ef93509431/creators
exec 9>/run/r50-creators-install.lock
flock -n 9 || fail 'Уже идёт другое обновление.'
cd "$base/current"
[[ -f $cfg && -d $data && -x ./node && -x ../link-env/bin/python && -f public/cut/overlay.mp4 ]] || fail 'Нужен установленный кабинет с редактором.'
for path in "$backup" "$unit" autopilot; do
 [[ ! -e $path && ! -L $path ]] || fail "Уже существует $path. Повторная установка не нужна."
done
[[ ! -L server.mjs && ! -L public/client.js && ! -L $data/pilot ]] || fail 'Проверь пути установки.'
[[ -x /usr/bin/ffmpeg && -x /usr/bin/ffprobe ]] || fail 'Не найден FFmpeg.'
/usr/bin/python3 -I -c 'import sys;assert sys.version_info>=(3,11)'
port=$(sed -n 's/^PORT=//p' "$cfg")
origin=$(sed -n 's/^ORIGIN=//p' "$cfg")
[[ $port =~ ^1309[0-9]$ && -n $origin && $(sed -n 's/^DATA=//p' "$cfg") == "$data" ]] || fail 'Проверь PORT, ORIGIN и DATA в server.env.'
url=http://127.0.0.1:$port
healthy(){ curl --noproxy '*' -fsS --max-time 4 "$url/healthz" 2>/dev/null|grep -q '"ok":true'; }
healthy || fail 'Кабинет не отвечает. Проверь r50-creators.'
[[ $(df -BM --output=avail "$data"|tail -1|tr -dc '0-9') -gt 3072 ]] || fail 'Требуется более 3 ГБ свободного места.'
echo 'dd95e169e45354762de6c146682c9b287db861f0af7a09b63fafdc50b620a7be  link-render.py'|sha256sum -c --quiet - || fail 'Версия редактора отличается. Кабинет не изменён.'
tmp=$(mktemp -d "$base/.pilot-stage.XXXXXXXX")
changed=0
cleanup(){
 rc=$?
 trap - EXIT HUP INT TERM
 set +e
 if ((rc && changed));then
  echo 'Проверка не пройдена, восстанавливаю прежнюю версию.' >&2
  bash "$backup/rollback.sh" --failed-install || echo "Проверь резервную копию $backup" >&2
 fi
 rm -rf -- "$tmp"
 exit "$rc"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
mkdir -p "$tmp/autopilot" "$tmp/old/public"
cat >"$tmp/sums" <<'SUMS'
6058ad07b8a9613a11b566572ca92e5ffcdebfb08db20467d891352d5effc244  autopilot/README.md
8c6fbb8dd42233f2fa8c2198a44efd9799355a9c4b0d8ad76ff7ac6d2cf2294f  autopilot/api.mjs
475bd372e14aa2e884b658a43de458136a729b71f06af67e516b870e40fdd148  autopilot/app.js
92d42841e078c7923af2eb26579bc94fb9ab1673494de73a3397f9c69ab30e53  autopilot/check.mjs
e9e1fa44411b82b2d1b176ac57015068830fe32ef42ca8d3333129018223936f  autopilot/connect.py
27214d8b82537a917ab5c1901cc469d208079a00413bd81be2ea0755a9985779  autopilot/index.html
01d7aad70dd3b40ea759c460e7e167fcc286310cd71eb3533608331febdf1a3a  autopilot/patch.py
ba3b97b09bd5dda35403424bf09a2e85c2d3a770313b98c6f93c952e9598722e  autopilot/r50-autopilot.service
bcb45c94ce0ab5ed7c702da9491574efd5a42789b7a4b6d45f0d996c2c3f53b9  autopilot/rollback.sh
0e62b3e76f1f4c817880df736856653d02441f5e5406d8c90d0fd2001160a0f3  autopilot/style.css
4b450b0b945e2dedbdb8ab6183756c225bccdce0322e04b6d0c6330358edd8f3  autopilot/worker.py
bebfe0544454927eae79205dba5ea6cec0bd593643b554c2dba9caabac146fc6  autopilot/youtube.mjs
SUMS
echo 'Загружаю и проверяю файлы…'
while read -r hash path; do
 curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 --max-time 80 "$release/$path" -o "$tmp/$path"
done < "$tmp/sums"
(cd "$tmp";sha256sum -c --quiet sums)
/usr/bin/python3 -I "$tmp/autopilot/patch.py" . "$tmp"
for f in "$tmp/server.mjs" "$tmp/public/client.js" "$tmp/autopilot/"*.mjs "$tmp/autopilot/app.js";do ./node --check "$f";done
/usr/bin/python3 -I -m py_compile "$tmp/autopilot/"*.py
rm -rf "$tmp/autopilot/__pycache__"
cp -p server.mjs "$tmp/old/"
cp -p public/client.js "$tmp/old/public/"
install -m700 "$tmp/autopilot/rollback.sh" "$tmp/old/"
(cd "$tmp/old";sha256sum server.mjs public/client.js >original.sha256)
(cd "$tmp";sha256sum server.mjs public/client.js >old/patched.sha256)
mv "$tmp/old" "$backup"
changed=1
install -d -m700 -o r50-creators -g r50-creators "$data/pilot" "$data/pilot/inbox"
install -d -m750 -g r50-creators autopilot
install -m640 -g r50-creators "$tmp/autopilot/"* autopilot/
install -m644 "$tmp/autopilot/r50-autopilot.service" "$unit"
for f in server.mjs public/client.js;do install -m640 -g r50-creators "$tmp/$f" "$f";done
systemctl daemon-reload
systemctl enable --now r50-autopilot
systemctl restart r50-creators
ready=0
for i in {1..24}; do
 if healthy && systemctl is-active --quiet r50-autopilot && [[ -f "$data/pilot/queue.json" && -f "$data/pilot/heartbeat" ]] && (( $(date +%s)-$(stat -c %Y "$data/pilot/heartbeat") < 10 ));then
   ready=1;break
 fi
 sleep 1
done
[[ $ready == 1 ]] || fail 'Не запустилась служба обработки или кабинет.'
code=$(curl --noproxy '*' --max-time 4 -sS -o /dev/null -w '%{http_code}' -H "Host: $(echo "$origin"|cut -d/ -f3)" "$url/autopilot")
[[ $code == 403 ]] || fail 'Не прошла проверка закрытого доступа.'
changed=0
echo "Готово. Войди в кабинет как admin и открой $origin/autopilot"
echo "Откат: sudo bash $backup/rollback.sh"
