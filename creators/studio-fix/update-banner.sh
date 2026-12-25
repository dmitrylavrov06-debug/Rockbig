#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
fail(){ echo "$*" >&2; exit 1; }
[[ $EUID == 0 ]] || fail 'На сервере запусти через sudo bash.'
[[ $# == 0 || ( $# == 1 && $1 == --rollback ) ]] || fail 'Допустим только параметр --rollback.'
base=/opt/r50-creators
target=public/cut/r50fx.js
backup=$base/banner-before.js
release=https://raw.githubusercontent.com/dmitrylavrov06-debug/Rockbig/9087490cb76ee298f43d3ed2cb7fa4c26bf8bd13/creators/studio-fix
old=80e4df769e7b6d5f8188569f555c8a7e6b90c48efb287611b1b49d378ad10ee6
new=7a83b8f2732073ae74050fe02202505c7924e296c381f40dfd7c3e6316bf73c3
testsha=5d785d0fbe68eef84f3cfaad0aced38b64b53665d916ea4f93ceccbffae9ae9b
exec 9>/run/r50-creators-install.lock
flock -n 9 || fail 'Выполняется другое обновление.'
cd "$base/current"
[[ -f $target && ! -L $target && -x ./node && -f r50media.py ]] || fail 'Нужен установленный редактор с функцией «Чужой баннер».'
matches(){ printf '%s  %s\n' "$1" "$2" | sha256sum --status -c -; }
tmp=$(mktemp -d "$base/.banner.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
[[ $(stat -c %d "$tmp") == $(stat -c %d "$target") ]] || fail 'Разные файловые системы. Изменений нет.'
if (( $# ));then
 matches "$new" "$target" && [[ -f $backup && ! -L $backup ]] && matches "$old" "$backup" || fail 'Откат невозможен. Проверь версию и резервную копию.'
 cp -p "$backup" "$tmp/next"
 expected=$old
else
 if matches "$new" "$target";then echo 'Обновление уже установлено.';exit 0;fi
 matches "$old" "$target" || fail 'Неизвестная версия редактора. Файлы не изменены.'
 fetch(){ curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 --max-time 60 "$release/$1" -o "$tmp/$1"; }
 fetch r50fx.js
 fetch check-graph.mjs
 matches "$new" "$tmp/r50fx.js" && matches "$testsha" "$tmp/check-graph.mjs" || fail 'Ошибка проверки загрузки.'
 ./node --check "$tmp/r50fx.js"
 nice -n 15 ./node "$tmp/check-graph.mjs"
 if [[ -e $backup || -L $backup ]];then
  [[ -f $backup && ! -L $backup ]] && matches "$old" "$backup" || fail 'Проверь существующую резервную копию.'
 else
  cp -p "$target" "$tmp/previous"
  matches "$old" "$tmp/previous" || fail 'Ошибка проверки копии.'
  mv -T "$tmp/previous" "$backup"
 fi
 cp -p "$target" "$tmp/next"
 cat "$tmp/r50fx.js" > "$tmp/next"
 expected=$new
fi
matches "$expected" "$tmp/next" || fail 'Ошибка подготовки файла.'
mv -fT "$tmp/next" "$target"
if (( $# ));then echo 'Восстановлена предыдущая версия автопоиска.'
else echo 'Автопоиск обновлён. Открой редактор заново и запусти новый монтаж из исходника.'
fi
