#!/usr/bin/env bash
# First-time installation for an unprivileged user; staging only.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
[[ $EUID -ne 0 ]] || { echo "Run as a regular user, not root" >&2; exit 1; }
enable_timer=0
if [[ $# -gt 1 ]]; then echo "Usage: $0 [--enable-timer]" >&2; exit 2; fi
if [[ $# -eq 1 ]]; then
    [[ $1 == --enable-timer ]] || { echo "Unknown option" >&2; exit 2; }
    enable_timer=1
fi
for cmd in python3 flock install systemctl; do command -v "$cmd" >/dev/null; done
state="$HOME/.local/share/goldenkef-seo"
config="$HOME/.config/goldenkef-seo"
units="$HOME/.config/systemd/user"
for path in "$state" "$config" "$units/goldenkef-seo-stage.service" "$units/goldenkef-seo-stage.timer"; do
    [[ ! -e "$path" && ! -L "$path" ]] || { echo "Existing installation or path: $path" >&2; exit 1; }
done
if (( enable_timer )); then systemctl --user show-environment >/dev/null; fi
python3 -m unittest discover -s tests -p test_public_site.py -v
mkdir -p "$HOME/.local/share" "$HOME/.config" "$units"
mkdir -m 0700 "$state" "$config"
# Install only the required source files and known public assets, not credentials or .git.
for file in scripts/build-public-site.py scripts/public_history.py scripts/public_translations.py scripts/public_learning.py scripts/verify-public-site.py scripts/stage-seo-release.sh index.html assets/golden-kef.webp assets/stages/welcome.webp; do
    [[ -f "$file" && ! -L "$file" ]] || { echo "Missing regular source: $file" >&2; exit 1; }
    install -D -m 0600 -- "$file" "$state/source/$file"
done
if [[ -f scripts/mini-app.html && ! -L scripts/mini-app.html ]]; then
    install -D -m 0600 scripts/mini-app.html "$state/source/scripts/mini-app.html"
fi
cat > "$config/stage.env" <<'ENV'
# Set only after verifying data provenance, permissions and runtime:
GOLDENKEF_HISTORY_DB=
# Set to /home/jetcollector/history.db only after review.
GOLDENKEF_ARCHIVE_DAYS=90
GOLDENKEF_ROUND_VIEW=/dev/null
# Replace the preceding setting with the reviewed snapshot path if authorized.
ENV
# Deliberately disable archive for the initial installation.
(
    unset GOLDENKEF_HISTORY_DB GOLDENKEF_ARCHIVE_DAYS
    export GOLDENKEF_ROUND_VIEW=/dev/null
    bash "$state/source/scripts/stage-seo-release.sh"
)
cat > "$units/goldenkef-seo-stage.service" <<'SERVICE'
[Unit]
Description=GOLDEN KEF private informational staging build

[Service]
Type=oneshot
EnvironmentFile=%h/.config/goldenkef-seo/stage.env
ExecStart=/bin/bash %h/.local/share/goldenkef-seo/source/scripts/stage-seo-release.sh
TimeoutStartSec=15min
UMask=0077
NoNewPrivileges=yes
SERVICE
cat > "$units/goldenkef-seo-stage.timer" <<'TIMER'
[Unit]
Description=Daily private GOLDEN KEF staging build

[Timer]
OnCalendar=*-*-* 03:15:00 Europe/Kyiv
Persistent=true
Unit=goldenkef-seo-stage.service

[Install]
WantedBy=timers.target
TIMER
if (( enable_timer )); then
    systemctl --user daemon-reload
    systemctl --user enable --now goldenkef-seo-stage.timer
fi
printf 'Staging files: %s\nConfiguration: %s/stage.env\n' "$state/current" "$config"
printf 'The live site is unchanged. Timer enabled by this command: %s\n' "$enable_timer"
