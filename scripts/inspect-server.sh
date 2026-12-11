#!/bin/bash
# Read-only: prints web server settings. Changes nothing.
F="/opt/FileMaker/FileMaker Server/NginxServer/conf/fms_nginx.conf"
echo "== lines 1-60"; sed -n 1,60p "$F"
echo "== lines 100-160"; sed -n 100,160p "$F"
echo "== lines 325-345"; sed -n 325,345p "$F"
echo "== diff vs Sep backup"; diff "$F.bak" "$F" | head -40
echo "== is FileMaker restarting config? stat"; stat -c '%y %U' "$F"
