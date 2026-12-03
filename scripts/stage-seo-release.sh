#!/usr/bin/env bash
# Generate a private, verified staging release. Never write to the live web root.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
state="$HOME/.local/share/goldenkef-seo"
releases="$state/releases"
mkdir -p -- "$releases"
exec 9>"$state/build.lock"
flock -n 9 || { echo "Another staging build is running" >&2; exit 1; }
release=$(mktemp -d "$releases/release-XXXXXXXX")
next="$state/.current-$$"
cleanup() { rm -f -- "$next"; if [[ -n "$release" ]]; then rm -rf -- "$release"; fi; }
trap cleanup EXIT
python3 scripts/build-public-site.py "$release"
# Include only the two known public hero images, not arbitrary repository data.
for asset in assets/golden-kef.webp assets/stages/welcome.webp; do
    [[ -f "$asset" && ! -L "$asset" ]] || { echo "Missing regular asset: $asset" >&2; exit 1; }
    install -D -m 0600 -- "$asset" "$release/$asset"
done
python3 scripts/verify-public-site.py "$release" --assets
# Preserve previous current if it exists. Failed builds never replace it.
if [[ -e "$state/current" && ! -L "$state/current" ]]; then
    echo "Unexpected current path; refusing to overwrite" >&2; exit 1
fi
ln -s -- "$release" "$next"
mv -Tf -- "$next" "$state/current"
release=""
trap - EXIT
printf 'Verified private staging release: %s\n' "$state/current"
printf 'No live website, nginx, bot or collector services changed.\n'
