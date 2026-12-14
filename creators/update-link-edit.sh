#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
fail(){ echo "$*" >&2; exit 1; }
[[ $EUID == 0 ]] || fail 'Запусти через sudo.'
exec 9>/run/r50-creators-install.lock
flock -n 9 || fail 'Другая операция ещё выполняется.'
base=/opt/r50-creators
cfg=/etc/r50-creators/server.env
cd "$base/current"
port=$(sed -n 's/^PORT=//p' "$cfg")
host=$(sed -nE 's|^ORIGIN=https?://([^/]+)/?$|\1|p' "$cfg")
[[ $port =~ ^1309[0-9]$ && -n $host ]] || fail 'Не удалось прочитать настройки кабинета.'
url=http://127.0.0.1:$port
healthy(){ curl --noproxy '*' -fsS --max-time 4 "$url/healthz" 2>/dev/null | grep -q '"ok":true'; }
healthy || fail 'Кабинет не отвечает.'
[[ -x ./node && -f public/cut/overlay.mp4 ]] || fail 'Не найдены файлы кабинета.'
release=https://raw.githubusercontent.com/dmitrylavrov06-debug/Rockbig/f76e5ee13e8a65e214578cd69de48ee011d87440/creators
files=(public/cut/render.js public/client.css public/client.js link-render.py server.mjs)
tmp=$(mktemp -d "$base/.link-update.XXXXXXXX")
backup=''
changed=0
cleanup(){
 local rc=$?
 trap - EXIT HUP TERM INT
 if ((changed && rc != 0)); then
  echo "Возвращаю предыдущие файлы из $backup" >&2
  for file in "${files[@]}"; do
   if [[ -f "$backup/$file" ]];then cp -p "$backup/$file" "$file" || echo "Проверь $file" >&2
   elif [[ $file == link-render.py ]];then rm -f -- link-render.py
   fi
  done
  systemctl restart r50-creators || echo 'Проверь службу r50-creators.' >&2
 fi
 rm -rf -- "$tmp"
 exit "$rc"
}
trap cleanup EXIT
trap 'exit 1' HUP TERM INT
mkdir -p "$tmp/public/cut"
cat >"$tmp/sums" <<'SUMS'
ada90a01544c0bca110bf7b45fd81d6d14a29452dd4a444c85a9c1fd17c75f98  public/cut/render.js
89b8e6ee8a9e225ee3f7df3ab134ebf4c73d98d1bde84bd104f2c8a62ee62721  public/client.css
39508d281997b120633bc8362f34953844d7b9181937045fa0873832379e406d  public/client.js
1fbeaf24ca050d86df69c3243c898df91c9f99b558e5136c0a38eef2946eced1  link-render.py
7d9a7f22567a323da064e1ee07e6448f93121f4704b4e83c9f893f9e9a13315f  server.mjs
08eedd7c43d5f007fe72ff5e699a0c9073a5b2a7a633db734906941e5f5fb0e9  setup-link-edit.sh
SUMS
for file in "${files[@]}" setup-link-edit.sh;do
 [[ ! -L "$file" ]] || fail "Проверь $file"
 if [[ $file != link-render.py && $file != setup-link-edit.sh && ! -f "$file" ]];then fail "Не найден $file";fi
 curl --proto '=https' --proto-redir '=https' --retry 3 -fsSL --max-time 90 "$release/$file" -o "$tmp/$file"
done
(cd "$tmp" && sha256sum -c sums)
./node --check "$tmp/server.mjs"
echo 'Подготавливаю обработку видео…'
bash "$tmp/setup-link-edit.sh"
echo 'Проверяю монтаж с вашей вставкой…'
chown root:r50-creators "$tmp" "$tmp/link-render.py"
chmod 710 "$tmp"
chmod 640 "$tmp/link-render.py"
install -d -m700 -o r50-creators -g r50-creators "$tmp/test"
(
 cd "$tmp/test" || exit 1
 runuser -u r50-creators -- "$base/link-env/bin/python" -I "$tmp/link-render.py" --check "$base/current/public/cut/overlay.mp4" >/dev/null || exit 1
 [[ -s ready.mp4 ]]
) || fail 'Тестовый монтаж не удался. Кабинет оставлен без изменений.'
backup=$(mktemp -d "$base/link-backup.XXXXXXXX")
mkdir -p "$backup/public/cut"
for file in "${files[@]}"; do
 if [[ -f "$file" ]];then cp -p "$file" "$backup/$file";fi
 chown root:r50-creators "$tmp/$file"
 chmod 640 "$tmp/$file"
done
echo "Предыдущая версия  $backup"
changed=1
for file in "${files[@]}";do mv -f "$tmp/$file" "$file";done
systemctl restart r50-creators
for i in {1..20}; do if healthy;then break;fi;sleep 1;done
healthy || fail 'Кабинет не запустился.'
for file in client.css client.js;do
 curl --noproxy '*' -fsS --max-time 8 -H "Host: $host" "$url/$file" | cmp -s - "public/$file" || fail "Кабинет не отдаёт $file"
done
changed=0
echo 'Готово. Обнови страницу и открой «Монтаж» → «Авто».'
