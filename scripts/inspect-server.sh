#!/bin/bash
# Read-only: trace where nginx -t stalls. Changes nothing live.
F="/opt/FileMaker/FileMaker Server/NginxServer/conf/fms_nginx.conf"
echo "== strace tail (nginx -t, 8s)"
timeout 8 strace -f -tt -e trace=openat,read,connect,poll,write -o /tmp/ngx.trace /usr/sbin/nginx -t -c "$F" </dev/null >/dev/null 2>&1
tail -25 /tmp/ngx.trace | cut -c1-220
echo "== ssl lines in conf files"
grep -rnE "ssl_(certificate|certificate_key|password_file)" "/opt/FileMaker/FileMaker Server/NginxServer/conf/" 2>/dev/null | grep -v '^\S*:\s*[0-9]*:\s*#' | head -20
