#!/bin/bash
# Read-only diagnostic: why does "nginx -t" hang? Changes nothing live.
F="/opt/FileMaker/FileMaker Server/NginxServer/conf/fms_nginx.conf"
echo "== nginx binary"; ls -l /usr/sbin/nginx; /usr/sbin/nginx -V 2>&1 | head -3
echo "== nginx -t on LIVE conf (20s limit)"
timeout 20 /usr/sbin/nginx -t -c "$F" 2>&1; echo "rc=$?"
echo "== nginx -t on a trivial conf (10s limit)"
printf 'events {}\nhttp { server { listen 127.0.0.1:18080; } }\n' > /tmp/trivial-nginx.conf
timeout 10 /usr/sbin/nginx -t -c /tmp/trivial-nginx.conf -p /tmp 2>&1; echo "rc=$?"
echo "== resolver / upstream / include lines in live conf"
grep -nE "^\s*(resolver|upstream|include|server\s+[a-z0-9.-]+:)" "$F" | head -40
echo "== DNS"
head -5 /etc/resolv.conf
timeout 5 getent hosts localhost; echo "getent rc=$?"
echo "== strace?"; which strace
