#!/usr/bin/env bash
# Creator registration and mobile UI. Static files only.
set -Eeuo pipefail
umask 077
fail(){ echo "$*" >&2; exit 1; }
[[ $EUID == 0 ]] || fail 'Запусти через sudo.'
exec 9>/run/r50-creators-install.lock
flock -n 9 || fail 'Другая операция ещё выполняется.'
base=/opt/r50-creators
cfg=/etc/r50-creators/server.env
cd "$base/current/public"
port=$(sed -n 's/^PORT=//p' "$cfg")
host=$(sed -nE 's|^ORIGIN=https?://([^/]+)/?$|\1|p' "$cfg")
[[ $port =~ ^1309[0-9]$ && -n $host ]] || fail 'Не удалось прочитать настройки кабинета.'
url=http://127.0.0.1:$port
curl --noproxy '*' -fsS --max-time 5 "$url/healthz" | grep -q '"ok":true' || fail 'Кабинет не отвечает.'
release=https://raw.githubusercontent.com/dmitrylavrov06-debug/Rockbig/b6262289846bc5d204bd86f659edf3ad1520cbf9/creators/public
files=(cut/render.js client.css client.js)
tmp=$(mktemp -d "$base/.mobile.XXXXXXXX")
backup=''
changed=0
cleanup(){
 local rc=$?
 trap - EXIT HUP TERM INT
 if ((changed && rc != 0)); then
  echo "Возвращаю предыдущие файлы из $backup" >&2
  for file in "${files[@]}"; do cp -p "$backup/$file" "$file" || echo "Проверь $file" >&2; done
 fi
 rm -rf -- "$tmp"
 exit "$rc"
}
trap cleanup EXIT
trap 'exit 1' HUP TERM INT
mkdir -p "$tmp/cut"
cat >"$tmp/sums" <<'SUMS'
7aff1d6af9dbe36bf102294083109c4ec794330a125efea2ac44b4fdc3653254  cut/render.js
cb835b94b09f3cfcc9eab0f0beefa068a6f5c80e9e57fde875ff88d9c7710df2  client.css
a5662a18cd3504ae577d515b85ed4379fd79be49e07e5fb67b7095a959c9027f  client.js
SUMS
if ! sha256sum -c --status "$tmp/sums"; then
 for file in "${files[@]}"; do
  [[ -f "$file" && ! -L "$file" ]] || fail "Не найден файл $file"
  curl --proto '=https' --proto-redir '=https' --retry 3 -fsSL --max-time 60 "$release/$file" -o "$tmp/$file"
 done
 (cd "$tmp" && sha256sum -c sums)
 backup=$(mktemp -d "$base/mobile-backup.XXXXXXXX")
 mkdir "$backup/cut"
 for file in "${files[@]}"; do
  cp -p "$file" "$backup/$file"
  chown root:r50-creators "$tmp/$file"
  chmod 640 "$tmp/$file"
 done
 changed=1
 for file in "${files[@]}"; do mv -f "$tmp/$file" "$file"; done
 echo "Предыдущая версия  $backup"
fi
sha256sum -c --quiet "$tmp/sums"
for file in client.css client.js; do
 curl --noproxy '*' -fsS --max-time 8 -H "Host: $host" "$url/$file" | cmp -s - "$file" || fail "Кабинет не отдаёт $file"
done
changed=0
echo 'Файлы интерфейса обновлены. Для автосубтитров запусти update-link-edit.sh.'
