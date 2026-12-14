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
release=https://raw.githubusercontent.com/dmitrylavrov06-debug/Rockbig/09d1077ebc139c8a55cb47fa69ce3565266a95e2/creators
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
a247349511f75d38bff95891d4962428e23752fe14f749f67f6d99080f6711e4  public/cut/render.js
0c741875bbe258107c672f9fbdd0f3bd1ae55ab06de20c8260c44636bcb577b1  public/client.css
e6231fa5781d35b822306a4ef66ec604a791292b23bf7353dc0676458dd47e0c  public/client.js
06730914bd89d57cfcb690f28c5cee0febb411be675129b1cfaf47f66fd00267  link-render.py
bc8220dca8d77ddcd27c9b7c4a4bd19d34173c24162bb5f454a64a546cbe6ed2  server.mjs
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
echo 'Готово. Обнови страницу и заново смонтируй видео с оригинальной озвучкой.'
