#!/usr/bin/env bash
# Invoked by install.sh and the upgrade script as root.
set -Eeuo pipefail
umask 022
base=/opt/r50-creators
envdir="$base/link-env"
if [[ ! -x /usr/bin/ffmpeg || ! -x /usr/bin/ffprobe ]] || ! python3 -c 'import ensurepip,venv' 2>/dev/null; then
 export DEBIAN_FRONTEND=noninteractive
 apt-get update -qq
 apt-get install -y --no-install-recommends python3-venv ffmpeg
fi
python3 -c "import sys; assert sys.version_info >= (3,11), 'Требуется Python 3.11 или новее'"
if [[ ! -x "$envdir/bin/python" ]]; then python3 -m venv "$envdir"; fi
"$envdir/bin/python" -m pip install --disable-pip-version-check --only-binary=:all: -q 'yt-dlp[default]==2026.12.12'
runuser -u r50-creators -- "$envdir/bin/python" -I -c 'import yt_dlp,yt_dlp_ejs; assert yt_dlp.version.__version__=="2026.12.12"'
