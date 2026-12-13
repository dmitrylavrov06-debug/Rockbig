#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")"
out=${1:?Missing output directory}
[[ -d $out && ! -L $out ]] || exit 2
if [[ -t 0 ]]; then
  read -r -s -p 'Вставь ключ материалов и нажми Enter (ввод скрыт)  ' unlock
  printf '\n'
else
  IFS= read -r unlock
fi
unlock=${unlock//[[:space:]]/}
[[ "$unlock" =~ ^[0-9a-fA-F]{32}$ ]] || { echo 'Неверная длина ключа. Повтори установку.' >&2; exit 2; }
if ! cat media.enc.00 media.enc.01 media.enc.02 | openssl enc -d -aes-256-cbc -pbkdf2 -iter 300000 -md sha256 -pass fd:3 3<<<"$unlock" >"$out/materials.tar" 2>/dev/null; then
 echo 'Ошибка расшифровки. Проверь ключ.' >&2; exit 2
fi
unset unlock
manifest="$PWD/media.sha256"
(
 cd "$out"
 tar --no-same-owner --no-same-permissions -xf materials.tar -- public/example.mp4 public/cut/R50-Take2-Green.mp4 public/cut/overlay.mp4 public/cut/R50-Take2.mp3 public/cut/banner.jpg public/poster.jpg
 sha256sum --check --quiet "$manifest"
 rm materials.tar
)
