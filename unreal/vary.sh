#!/usr/bin/env bash
# usage: vary.sh "name|console,commands" ... Runs the packaged game once per variant and prints one line each.
cd "$(dirname "$0")"
for v in "$@"; do n="${v%%|*}"; n="${n//[^A-Za-z0-9_-]/_}"; c="${v#*|}"; powershell -NoProfile -ExecutionPolicy Bypass -File game.ps1 -Built -Seconds 22 -Csv ${FRAMES:-1500} -Name "v_$n" -Exec "$c" >/dev/null 2>&1; sleep 4; printf '%-14s ' "$n"; node gpu.mjs 2>&1 | head -1 | sed 's/^[^:]*: //'; done
