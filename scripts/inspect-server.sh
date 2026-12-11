#!/bin/bash
# RECOVERY 2: nginx blocks on the .passphrase FIFO. If the SSL key is NOT encrypted, drop that line and start nginx.
D="/opt/FileMaker/FileMaker Server"
F="$D/NginxServer/conf/fms_nginx.conf"
KEY="$D/CStore/serverKey.pem"
echo "== key header"; head -1 "$KEY"; grep -c ENCRYPTED "$KEY"
if grep -q ENCRYPTED "$KEY"; then
  echo "KEY IS ENCRYPTED: not changing anything"; exit 1
fi
echo "== key is plain. backup + drop ssl_password_file line"
cp -p "$F" "$F.pre-recovery-$(date +%H%M%S)"
sed -i 's|^\(\s*\)ssl_password_file|\1# ssl_password_file|' "$F"
grep -n "ssl_password_file" "$F"
pkill -f "nginx -t -c" 2>/dev/null
timeout 30 systemctl stop com.filemaker.nginx.start.service </dev/null 2>&1; echo "stop rc=$?"
pkill -f "nginx: master" 2>/dev/null; sleep 2
echo "== start"; timeout 40 systemctl start --no-block com.filemaker.nginx.start.service </dev/null 2>&1; echo "rc=$?"
for i in $(seq 1 15); do
  sleep 3
  c=$(curl -sk -o /dev/null -m 5 -w '%{http_code}' https://127.0.0.1/ -H 'Host: worldcloud.com'); echo "try $i: $c"
  [ "$c" = "200" ] && break
done
ps -eo pid,lstart,cmd | grep "[n]ginx"
for u in / /fmws/ /admin-console/; do printf '%s=%s ' $u "$(curl -sk -o /dev/null -m 10 -w '%{http_code}' https://127.0.0.1$u -H 'Host: worldcloud.com')"; done; echo
