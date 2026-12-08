#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $EUID -eq 0 ]] || { echo "Run as root"; exit 1; }
domain=goldenkef.xyz
root=/var/www/goldenkef
conf=/etc/nginx/sites-available/goldenkef-public
enabled=/etc/nginx/sites-enabled/goldenkef-public
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
python3 scripts/build-public-site.py "$stage"
install -D -m 644 assets/golden-kef.webp "$stage/assets/golden-kef.webp"
for scene in aviator welcome account registration deposit access; do
 install -D -m 644 "assets/stages/$scene.webp" "$stage/assets/stages/$scene.webp"
done
for f in index.html aviator/index.html statistics/index.html history/index.html records/index.html faq/index.html about/index.html robots.txt sitemap.xml style.css hi-in/index.html hi-in/learn/index.html hi-in/statistics/index.html hi-in/history/index.html hi-in/faq/index.html hi-in/style.css .site-text-catalog.json .site-support.html; do
 test -s "$stage/$f"
done
install -d -m 755 "$root"
cp -r "$stage/." "$root/"
chmod -R a+rX "$root"
if [[ ! -e "$conf" ]]; then
cat > "$conf" <<'NGINX'
server {
    listen 80;
    server_name goldenkef.xyz www.goldenkef.xyz;
    root /var/www/goldenkef;
    index index.html;
    location / {
        try_files $uri $uri/ =404;
    }
    location ~ /\. {
        deny all;
    }
}
NGINX
fi
created=0
if [[ ! -L "$enabled" && ! -e "$enabled" ]]; then
 ln -s "$conf" "$enabled"
 created=1
fi
if ! nginx -t; then
 if [[ $created == 1 ]]; then rm "$enabled"; fi
 exit 1
fi
systemctl reload nginx
curl --fail --silent --show-error -H "Host: $domain" http://127.0.0.1/ -o /dev/null
echo "Public site installed. Verify public DNS before issuing TLS."
echo "dig +short goldenkef.xyz A"
echo "dig +short www.goldenkef.xyz A"
