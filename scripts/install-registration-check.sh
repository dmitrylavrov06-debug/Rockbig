#!/usr/bin/env bash
# Install only the registration status change, keeping local message overrides.
set -euo pipefail
umask 077
[[ $EUID == 0 ]] || { echo "Запустите от root"; exit 1; }
exec 9>/run/lock/luckyjet-update.lock
flock -n 9 || { echo "Уже идёт обновление"; exit 1; }
app=/opt/luckyjet
files=(partner.py admin_history.py)
units=(luckyjet-bot luckyjet-web)
for f in "${files[@]}"; do
    [[ -f "$app/$f" && ! -L "$app/$f" ]] || { echo "Проверьте $app/$f"; exit 1; }
done
for unit in "${units[@]}"; do
    systemctl is-active --quiet "$unit" || { echo "Не запущена служба $unit"; exit 1; }
done
work=$(mktemp -d "$app/.regcheck-XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
# PATCH_START
git -C "$(git rev-parse --show-toplevel)" diff --no-ext-diff --no-color --src-prefix=a/ --dst-prefix=b/ \
    7dcf5287f119aa41d4166d6ec6037fe115d92a11 725c6456c3c9f1d0e3633d4ccd1657cacd58c813 \
    -- partner.py admin_history.py > "$work/update.patch"
git -C "$(git rev-parse --show-toplevel)" diff --no-ext-diff --no-color --src-prefix=a/ --dst-prefix=b/ \
    7b9a7ea10254079479761dda990b0f1567e0da01 725c6456c3c9f1d0e3633d4ccd1657cacd58c813 \
    -- partner.py > "$work/text.patch"
# PATCH_END
cd "$app"
export GIT_CEILING_DIRECTORIES="$app"
for f in "${files[@]}"; do cp -a "$f" "$work/$f"; done
if grep -q 'def check_registration(' admin_history.py || grep -q 'def registration_status_text(' partner.py; then
    if grep -q 'def check_registration(' admin_history.py && grep -q 'def registration_status_text(' partner.py; then
        if ! (cd "$work" && git apply --check text.patch 2>/dev/null); then
            echo "Кнопка уже установлена. Для изменения текста откройте «Регистрация · ожидание подтверждения» в админке."
            exit 0
        fi
        mv "$work/text.patch" "$work/update.patch"
    else
        echo "Обнаружено неполное обновление. Файлы не изменены."
        exit 1
    fi
fi
(
    cd "$work"
    git apply --check update.patch
    git apply update.patch
    grep -q 'def check_registration(' admin_history.py
    grep -q 'def registration_status_text(' partner.py
    python3 -m py_compile partner.py admin_history.py
)
backup=$(mktemp -d /var/backups/rockbig-regcheck-XXXXXXXX)
echo "Резервная копия: $backup"
for f in "${files[@]}"; do
    cp -a "$f" "$backup/"
    chown --reference="$f" "$work/$f"
    chmod --reference="$f" "$work/$f"
done
rollback() {
    trap - ERR
    echo "Ошибка установки. Восстанавливаю файлы из $backup" >&2
    cp -a "$backup/partner.py" "$backup/admin_history.py" .
    systemctl restart "${units[@]}"
    exit 1
}
trap rollback ERR
for f in "${files[@]}"; do mv -f "$work/$f" "$f"; done
systemctl restart "${units[@]}"
sleep 8
for unit in "${units[@]}"; do systemctl is-active --quiet "$unit"; done
curl -fsS --max-time 10 http://127.0.0.1:8765/openapi.json | grep -F '"/api/admin/site-texts"' >/dev/null
trap - ERR
echo "Готово. Отправьте /start с аккаунта, который ждёт подтверждения."
