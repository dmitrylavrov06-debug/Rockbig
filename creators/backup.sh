#!/usr/bin/env bash
set -euo pipefail
umask 077
dest=/var/backups/r50-creators
install -d -m700 "$dest"
tmp=$(mktemp -d "$dest/stage.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cp /etc/r50-creators/server.env "$tmp/server.env"
/opt/r50-creators/current/node -e 'const {DatabaseSync,backup}=require("node:sqlite");const db=new DatabaseSync("/var/lib/r50-creators/app.sqlite",{readOnly:true});backup(db,process.argv[1]).then(()=>db.close()).catch(e=>{console.error(e.message);process.exitCode=1})' "$tmp/app.sqlite"
out="$dest/r50-$(date -u +%Y%m%dT%H%M%S)-$$.tgz"
tar -czf "$out" -C "$tmp" app.sqlite server.env
echo "$out"
