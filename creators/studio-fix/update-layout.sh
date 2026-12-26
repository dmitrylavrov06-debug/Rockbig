#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
fail(){ echo "$*" >&2;exit 1; }
[[ $EUID == 0 ]] || fail 'Выполни команду на VPS через sudo.'
[[ $# == 0 || ( $# == 1 && $1 == --rollback ) ]] || fail 'Допустим только параметр --rollback.'
base=/opt/r50-creators
save=$base/strip-layout-backup
exec 9>/run/r50-creators-install.lock
flock -n 9 || fail 'Выполняется другое обновление.'
cd "$base/current"
files=(public/cut/render.js link-render.py)
[[ -x ./node && -f public/cut/r50fx.js && -f r50media.py ]] || fail 'Сначала нужна версия редактора с функцией «Чужой баннер».'
tmp=$(mktemp -d "$base/.strip.XXXXXXXX")
changed=0
copy_set(){
 local dir=$1 file
 for file in "${files[@]}";do
  cp -p "$dir/$file" "$tmp/swap" && mv -fT "$tmp/swap" "$file" || return 1
 done
}
cleanup(){
 local rc=$?
 trap - EXIT HUP INT TERM
 set +e
 if ((rc && changed));then
  echo 'Ошибка. Возвращаю исходные файлы.' >&2
  if copy_set "$tmp/previous";then
   if ((changed==1));then mv "$save" "$tmp/failed";fi
  else echo "Проверь резервную копию в $save" >&2;fi
 fi
 rm -rf -- "$tmp"
 exit "$rc"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
mkdir -p "$tmp/previous" "$tmp/pkg" "$tmp/build"
for file in "${files[@]}";do
 [[ -f $file && ! -L $file && $(stat -c %d "$file") == $(stat -c %d "$tmp") ]] || fail "Проверь $file"
 cp --parents -p "$file" "$tmp/previous/"
done
if (( $# ));then
 [[ -d $save && ! -L $save ]] || fail 'Отдельная резервная копия обновления не найдена.'
 sha256sum --quiet -c "$save/new.sha"
 (cd "$save/old";sha256sum --quiet -c ../old.sha)
 changed=2
 copy_set "$save/old"
 sha256sum --quiet -c "$save/old.sha"
 mv -T "$save" "$tmp/restored"
 changed=0
 echo 'Прежнее расположение плашки восстановлено.'
 exit 0
fi
if [[ -d $save ]];then
 sha256sum --quiet -c "$save/new.sha" || fail 'Сохранена другая версия. Изменений нет.'
 echo 'Обновление уже установлено.'
 exit 0
fi
[[ ! -e $save && ! -L $save ]] || fail 'Проверь каталог копии.'
release=https://raw.githubusercontent.com/dmitrylavrov06-debug/Rockbig/5cff1653c79133f97aa9628bfa71003ee03d64e0/creators/studio-fix
cat > "$tmp/sums" <<'SUMS'
42b89c14dbb47751d3399b94b205e8628bd391d9f35004bb93a52f9c32c822e0  layout-patch.py
ad5d5f3b13662b14455903181bd1967056ce016ba119f0f52cb00baff47a6b8a  check-layout.py
b5b1980b1b8eae8e9c6098bf0870130f6446ad32202272a76aa56866cea2309e  link-render.py
65445f1ee95dbfc264e53f7f8b54c672d0b059b7923fa9dcb551b0107ac72188  render.js
SUMS
while read -r digest name;do
 curl --proto '=https' --proto-redir '=https' --retry 3 --max-time 60 -fsSL "$release/$name" -o "$tmp/pkg/$name"
done < "$tmp/sums"
(cd "$tmp/pkg";sha256sum -c --quiet ../sums)
/usr/bin/python3 -I "$tmp/pkg/layout-patch.py" . "$tmp/build"
if cmp -s public/cut/render.js "$tmp/build/public/cut/render.js" && cmp -s link-render.py "$tmp/build/link-render.py";then
 echo 'Плашка уже закреплена сверху.'
 exit 0
fi
./node --check "$tmp/build/public/cut/render.js"
/usr/bin/python3 -I -m py_compile "$tmp/build/link-render.py"
/usr/bin/python3 -I "$tmp/pkg/check-layout.py" "$tmp/build/link-render.py"
mkdir -p "$tmp/backup/old"
for file in "${files[@]}";do
 cmp "$file" "$tmp/previous/$file"
 cp --parents -p "$file" "$tmp/backup/old/"
 chmod --reference="$file" "$tmp/build/$file"
 chown --reference="$file" "$tmp/build/$file"
 sha256sum "$file" >> "$tmp/backup/old.sha"
 (cd "$tmp/build";sha256sum "$file") >> "$tmp/backup/new.sha"
done
mv -T "$tmp/backup" "$save"
changed=1
copy_set "$tmp/build"
sha256sum --quiet -c "$save/new.sha"
changed=0
echo 'Готово. Заново открой редактор. В новых роликах автоматического монтажа и нарезки плашка будет сверху.'
echo "Откат: sudo bash $0 --rollback"
