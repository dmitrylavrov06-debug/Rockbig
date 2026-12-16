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

echo 'Устанавливаю распознавание речи и шрифт для субтитров…'
/usr/bin/ffmpeg -hide_banner -filters 2>/dev/null | grep -E ' ass +' >/dev/null || {
 echo 'Нужен FFmpeg с фильтром ass (libass).' >&2
 exit 1
}
"$envdir/bin/python" -m pip install --disable-pip-version-check --only-binary=:all: -q 'faster-whisper==1.2.1' 'huggingface-hub<1'
assets="$base/subtitles"
install -d -m755 "$assets" "$assets/base" "$assets/fonts"
scratch=$(mktemp -d "$base/.speech.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
fetch_asset(){
 local target="$1" digest="$2" url="$3"
 if [[ -f "$target" ]] && echo "$digest  $target" | sha256sum -c --status -;then return 0;fi
 curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 --max-time 600 "$url" -o "$scratch/asset"
 echo "$digest  $scratch/asset" | sha256sum -c --quiet -
 install -m644 "$scratch/asset" "$target"
}
model=https://huggingface.co/Systran/faster-whisper-base/resolve/main
font=https://cdn.jsdelivr.net/npm/@expo-google-fonts/montserrat@0.4.2
fetch_asset "$assets/base/config.json" 56a6d8110d311f19c8f0471e562832c7527f146b567275bfca59fcf7c184da9a "$model/config.json"
fetch_asset "$assets/base/vocabulary.txt" 34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913 "$model/vocabulary.txt"
fetch_asset "$assets/base/tokenizer.json" fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab "$model/tokenizer.json"
fetch_asset "$assets/base/model.bin" d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9 "$model/model.bin"
fetch_asset "$assets/fonts/Montserrat.ttf" b48e6741b9889ede4ffe3d8acfda3e6917c62127537b19fe7206cba04e6ebb63 "$font/900Black/Montserrat_900Black.ttf"
fetch_asset "$assets/OFL.txt" 8b7141c03fa4f8d44e6345d5d4931709290f0f67875e452e95ac1fd3a027802e "$font/LICENSE_FONT"
runuser -u r50-creators -- env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 UCX_VFS_ENABLE=n HF_HUB_OFFLINE=1 "$envdir/bin/python" -I -c '
import sys
from faster_whisper import WhisperModel
WhisperModel(sys.argv[1],device="cpu",compute_type="int8",cpu_threads=2,local_files_only=True)
' "$assets/base"
