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
release=https://raw.githubusercontent.com/dmitrylavrov06-debug/Rockbig/9087490cb76ee298f43d3ed2cb7fa4c26bf8bd13/creators
cat >"$tmp/sums" <<'SUMS'
26d9d4bf27b668c7479c70f733fe0d8b3318cf5b1d90f25f317fa58bf8c451f7  README.md
d4f12b42c96474af35b2790a88663d1387f88e3f814fd7c7a0c83449f2577478  api.mjs
e2745e0f9ee4490ef05f5be61bacfee18f1e72cc384227c2010a0fd35c832d23  app.js
5d785d0fbe68eef84f3cfaad0aced38b64b53665d916ea4f93ceccbffae9ae9b  check-graph.mjs
59d256b2094097275394a8cea13e6b1e7b370bdc4e714a8431caba48f270e553  check-transfer.mjs
0d2a1d885facf13ca73e819c0465c9ffff1534f472fa56f0fc07244372a32362  index.html
ca1bdb98b9f2c4be4e76de75e1878ebfd1b557187fbb49fe0258af280567fc46  link-render.py
9dc742ec8bb5c30152760e1dc5500ffd33ad7eaccba9f8a50b066421329023b5  mask-ui.js
110c6f556d6d18015d366cf7af2463cf928a98f8d4d0226172585f548906a8c7  patch.py
7a83b8f2732073ae74050fe02202505c7924e296c381f40dfd7c3e6316bf73c3  r50fx.js
2906f0495c6d3aa200a439935852ada12442bfe48ec8a3f1bc30694bcf8edd8d  r50media.py
1f3575daf7a6dc15745556edabe43d4e7f2cc8e5c21d68cf89dfcb125641ae32  region.js
5a04b7e94612ac42154d40300dc7ddd773d3a25afef2b24363de155524d41e58  render.js
615578a146ac019346584183b6e38ef4b1820a89149a48ea03c604c98e1a6ba7  rollback.sh
75df57e043709621b772ec6b5a062e691121b13a3a991918f0061e013368d16e  share-action.js
888707fc2dc71814f99374f80fc5648baae77fc924fae51c2bc5cba6557ccf73  share-body.js
3b3e94ae555b60f353c29ee2d112bf500f46c80aae7bc7b1d1f9a2d2852916c7  transfer.js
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
