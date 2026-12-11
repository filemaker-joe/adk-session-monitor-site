#!/bin/bash
# RECOVERY: bring FileMaker's nginx back up. Config is already restored to the original.
F="/opt/FileMaker/FileMaker Server/NginxServer/conf/fms_nginx.conf"
echo "== conf has perf edits? (expect 0)"; grep -c worldcloud-perf "$F"
echo "== state before"; ps -eo pid,lstart,cmd | grep "[n]ginx"; systemctl is-active com.filemaker.nginx.start.service fmshelper.service
echo "== start unit"; timeout 60 systemctl start com.filemaker.nginx.start.service </dev/null 2>&1; echo "rc=$?"
for i in $(seq 1 20); do
  sleep 3
  c=$(curl -sk -o /dev/null -m 5 -w '%{http_code}' https://127.0.0.1/ -H 'Host: worldcloud.com')
  echo "try $i: $c"; [ "$c" = "200" ] && break
done
echo "== state after"; ps -eo pid,lstart,cmd | grep "[n]ginx"
echo "== journal"; journalctl -u com.filemaker.nginx.restart.service -u com.filemaker.nginx.start.service --no-pager -n 25 2>&1 | cut -c1-220
echo "== nginx error log"; tail -15 "/opt/FileMaker/FileMaker Server/NginxServer/logs/error.log" 2>/dev/null | cut -c1-220
