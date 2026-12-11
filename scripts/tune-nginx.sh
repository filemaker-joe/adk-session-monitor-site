#!/bin/bash
# Usage: tune-nginx.sh check|apply
# Adds gzip for static text and cache headers for /assets/ to FileMaker's nginx config.
# nginx -t cannot be used here: it blocks reading the .passphrase FIFO that only FileMaker feeds.
# So the change goes live through FileMaker's own restart unit, with an automatic rollback.
set -u
MODE="${1:-check}"
DIR="/opt/FileMaker/FileMaker Server/NginxServer/conf"
F="$DIR/fms_nginx.conf"
TS=$(date +%Y%m%d-%H%M%S)
NEW="/tmp/fms_nginx.conf.new"
BK="$DIR/fms_nginx.conf.pre-perf-$TS"
UNIT="com.filemaker.nginx.restart.service"

# stray test processes from earlier attempts can steal the passphrase pipe
pkill -f "nginx -t -c" 2>/dev/null; sleep 1

cp "$F" "$NEW"
python3 - "$NEW" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
if "worldcloud-perf" in s:
    print("already tuned"); sys.exit(0)
gz_anchor = " # compression\n"
assert s.count(gz_anchor) == 1, "gzip anchor not found exactly once"
s = s.replace(gz_anchor, gz_anchor +
    " # worldcloud-perf: compress static text (HTML, CSS, JS, SVG). JSON and XML left alone.\n"
    " gzip on;\n gzip_comp_level 5;\n gzip_min_length 1000;\n gzip_vary on;\n"
    " gzip_types text/css text/plain text/javascript application/javascript image/svg+xml;\n")
loc_anchor = "    location ^~ /fmi {\n      return 404;\n    }\n"
assert s.count(loc_anchor) == 1, "location anchor not found exactly once"
s = s.replace(loc_anchor,
    "    # worldcloud-perf: cache static site assets. CSS/JS/SVG short because file names are not versioned.\n"
    "    location ~* ^/assets/.*\\.(woff2|webp|jpg|jpeg|png|ico)$ {\n      expires 30d;\n    }\n"
    "    location ~* ^/assets/.*\\.(css|js|svg)$ {\n      expires 1h;\n    }\n\n" + loc_anchor)
open(p, "w").write(s)
print("edited copy written")
PY

echo "== diff (live vs edited)"; diff "$F" "$NEW"
[ "$MODE" = "apply" ] || { echo "CHECK ONLY: nothing changed"; exit 0; }

probe() {  # prints status codes for a fixed set of URLs
  for u in / /assets/css/tech.css /fmws/ /fmi/data/version /admin-console/; do
    printf '%s=%s ' "$u" "$(curl -sk -o /dev/null -m 15 -w '%{http_code}' "https://127.0.0.1$u" -H 'Host: worldcloud.com')"
  done; echo
}
echo "== baseline"; BASE=$(probe); echo "$BASE"
echo "== backup to $BK"; cp -p "$F" "$BK" || { echo "backup failed"; exit 1; }
cat "$NEW" > "$F"

restart_nginx() {
  timeout 90 systemctl start "$UNIT" </dev/null 2>&1; echo "unit rc=$?"
  for i in $(seq 1 30); do
    sleep 2
    c=$(curl -sk -o /dev/null -m 5 -w '%{http_code}' https://127.0.0.1/ -H 'Host: worldcloud.com')
    [ "$c" = "200" ] && return 0
  done
  return 1
}

echo "== restart via FileMaker unit"
restart_nginx; R=$?
AFTER=$(probe); echo "after: $AFTER"
if [ $R -eq 0 ] && [ "$AFTER" = "$BASE" ]; then
  echo "== verified: same responses as before"
  curl -skI -H 'Accept-Encoding: gzip' https://127.0.0.1/assets/css/tech.css -H 'Host: worldcloud.com' | grep -iE "content-encoding|cache-control|expires"
  curl -skI https://127.0.0.1/assets/fonts/inter-latin.woff2 -H 'Host: worldcloud.com' | grep -iE "cache-control|expires"
  ps -eo pid,lstart,cmd | grep "[n]ginx: master"
  exit 0
fi
echo "== VERIFY FAILED: rolling back"
cat "$BK" > "$F"
restart_nginx; echo "rollback restart result=$?"; echo "after rollback: $(probe)"
exit 1
