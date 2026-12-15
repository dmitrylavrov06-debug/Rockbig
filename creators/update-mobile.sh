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
release=https://raw.githubusercontent.com/dmitrylavrov06-debug/Rockbig/5b02f3bcd33a470ff867d0020675ccb198ffc55b/creators/public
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
ada90a01544c0bca110bf7b45fd81d6d14a29452dd4a444c85a9c1fd17c75f98  cut/render.js
aa78f2907a27b6a0757066c823955bfff3e8afa8c787f83bde8442392935b8ec  client.css
5b9ab4b0c54db80eef7aa247bbab58780bb0c05e60508a67a0f72877e1aa55f8  client.js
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
echo 'Готово. Обнови страницу кабинета и смонтируй видео с YouTube заново.'
