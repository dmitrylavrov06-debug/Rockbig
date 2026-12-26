#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
fail(){ echo "$*" >&2; exit 1; }
[[ $EUID == 0 && -d /run/systemd/system ]] || fail 'Запусти на VPS через sudo bash.'
[[ $# == 0 || ( $# == 1 && $1 == --rollback ) ]] || fail 'Допустим только параметр --rollback.'
script=$(realpath "$0")
base=/opt/r50-creators
save=$base/speed-backup
exec 9>/run/r50-creators-install.lock
flock -n 9 || fail 'Идёт другое обновление.'
cd "$base/current"
[[ -x ./node && -f r50media.py && -f public/cut/r50fx.js ]] || fail 'Сначала нужна версия с функцией «Чужой баннер».'
port=$(sed -n 's/^PORT=//p' /etc/r50-creators/server.env)
[[ $port =~ ^1309[0-9]$ ]] || fail 'Не определён порт кабинета.'
healthy(){ curl --noproxy '*' -fsS --max-time 4 "http://127.0.0.1:$port/healthz" 2>/dev/null | grep -q '"ok":true'; }
healthy || fail 'Кабинет не отвечает.'
pilot=0
if [[ -f autopilot/api.mjs ]] && systemctl is-active --quiet r50-autopilot;then pilot=1;fi
tmp=$(mktemp -d "$base/.speed.XXXXXXXX")
changed=0
restore(){
 local dir=$1 f
 while read -r f;do
   cp -p "$dir/$f" "$tmp/swap" && mv -fT "$tmp/swap" "$f" || return 1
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
  echo 'Ускорение уже установлено.'
  exit 0
 fi
 [[ ! -e $save && ! -L $save ]] || fail 'Проверь резервную копию ускорения.'
 release=https://raw.githubusercontent.com/dmitrylavrov06-debug/Rockbig/2303b28759481a5610c0041b7cf0dcbd76329c77/creators/studio-speed
 cat > "$tmp/sums" <<'SUMS'
c726cf832131f1e446220ef3bc9f18394ace4f19fb027267c22e1b5cd3b7cbbf  patch.py
d54785941825267aba8ca98f0287cc75dddcf15bcbbd7e26801cb82fd300ce18  check.mjs
227334ea27042dd6be94f50227bb2cfbb675e9efa318550eb112ce63dea8bbda  load.js
ac3c7ca0ef6c004c33fcedda5a6a8c77aa5b4a129dcabdd5847f430edcfb0136  cache.js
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
   chmod --reference="$f" "$target/$f";chown --reference="$f" "$target/$f"
 done <"$tmp/files"
 nice -n 15 ./node "$tmp/pkg/check.mjs" "$target"
fi
while read -r f;do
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
if (( ! $# ));then
 host=$(sed -n 's|^ORIGIN=https*://||p' /etc/r50-creators/server.env |cut -d/ -f1)
 [[ -n $host ]] || fail 'Проверь ORIGIN.'
 url="http://127.0.0.1:$port"
 curl --noproxy '*' -fsS --max-time 8 -H "Host: $host" "$url/cabinet" -o "$tmp/page"
 grep -Fq 'client.js?v=speed1' "$tmp/page" || fail 'Не загрузился кабинет.'
 curl --noproxy '*' -fsS --max-time 10 -H "Host: $host" "$url/client.js?v=speed1" -o "$tmp/bundle"
 cmp -s public/client.js "$tmp/bundle" || fail 'Не загружается скрипт кабинета.'
fi
if (( $# ));then
 mv -T "$save" "$tmp/used"
 changed=0
 echo 'Вернул предыдущую версию. Открой кабинет заново.'
else
 changed=0
 echo 'Готово. Открой кабинет заново и проверь галочку «Быстрый монтаж».'
 echo "Откат: sudo bash $save/install.sh --rollback"
fi
