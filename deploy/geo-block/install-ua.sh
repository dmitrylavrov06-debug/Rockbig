#!/usr/bin/env bash
# First installation only. Ubuntu nginx package, direct client connections.
set -Eeuo pipefail
umask 022
[[ $EUID == 0 ]] || { echo "Run as root" >&2; exit 1; }
cd "$(dirname "$0")"
[[ -f ua.html ]]
nginx -t
a=$(readlink -f /etc/nginx/sites-enabled/goldenkef-public)
b=$(readlink -f /etc/nginx/sites-enabled/luckyjet)
[[ -f "$a" && -f "$b" && "$a" != "$b" ]]
dbdir=/var/lib/goldenkef-geo
conf=/etc/nginx/conf.d/goldenkef-geo.conf
snippet=/etc/nginx/snippets/goldenkef-ua.conf
updater=/usr/local/sbin/goldenkef-geo-update
unit=/etc/systemd/system/goldenkef-geo-update.service
timer=/etc/systemd/system/goldenkef-geo-update.timer
for p in "$dbdir" "$conf" "$snippet" "$updater" "$unit" "$timer"; do
    [[ ! -e "$p" && ! -L "$p" ]] || { echo "Already exists: $p; refusing to overwrite" >&2; exit 1; }
done
# Check exact TLS server markers and reject existing regional rewrite configuration.
python3 - "$a" "$b" <<'PY'
import pathlib, sys, re
for f, names in zip(sys.argv[1:], ("goldenkef.xyz www.goldenkef.xyz", "luckyjet1w.duckdns.org")):
    s=pathlib.Path(f).read_text()
    marker="server_name "+names+";"
    assert s.count(marker)==2, f"Unexpected server names: {f}"
    assert re.search(r"^\s*server\s*\{\s*"+re.escape(marker),s,re.M), f"Unexpected TLS block: {f}"
    assert "goldenkef-ua.conf" not in s
    assert not re.search(r"^\s*error_page\s+[^;]*\b418\b", s,re.M), f"Existing error 418: {f}"
PY
# Package installation is deliberately not undone by config rollback.
apt-get install -y libnginx-mod-http-geoip2 mmdb-bin
nginx -t
backup=$(mktemp -d /var/backups/goldenkef-geo.XXXXXX)
chmod 700 "$backup"
cp -a "$a" "$backup/goldenkef-public"
cp -a "$b" "$backup/luckyjet"
printf '%s\n%s\n' "$a" "$b" > "$backup/config-paths"
echo "BACKUP: $backup"
rollback() {
    rc=$?
    trap - EXIT
    if (( rc != 0 )); then
        echo "Installation failed: restoring original site configuration" >&2
        set +e
        systemctl disable --now goldenkef-geo-update.timer 2>/dev/null
        systemctl stop goldenkef-geo-update.service 2>/dev/null
        cp -a "$backup/goldenkef-public" "$a"
        cp -a "$backup/luckyjet" "$b"
        rm -f "$conf" "$snippet" "$updater" "$unit" "$timer"
        systemctl daemon-reload
        if nginx -t && systemctl reload nginx; then
            echo "Configuration restored. Database files retained in $dbdir."
        else
            echo "ROLLBACK NEEDS ATTENTION: $backup" >&2
        fi
    fi
    exit "$rc"
}
trap rollback EXIT
install -d -m 0755 "$dbdir"
python3 - "$dbdir/ua.html" <<'PY'
from pathlib import Path
import sys
s=Path("ua.html").read_text(encoding="utf-8")
assert s.count("</footer>")==1
s=s.replace("</footer>", ' · <a style="color:inherit" href="https://db-ip.com" rel="noreferrer">IP Geolocation by DB-IP</a></footer>')
Path(sys.argv[1]).write_text(s,encoding="utf-8")
PY
chmod 644 "$dbdir/ua.html"
cat > "$updater" <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
dir=/var/lib/goldenkef-geo
exec 9>"$dir/update.lock"
flock -n 9 || exit 0
month=$(date -u +%Y-%m)
previous=$(date -u -d "$(date -u +%Y-%m-01) -1 month" +%Y-%m)
if [[ -s "$dir/country.mmdb" && -f "$dir/month" && "$(cat "$dir/month")" == "$month" ]]; then
    exit 0
fi
tmp=$(mktemp -d "$dir/.download.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
for release in "$month" "$previous"; do
    # Never replace an existing database with an older release.
    if [[ -s "$dir/country.mmdb" && -f "$dir/month" && "$(cat "$dir/month")" == "$release" ]]; then
        echo "Current month not yet available; retaining $release" >&2
        exit 0
    fi
    if curl --proto '=https' --proto-redir '=https' -fLsS --connect-timeout 15 --max-time 180 \
        "https://download.db-ip.com/free/dbip-country-lite-$release.mmdb.gz" -o "$tmp/country.gz" &&
       gzip -dc "$tmp/country.gz" > "$tmp/country.mmdb" &&
       mmdblookup --file "$tmp/country.mmdb" --ip 8.8.8.8 country iso_code | grep -Eq '"[A-Z]{2}"' &&
       mmdblookup --file "$tmp/country.mmdb" --ip 194.44.0.1 country iso_code | grep -Eq '"UA"'; then
        chmod 644 "$tmp/country.mmdb"
        mv -f "$tmp/country.mmdb" "$dir/country.mmdb"
        printf '%s\n' "$release" > "$tmp/month"
        mv -f "$tmp/month" "$dir/month"
        echo "DB-IP country database installed: $release"
        exit 0
    fi
done
echo "No validated database available; existing database left unchanged" >&2
exit 1
SH
chmod 755 "$updater"
"$updater"
cat > "$conf" <<'NGINX'
geoip2 /var/lib/goldenkef-geo/country.mmdb {
    auto_reload 1h;
    $goldenkef_country default=ZZ source=$remote_addr country iso_code;
}
map "$goldenkef_country:$uri" $goldenkef_ua_block {
    volatile;
    default 0;
    "UA:/__goldenkef_region_denied.html" 0;
    ~^UA: 1;
}
NGINX
cat > "$snippet" <<'NGINX'
# Private intermediate status avoids replacing unrelated 403 responses.
error_page 418 =403 /__goldenkef_region_denied.html;
if ($goldenkef_ua_block) { return 418; }
location = /__goldenkef_region_denied.html {
    internal;
    alias /var/lib/goldenkef-geo/ua.html;
    default_type text/html;
    add_header Cache-Control "no-store" always;
    add_header X-Robots-Tag "noindex, nofollow" always;
}
NGINX
python3 - "$a" "$b" <<'PY'
import pathlib, re, sys
for f, names in zip(sys.argv[1:], ("goldenkef.xyz www.goldenkef.xyz", "luckyjet1w.duckdns.org")):
    p=pathlib.Path(f)
    s=p.read_text()
    pat=r"(^[ \t]*server\s*\{\s*"+re.escape("server_name "+names+";")+")"
    s,n=re.subn(pat,lambda m:m[0]+"\n    include /etc/nginx/snippets/goldenkef-ua.conf;",s,count=1,flags=re.M)
    assert n==1
    p.write_text(s)
PY
nginx -t
nginx -T 2>&1 | grep -F '# configuration file /etc/nginx/conf.d/goldenkef-geo.conf:' >/dev/null
systemctl reload nginx
# A loopback check validates that normal access still works, not remote UA blocking.
for host in goldenkef.xyz luckyjet1w.duckdns.org; do
    status=$(curl --noproxy '*' --resolve "$host:443:127.0.0.1" --max-time 20 -sS -o /dev/null -w '%{http_code}' "https://$host/")
    echo "$host local HTTPS: $status"
    [[ "$status" == 200 ]]
done
cat > "$unit" <<'UNIT'
[Unit]
Description=Refresh GOLDEN KEF DB-IP country database
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/goldenkef-geo-update
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/lib/goldenkef-geo
PrivateTmp=true
UNIT
cat > "$timer" <<'UNIT'
[Unit]
Description=Check GOLDEN KEF country database daily
[Timer]
OnCalendar=daily
RandomizedDelaySec=1h
Persistent=true
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now goldenkef-geo-update.timer
systemctl is-active --quiet goldenkef-geo-update.timer
echo "INSTALL COMPLETE"
echo "BACKUP: $backup"
echo "Test actual Ukrainian and non-Ukrainian client access independently."
