#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
fail(){ echo "$*" >&2;exit 1; }
[[ $EUID == 0 && -d /run/systemd/system ]] || fail 'Нужен VPS Ubuntu с systemd. Запусти через sudo.'
base=/opt/r50-creators
save=$base/studio-fix-backup
cfg=/etc/r50-creators/server.env
cd "$base/current"
exec 9>/run/r50-creators-install.lock
flock -n 9 || fail 'Выполняется другое обновление.'
[[ -x ./node && -f public/cut/overlay.mp4 && -f $cfg && -x ../link-env/bin/python ]] || fail 'Не найден установленный редактор.'
[[ ! -e $save && ! -L $save && ! -e r50media.py && ! -e public/cut/r50fx.js ]] || fail 'Файлы обновления уже установлены. Проверь кабинет.'
port=$(sed -n 's/^PORT=//p' "$cfg")
origin=$(sed -n 's/^ORIGIN=//p' "$cfg")
[[ $port =~ ^1309[0-9]$ && -n $origin ]] || fail 'Проверь PORT и ORIGIN.'
url=http://127.0.0.1:$port
host=$(echo "$origin"|cut -d/ -f3)
healthy(){ curl --noproxy '*' -fsS --max-time 4 "$url/healthz" 2>/dev/null|grep -q '"ok":true'; }
healthy || fail 'Кабинет не отвечает.'
tmp=$(mktemp -d "$base/.studio-stage.XXXXXXXX")
changed=0
cleanup(){
 rc=$?
 trap - EXIT HUP INT TERM
 set +e
 if ((rc && changed));then
  echo 'Не пройдена проверка. Восстанавливаю предыдущую версию.' >&2
  bash "$save/rollback.sh" failed || echo "Проверь резервную копию $save" >&2
 fi
 rm -rf -- "$tmp"
 exit "$rc"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
mkdir -p "$tmp/pkg" "$tmp/backup/old" "$tmp/build"
release=https://raw.githubusercontent.com/dmitrylavrov06-debug/Rockbig/67359f1f4cba61f7a5f99448015db834fab44422/creators
cat >"$tmp/sums" <<'SUMS'
b38889c0ac2e0a62e750a0ca8ee14f9b7a15f45b13cfdf0994af38a6f17f3ce6  README.md
d4f12b42c96474af35b2790a88663d1387f88e3f814fd7c7a0c83449f2577478  api.mjs
30e06284d441086472c641d2e511cb9509bf535180fe60a0ec2168017b898b94  app.js
5d785d0fbe68eef84f3cfaad0aced38b64b53665d916ea4f93ceccbffae9ae9b  check-graph.mjs
857f59d44198a8a9e17234b2642200ac20cf492a43cbd9e04fa6b5d71f0b9906  check-transfer.mjs
0d2a1d885facf13ca73e819c0465c9ffff1534f472fa56f0fc07244372a32362  index.html
ca1bdb98b9f2c4be4e76de75e1878ebfd1b557187fbb49fe0258af280567fc46  link-render.py
380c3df2386cf2d6d89dd77738519287a66481514839e12bc52ca4c4f3b57f14  mask-ui.js
e2b609b56811f326125c1edb449316bea8758b03766f432983423c1d667fee9c  patch.py
7a83b8f2732073ae74050fe02202505c7924e296c381f40dfd7c3e6316bf73c3  r50fx.js
2906f0495c6d3aa200a439935852ada12442bfe48ec8a3f1bc30694bcf8edd8d  r50media.py
1f3575daf7a6dc15745556edabe43d4e7f2cc8e5c21d68cf89dfcb125641ae32  region.js
91fcceb61800be2a4c5e67bc8bf159b3a63305d90047ca21823be7c4b41e8426  render.js
615578a146ac019346584183b6e38ef4b1820a89149a48ea03c604c98e1a6ba7  rollback.sh
284c19d8d21083adb0cc858123ce52b37446b0f6a16926b2ff5f86aff0d21b31  share-action.js
a6170e85043ff5612bb9383f35e3ba9b99948402d7973345edc9f122554e775e  share-body.js
a6a6c61e90a8f255a6c8071abdc073612be4644115874dfc6768551e0c00fc2b  transfer.js
345dcc07f16d2d38d7987d2004b2d77c8143994e1e89e81031acf58361fada78  worker.py
SUMS
echo 'Проверяю файлы и совместимость…'
fetch(){ curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 --max-time 60 "$1" -o "$2"; }
while read -r digest name;do fetch "$release/studio-fix/$name" "$tmp/pkg/$name";done <"$tmp/sums"
(cd "$tmp/pkg";sha256sum -c --quiet ../sums)
if echo '1029f88f2b64a549433243911eac2d14917f6bb90d6b851caf361b890eb8e3b3  public/client.js'|sha256sum -c --status -;then
 fetch "$release/public/client.js" "$tmp/pkg/base-client.js"
fi
/usr/bin/python3 -I "$tmp/pkg/patch.py" . "$tmp/build"
(cd "$tmp/build";find . -type f -printf '%P\n' |sort >"$tmp/backup/files"; xargs -d '\n' sha256sum <"$tmp/backup/files" >"$tmp/backup/new.sha")
while read -r f;do
 [[ ! -L $f ]] || fail "Проверь путь $f."
 if [[ -f $f ]];then
  cp --parents -p "$f" "$tmp/backup/old/"
  sha256sum "$f" >> "$tmp/backup/old.sha"
 elif [[ $f != public/cut/r50fx.js && $f != r50media.py ]];then fail "Не найден $f."
 fi
 case $f in
  *.js|*.mjs) ./node --check "$tmp/build/$f";;
  *.py) /usr/bin/python3 -I -m py_compile "$tmp/build/$f";;
 esac
done <"$tmp/backup/files"
./node "$tmp/pkg/check-transfer.mjs"
nice -n 15 ./node "$tmp/pkg/check-graph.mjs"
install -m700 "$tmp/pkg/rollback.sh" "$tmp/backup/"
if [[ -f autopilot/api.mjs ]] && systemctl is-active --quiet r50-autopilot;then
 [[ ! -e /var/lib/r50-creators/pilot/request.json ]] || fail 'Автопилот обрабатывает запись. Поставь его на паузу и дождись завершения фрагмента.'
 touch "$tmp/backup/active"
fi
mv "$tmp/backup" "$save"
changed=1
if [[ -f "$save/active" ]];then systemctl stop r50-autopilot;fi
while read -r f;do
 install -m640 -g r50-creators "$tmp/build/$f" "$f"
done <"$save/files"
sha256sum -c --quiet "$save/new.sha"
systemctl restart r50-creators
if [[ -f "$save/active" ]];then systemctl start r50-autopilot;fi
ready=0
for i in {1..25};do
 if healthy && curl --noproxy '*' -fsS --max-time 5 -H "Host: $host" "$url/cabinet" 2>/dev/null |grep -q 'client.js?v=hold2';then
  if [[ ! -f "$save/active" ]] || systemctl is-active --quiet r50-autopilot;then ready=1;break;fi
 fi
 sleep 1
done
(( ready )) || fail 'Служба не прошла проверку.'
changed=0
echo "Готово. Заново открой $origin/cabinet#editor"
echo "Откат: sudo bash $save/rollback.sh"
