#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
fail(){ echo "$*" >&2; exit 1; }
[[ $EUID == 0 && -d /run/systemd/system ]] || fail 'Запусти на VPS через sudo bash.'
[[ $# == 0 || ( $# == 1 && $1 == --rollback ) ]] || fail 'Допустим только параметр --rollback.'
script=$(realpath "$0")
base=/opt/r50-creators
save=$base/oval-backup
exec 9>/run/r50-creators-install.lock
flock -n 9 || fail 'Идёт другое обновление.'
cd "$base/current"
[[ -x ./node && -f r50media.py && -f public/cut/r50fx.js ]] || fail 'Сначала нужна версия с функцией «Чужой баннер».'
port=$(sed -n 's/^PORT=//p' /etc/r50-creators/server.env)
[[ $port =~ ^1309[0-9]$ ]] || fail 'Не определён порт кабинета.'
healthy(){ curl --noproxy '*' -fsS --max-time 4 "http://127.0.0.1:$port/healthz" 2>/dev/null | grep -q '"ok":true'; }
healthy || fail 'Кабинет не отвечает.'
pilot=0
if systemctl is-active --quiet r50-autopilot;then pilot=1;fi
tmp=$(mktemp -d "$base/.oval.XXXXXXXX")
asset=public/cut/orbit.png
changed=0
restore(){
 local dir=$1 f
 while read -r f;do
  if [[ $f == "$asset" && ! -f $dir/$f ]];then
   rm -f -- "$asset" || return 1
  else
   cp -p "$dir/$f" "$tmp/swap" && mv -fT "$tmp/swap" "$f" || return 1
  fi
 done < "$tmp/files"
}
launch(){
 systemctl restart r50-creators || return 1
 if ((pilot));then systemctl start r50-autopilot || return 1;fi
 for i in {1..25};do
  if healthy && { (( !pilot )) || systemctl is-active --quiet r50-autopilot; };then return 0;fi
  sleep 1
 done
 return 1
}
cleanup(){
 local rc=$?
 trap - EXIT HUP INT TERM
 set +e
 if ((changed));then
  echo 'Проверка не пройдена. Возвращаю предыдущую версию.' >&2
  if ((pilot));then systemctl stop r50-autopilot;fi
  if restore "$tmp/before" && launch;then
   if ((changed==1));then mv -T "$save" "$tmp/unused";fi
  else
   echo "Проверь резервные файлы $tmp/before и $save" >&2
   exit 1
  fi
 fi
 rm -rf -- "$tmp"
 exit "$rc"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
mkdir -p "$tmp/before" "$tmp/pkg" "$tmp/new"
if (( $# ));then
 [[ -d $save && ! -L $save ]] || fail 'Резервная копия не найдена.'
 sha256sum -c --quiet "$save/new.sha"
 (cd "$save/old"; sha256sum -c --quiet ../old.sha)
 cp "$save/files" "$tmp/files"
 target=$save/old
else
 if [[ -d $save ]];then
  sha256sum -c --quiet "$save/new.sha" || fail 'Установлена другая версия. Изменений нет.'
  echo 'Формат уже установлен.'
  exit 0
 fi
 [[ ! -e $save && ! -L $save && ! -e $asset && ! -L $asset ]] || fail 'Проверь резервную копию или файл оформления.'
 release=https://raw.githubusercontent.com/dmitrylavrov06-debug/Rockbig/5cff1653c79133f97aa9628bfa71003ee03d64e0/creators/studio-oval
 cat > "$tmp/sums" <<'SUMS'
b465da51bde8f4f70d3f4e3c93668dbf75ca986dc5cb145854f02f0b0c0b48fb  patch.py
e3dd3ee83bdb800d08dc2787a2d7117c56daf14ddb2c8b5c29857447cc782a18  check.mjs
ac789416c3fe20e461c43f8f0001083309e2c3c450dd211a4c5a3b63af0ad8b2  graph.js
1178d8cf76a4020ff56b8865560890e7f3aa59992d80edb9148d23a95d4984d2  orbit.png
SUMS
 while read -r digest name;do
  curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 --max-time 90 "$release/$name" -o "$tmp/pkg/$name"
 done < "$tmp/sums"
 (cd "$tmp/pkg" && sha256sum -c --quiet ../sums)
 target=$tmp/new
 /usr/bin/python3 -I "$tmp/pkg/patch.py" . "$target"
 (cd "$target";find . -type f -printf '%P\n'|sort >"$tmp/files")
 while read -r f;do
  case "$f" in
   *.js|*.mjs) ./node --check "$target/$f";;
   *.py) /usr/bin/python3 -I -c 'import sys;compile(open(sys.argv[1]).read(),sys.argv[1],"exec")' "$target/$f";;
  esac
  if [[ $f == "$asset" ]];then
   chmod 640 "$target/$f";chown --reference=public/cut/r50fx.js "$target/$f"
  else
   chmod --reference="$f" "$target/$f";chown --reference="$f" "$target/$f"
  fi
 done <"$tmp/files"
 nice -n 15 ./node "$tmp/pkg/check.mjs" "$target"
fi
while read -r f;do
 if [[ $f == "$asset" && $# == 0 ]];then continue;fi
 [[ -f $f && ! -L $f ]] || fail "Проверь $f."
 cp -p --parents "$f" "$tmp/before/"
 sha256sum "$f" >> "$tmp/before.sha"
done <"$tmp/files"
if (( ! $# ));then
 mkdir "$tmp/backup"
 cp -a "$tmp/before" "$tmp/backup/old"
 cp "$tmp/before.sha" "$tmp/backup/old.sha"
 cp "$tmp/files" "$tmp/backup/files"
 install -m700 "$script" "$tmp/backup/install.sh"
 (cd "$target"; xargs -d '\n' sha256sum <"$tmp/files" >"$tmp/backup/new.sha")
fi
[[ ! -e /var/lib/r50-creators/pilot/request.json ]] || fail 'Автопилот занят. Поставь его на паузу и дождись завершения.'
sha256sum --quiet -c "$tmp/before.sha"
if (( $# ));then
 changed=2
else
 mv -T "$tmp/backup" "$save"
 changed=1
fi
if ((pilot));then systemctl stop r50-autopilot;fi
restore "$target"
if (( $# ));then sha256sum --quiet -c "$save/old.sha";else sha256sum --quiet -c "$save/new.sha";fi
launch || fail 'Ошибка перезапуска.'
if (( $# ));then
 mv -T "$save" "$tmp/used"
 changed=0
 echo 'Вернул предыдущую версию. Открой кабинет заново.'
else
 changed=0
 echo 'Готово. Открой кабинет заново и выбери «Монтаж» → «Вставка Ракетка50» → «Весь ролик без озвучки».'
 echo "Откат: sudo bash $save/install.sh --rollback"
fi
