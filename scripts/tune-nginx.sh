#!/bin/bash
# Usage: tune-nginx.sh check|apply
# Adds gzip for static text and cache headers for /assets/ to FileMaker's nginx config.
# check: builds the edited config in /tmp and runs "nginx -t" on it. Changes nothing live.
# apply: backs up the live file, installs the edit, tests, reloads, verifies, and rolls back on any failure.
set -u
MODE="${1:-check}"
DIR="/opt/FileMaker/FileMaker Server/NginxServer/conf"
F="$DIR/fms_nginx.conf"
TS=$(date +%Y%m%d-%H%M%S)
NEW="/tmp/fms_nginx.conf.new"
BK="$DIR/fms_nginx.conf.pre-perf-$TS"

cp "$F" "$NEW"
python3 - "$NEW" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
if "worldcloud-perf" in s:
    print("already tuned"); sys.exit(0)

gz_anchor = " # compression\n"
assert s.count(gz_anchor) == 1, "gzip anchor not found exactly once"
gz = gz_anchor + (
    " # worldcloud-perf: compress static text (HTML, CSS, JS, SVG). JSON and XML left alone.\n"
    " gzip on;\n gzip_comp_level 5;\n gzip_min_length 1000;\n gzip_vary on;\n"
    " gzip_types text/css text/plain text/javascript application/javascript image/svg+xml;\n"
)
s = s.replace(gz_anchor, gz)

loc_anchor = "    location ^~ /fmi {\n      return 404;\n    }\n"
assert s.count(loc_anchor) == 1, "location anchor not found exactly once"
loc = (
    "    # worldcloud-perf: cache static site assets. CSS/JS/SVG short because file names are not versioned.\n"
    "    location ~* ^/assets/.*\\.(woff2|webp|jpg|jpeg|png|ico)$ {\n      expires 30d;\n    }\n"
    "    location ~* ^/assets/.*\\.(css|js|svg)$ {\n      expires 1h;\n    }\n\n"
)
s = s.replace(loc_anchor, loc + loc_anchor)
open(p, "w").write(s)
print("edited copy written")
PY

echo "== diff (live vs edited)"; diff "$F" "$NEW"
echo "== nginx -t on edited copy"
/usr/sbin/nginx -t -c "$NEW" 2>&1; RC=$?
if [ $RC -ne 0 ]; then echo "TEST FAILED, nothing changed"; exit 1; fi
if [ "$MODE" != "apply" ]; then echo "CHECK ONLY: config is valid, nothing changed"; exit 0; fi

echo "== APPLY: backup to $BK"
cp -p "$F" "$BK" || { echo "backup failed"; exit 1; }
cat "$NEW" > "$F"
MASTER=$(pgrep -o -f "nginx: master process")
echo "== reload master $MASTER"
kill -HUP "$MASTER"; sleep 3

verify() {
  ok=1
  c=$(curl -sk -o /dev/null -m 15 -w '%{http_code}' https://127.0.0.1/ -H 'Host: worldcloud.com'); echo "site: $c"; [ "$c" = "200" ] || ok=0
  c=$(curl -sk -o /dev/null -m 15 -w '%{http_code}' https://127.0.0.1/fmi/data/version -H 'Host: worldcloud.com'); echo "data api version: $c"; [ "$c" = "200" ] || ok=0
  c=$(curl -sk -o /dev/null -m 15 -w '%{http_code}' https://127.0.0.1/assets/css/tech.css -H 'Host: worldcloud.com'); echo "css: $c"; [ "$c" = "200" ] || ok=0
  return $ok
}
if verify; then
  echo "== verified OK"
  curl -skI -H 'Accept-Encoding: gzip' https://127.0.0.1/assets/css/tech.css -H 'Host: worldcloud.com' | grep -iE "content-encoding|cache-control|expires"
  curl -skI https://127.0.0.1/assets/fonts/inter-latin.woff2 -H 'Host: worldcloud.com' | grep -iE "cache-control|expires"
  exit 0
fi
echo "== VERIFY FAILED: rolling back"
cat "$BK" > "$F"; kill -HUP "$MASTER"; sleep 3
c=$(curl -sk -o /dev/null -m 15 -w '%{http_code}' https://127.0.0.1/ -H 'Host: worldcloud.com'); echo "after rollback site: $c"
exit 1
