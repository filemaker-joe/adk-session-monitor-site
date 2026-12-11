#!/bin/bash
# Read-only: prints web server settings. Changes nothing.
NG="/opt/FileMaker/FileMaker Server/NginxServer"
echo "== dirs"; ls "$NG" "$NG/conf" 2>&1 | head -40
echo "== gzip / cache / include / location lines in fms_nginx.conf"
grep -nE "gzip|brotli|expires|Cache-Control|add_header|include|location|root " "$NG/conf/fms_nginx.conf" 2>&1 | head -80
echo "== conf dir"; ls -la "$NG/conf" 2>&1 | head -30
echo "== nginx processes"; ps aux | grep -i "[n]ginx" | head -6
echo "== FileMaker Server dir"; ls "/opt/FileMaker/FileMaker Server" 2>&1 | head -20
echo "== binaries"; ls "$NG/sbin" 2>&1; which nginx 2>&1
