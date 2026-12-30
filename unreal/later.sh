#!/usr/bin/env bash
# usage: later.sh. Builds the game to play as soon as nobody uses it: waits until the project's editor and the game are closed.
cd "$(dirname "$0")"; busy(){ powershell -NoProfile -c "if (Get-CimInstance Win32_Process -Filter \"Name like 'UnrealEditor%' or Name like 'SnowCar%'\" | ? { \$_.CommandLine -match 'SnowCarUE' }) { exit 0 } else { exit 1 }"; }
while busy; do sleep 10; done; sleep 5; powershell -NoProfile -ExecutionPolicy Bypass -File package.ps1 -Config Shipping -NoCook 2>&1 | grep -E "^exit|BUILD|no turn" | cut -c1-120
