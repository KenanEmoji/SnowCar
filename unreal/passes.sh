#!/bin/bash
# usage: passes.sh name "console,commands" [least ms] [seconds]. Plays the test build and lists what the graphics card spends its time on, from nine frames while driving.
cd "$(dirname "$0")"; F=''; for i in ${FRAMES:-200 212 224 236 248 260 272 284 296}; do F="$F,$i:ProfileGPU"; done
powershell -NoProfile -ExecutionPolicy Bypass -File game.ps1 -Built -Seconds "${4:-14}" -Csv 1500 -Name "p_$1" -Exec "r.ProfileGPU.ShowUI 0,$2" -Extra "-csvExecCmds=\\\"${F:1}\\\"" | grep -v "Memory GB" | cut -c1-160
echo "== $1"; node passes.mjs "/d/SnowCarUE/Saved/p_$1.log" "${3:-0.4}"
