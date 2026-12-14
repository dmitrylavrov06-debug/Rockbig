#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")"
if (( $# )); then echo 'Запусти без аргументов. Установка оставляет действующий веб-сервер без изменений.';exit 2;fi
if [[ $(id -u) != 0 || ! -d /run/systemd/system ]]; then echo 'Для установки нужен Ubuntu с systemd и запуск через sudo.'; exit 2; fi
for bin in openssl curl tar useradd systemctl flock sha256sum getent chgrp; do command -v "$bin" >/dev/null || { echo "Установи $bin и повтори команду.";exit 2; }; done
if ! ( : >/dev/tty ) 2>/dev/null; then echo "Запусти установку в интерактивном SSH-терминале для выдачи пароля."; exit 2; fi
exec 9>/run/r50-creators-install.lock
flock -n 9 || { echo 'Установка уже выполняется.';exit 2; }
base=/opt/r50-creators
cfg=/etc/r50-creators/server.env
unit=/etc/systemd/system/r50-creators.service
data=/var/lib/r50-creators
for item in "$base" /etc/r50-creators "$data" "$unit" /run/r50-creators-init.env; do
  if [[ -e "$item" || -L "$item" ]]; then echo "Путь уже занят  $item. Установка остановлена.";exit 2;fi
done
if getent group r50-creators >/dev/null || systemctl cat r50-creators.service >/dev/null 2>&1 || id r50-creators >/dev/null 2>&1; then
  echo 'Пользователь, группа или служба уже существует. Установка остановлена.';exit 2
fi
sha256sum -c --quiet SHA256SUMS
case "$(uname -m)" in
 x86_64) cpu=x64; sum='xYN4A7XAcYxmqIBttSk7fqc+bJzsZoID7vOkRt0Q15P21Sjc9NdoOQWk94YYs8LQNaCUhN7P0Kz0quC7Q6+/TA==' ;;
 aarch64|arm64) cpu=arm64; sum='pxQg6NSyNSbDkc/kp1M+AiVWL5piml+GwA7qVlho/cwdJ/7EHbxWGlyM4rnaDtsSN6opRIRQb3mt0tzoslDotQ==' ;;
 *) echo 'Нужен Linux x86_64 или ARM64.'; exit 2;;
esac
tmp=$(mktemp -d /opt/.r50-stage.XXXXXXXX)
trap 'rm -rf -- "$tmp"; rm -f /run/r50-creators-init.env' EXIT
bash unpack-media.sh "$tmp" </dev/tty
echo 'Материалы проверены. Загружаю Node.js…'
file=node-linux-$cpu
curl -fsS --retry 3 --proto '=https' "https://registry.npmjs.org/$file/-/$file-24.24.0.tgz" -o "$tmp/node.tgz"
[[ $(openssl dgst -sha512 -binary "$tmp/node.tgz"|openssl base64 -A) = "$sum" ]] || { echo 'Проверка Node.js не пройдена.'; exit 2; }
tar xzf "$tmp/node.tgz" -C "$tmp" --strip-components=2 package/bin/node
chmod 755 "$tmp/node"
port=$("$tmp/node" select-port.cjs)
[[ "$port" =~ ^1309[0-9]$ ]] || exit 2
origin="http://127.0.0.1:$port"
install -d -m755 "$base" "$base/current"
install -d -m700 /etc/r50-creators
useradd --system --user-group --no-create-home --home-dir "$data" --shell /usr/sbin/nologin r50-creators
install -d -m700 -o r50-creators -g r50-creators "$data"
cp -R public drizzle licenses "$base/current/"
cp -R "$tmp/public/." "$base/current/public/"
chgrp -R r50-creators "$base/current"
chmod -R u=rwX,g=rX,o= "$base/current"
install -m755 "$tmp/node" "$base/current/node"
install -m640 -g r50-creators server.mjs check.mjs README.md link-render.py "$base/current/"
bash setup-link-edit.sh
install -m644 r50-creators.service "$unit"
install -m700 backup.sh "$base/backup.sh"
install -m700 reset-admin.sh "$base/reset-admin.sh"
printf 'ORIGIN=%s\nPORT=%s\nBIND=127.0.0.1\nDATA=%s\nTRUST_PROXY=0\nSTUDIO_SECRET=%s\n' "$origin" "$port" "$data" "$(openssl rand -hex 48)" >"$cfg"
pw=$(openssl rand -hex 16)
printf 'ADMIN_INIT=%s\n' "$pw" >/run/r50-creators-init.env
printf 'Логин администратора  admin\nПароль администратора  %s\nСохрани его в менеджере паролей. Повторно он не выводится.\n' "$pw" >/dev/tty
systemctl daemon-reload
systemctl enable --now r50-creators
ready=0
for i in {1..20}; do
 if curl -fsS --max-time 2 "$origin/healthz" 2>/dev/null |grep -q '"ok":true';then ready=1;break;fi
 sleep 1
done
[[ $ready = 1 ]] || { echo 'Проверь журнал через sudo journalctl -u r50-creators -n 40'; exit 1; }
rm -f /run/r50-creators-init.env
systemctl restart r50-creators
curl --retry 8 --retry-delay 1 --retry-connrefused -fsS "$origin/healthz"
echo

systemctl is-active --quiet r50-creators.service
curl -fsS --max-time 4 "$origin/cabinet" | grep -q '/client.js'
echo "Кабинет запущен на локальном порту $port. Действующий веб-сервер не менялся."
echo "Подключение с компьютера или телефона через SSH"
echo "ssh -N -L $port:127.0.0.1:$port USER@IP"
echo "Адрес в браузере при активном туннеле  $origin/cabinet"
