#!/usr/bin/env bash
# Read-only deployment diagnostics. No nginx reload, no credentials or raw records printed.
set -u
export LC_ALL=C
domain=goldenkef.xyz
db=/home/jetcollector/history.db
echo "=== Runtime ==="
if [[ -r /etc/os-release ]]; then grep -E '^(PRETTY_NAME|VERSION_ID)=' /etc/os-release; fi
python3 --version 2>/dev/null || true
echo "=== Nginx ==="
if command -v nginx >/dev/null; then
    if nginx -t >/dev/null 2>&1; then
        echo "nginx_config=OK"
    else
        echo "nginx_config=FAILED_OR_PERMISSION_DENIED"
    fi
    # Print only simple filesystem root/alias directives, not the full configuration.
    nginx -T 2>/dev/null | awk '
        $1 ~ /^(root|alias)$/ && $2 ~ /^\/[a-zA-Z0-9_./-]+;$/ {
            sub(/;$/, "", $2); print $1 "=" $2
        }' | sort -u
else
    echo "nginx=NOT_FOUND"
fi
if command -v systemctl >/dev/null; then
    echo "=== Services and timers ==="
    for unit in nginx luckyjet-web luckyjet-round-view luckyjet-history; do
        status=$(systemctl is-active "$unit.service" 2>/dev/null || true)
        printf '%s=%s\n' "$unit" "$status"
    done
    systemctl list-unit-files --no-legend --no-pager 2>/dev/null |
        awk '$1 ~ /(luckyjet|goldenkef|public-site|seo|jet-monitor)/ {print $1, $2}' || true
fi
echo "=== Known public snapshot and assets ==="
for file in /var/lib/luckyjet-history/round-view.json /opt/luckyjet/assets/golden-kef.webp; do
    if [[ -r "$file" ]]; then
        stat -c '%n bytes=%s modified=%y' "$file"
    else
        printf '%s unreadable_or_missing\n' "$file"
    fi
done
echo "=== Read-only collector schema check ==="
python3 - "$db" <<'PY'
import sqlite3
import sys
from pathlib import Path
from contextlib import closing
try:
    path = Path(sys.argv[1])
    print("history_db_bytes=" + str(path.stat().st_size))
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True, timeout=3)) as db:
        db.execute("PRAGMA query_only=ON")
        columns = {row[1] for row in db.execute("PRAGMA table_info(rounds)")}
        required = {"round_id", "multiplier", "observed_at", "source"}
        print("history_schema=" + ("OK" if required <= columns else "MISSING_REQUIRED_COLUMNS"))
        print("missing_columns=" + ",".join(sorted(required - columns)))
except (OSError, sqlite3.Error) as exc:
    print("history_db=UNAVAILABLE (" + type(exc).__name__ + ")")
PY
echo "=== Public HTTPS status (no authentication) ==="
if command -v curl >/dev/null; then
    for route in / /robots.txt /sitemap.xml /statistics/ /history/ /methodology/ /app/; do
        result=$(curl -s --connect-timeout 3 --max-time 6 -o /dev/null -w '%{http_code}' "https://$domain$route" || true)
        printf '%s %s\n' "$route" "$result"
    done
else
    echo "curl=NOT_FOUND"
fi
echo "=== End: no production changes made ==="
