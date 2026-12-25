#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
fail(){ echo "$*" >&2;exit 1; }
[[ $EUID == 0 ]] || fail 'Выполни команду на VPS через sudo.'
[[ $# == 0 || ( $# == 1 && $1 == --rollback ) ]] || fail 'Допустим только параметр --rollback.'
base=/opt/r50-creators
save=$base/mobile-share-backup
exec 9>/run/r50-creators-install.lock
flock -n 9 || fail 'Выполняется другое обновление.'
cd "$base/current"
files=(public/cut/render.js public/client.js)
if [[ -f autopilot/app.js ]];then files+=(autopilot/app.js);fi
[[ -x ./node && -f public/cut/r50fx.js && -f public/cut/engine.bin ]] || fail 'Сначала нужна версия редактора с функцией «Чужой баннер».'
tmp=$(mktemp -d "$base/.mobile.XXXXXXXX")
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
 echo 'Предыдущая версия отправки восстановлена.'
 exit 0
fi
if [[ -d $save ]];then
 sha256sum --quiet -c "$save/new.sha" || fail 'Сохранена другая версия. Изменений нет.'
 echo 'Обновление уже установлено.'
 exit 0
fi
[[ ! -e $save && ! -L $save ]] || fail 'Проверь каталог копии.'
release=https://raw.githubusercontent.com/dmitrylavrov06-debug/Rockbig/67359f1f4cba61f7a5f99448015db834fab44422/creators/studio-fix
cat > "$tmp/sums" <<'SUMS'
30e06284d441086472c641d2e511cb9509bf535180fe60a0ec2168017b898b94  app.js
857f59d44198a8a9e17234b2642200ac20cf492a43cbd9e04fa6b5d71f0b9906  check-transfer.mjs
380c3df2386cf2d6d89dd77738519287a66481514839e12bc52ca4c4f3b57f14  mask-ui.js
e80dc6e6d2c238a1e46481ff9e8d8fc07042d84b2a354921be406d38ac3cb6ef  mobile-patch.py
91fcceb61800be2a4c5e67bc8bf159b3a63305d90047ca21823be7c4b41e8426  render.js
284c19d8d21083adb0cc858123ce52b37446b0f6a16926b2ff5f86aff0d21b31  share-action.js
a6170e85043ff5612bb9383f35e3ba9b99948402d7973345edc9f122554e775e  share-body.js
a6a6c61e90a8f255a6c8071abdc073612be4644115874dfc6768551e0c00fc2b  transfer.js
SUMS
while read -r digest name;do
 curl --proto '=https' --proto-redir '=https' --retry 3 --max-time 60 -fsSL "$release/$name" -o "$tmp/pkg/$name"
done < "$tmp/sums"
(cd "$tmp/pkg";sha256sum -c --quiet ../sums)
/usr/bin/python3 -I "$tmp/pkg/mobile-patch.py" . "$tmp/build"
[[ -f $tmp/build/public/client.js ]] || exit 0
./node "$tmp/pkg/check-transfer.mjs"
mkdir -p "$tmp/backup/old"
for file in "${files[@]}";do
 ./node --check "$tmp/build/$file"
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
echo 'Готово. Заново открой редактор. Под кнопкой «Поделиться» доступна лёгкая копия без обрезки.'
echo "Откат: sudo bash $0 --rollback"
