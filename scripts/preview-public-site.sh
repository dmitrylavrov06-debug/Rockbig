#!/usr/bin/env bash
# Build into an isolated new directory. Never changes nginx or production.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
command -v python3 >/dev/null || { echo "python3 required" >&2; exit 1; }
python3 -m py_compile scripts/build-public-site.py scripts/public_history.py scripts/public_translations.py scripts/public_learning.py scripts/verify-public-site.py
python3 -m unittest discover -s tests -p test_public_site.py -v
preview=$(mktemp -d)
cleanup() { rm -rf -- "$preview"; }
trap cleanup EXIT
python3 scripts/build-public-site.py "$preview"
# Assets in this repository are copied only into the isolated preview.
if [[ -d assets ]]; then
  cp -a assets "$preview/assets"
fi
python3 scripts/verify-public-site.py "$preview" --assets
trap - EXIT
printf 'Verified preview: %s\n' "$preview"
printf 'No production files or services were changed.\n'
