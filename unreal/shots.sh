#!/usr/bin/env bash
# usage: shots.sh prefix columns seconds "console,commands". Runs the test build and collects the pictures it takes: Saved/pics/<prefix>0.png ... and sheet_<prefix>.png.
H="$(cd "$(dirname "$0")" && pwd)"; touch "$TEMP/since"; powershell -NoProfile -ExecutionPolicy Bypass -File "$H/game.ps1" -Built -Seconds "$3" -Name v_shot -Exec "$4" | grep -v "Memory\|LogInit\|LogCsv" | head -5 | cut -c1-200; i=0; L=()
while read -r f; do cp "$f" "/d/SnowCarUE/Saved/pics/$1$i.png"; L+=("$1$i"); i=$((i + 1)); done < <(find /d/SnowCarUE/Build/Test/Windows/SnowCar/Saved/Screenshots -name "*.png" -newer "$TEMP/since" | sort); echo "$i pictures"; [ $i -gt 0 ] && powershell -NoProfile -ExecutionPolicy Bypass -File "$H/sheet.ps1" "D:\\SnowCarUE\\Saved\\pics\\sheet_$1.png" "$2" "${L[@]}"
