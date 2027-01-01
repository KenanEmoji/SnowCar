#!/usr/bin/env bash
# usage: acts.sh name "console,commands" "frame:command,frame:command,..." [seconds]. Plays the test build and gives it console commands at set frames: 'ke * AskGear 1', 'set WBP_Menu_C Glove 1', 'getall BP_Niva_C JobR', 'Shot'.
# ARGS="-UseFixedTimeStep -FPS=60" gives every frame the same length, so taking pictures does not make the game jump.
# MAP=TestGround plays on the test ground, MAP=menu begins with the start screen, FRAMES=3000 plays longer than 1500 frames, WIDE=640 TALL=360 plays small and fast, SOUND=1 plays with sound, muted in the Windows mixer.
# Prints what 'getall' answered as one line per frame. Pictures go to Saved/pics/<name>0.png ...
ARGS="${ARGS:-}"; H="$(cd "$(dirname "$0")" && pwd)"; L="/d/SnowCarUE/Saved/a_$1.log"; touch "$TEMP/since_$1"
powershell -NoProfile -ExecutionPolicy Bypass -File "$H/game.ps1" -Built -Seconds "${4:-14}" -W "${WIDE:-2560}" -H "${TALL:-1440}" -Csv "${FRAMES:-1500}" -Map "${MAP:-}" -Name "a_$1" ${SOUND:+-Sound} -Exec "$2" -Extra "$ARGS -csvExecCmds=\\\"$3\\\"" | grep -iE "ended|Fatal|Ensure" | cut -c1-60
grep -oE "\[ *[0-9]+\].*[A-Za-z]+_[A-Za-z]+_C_[0-9]+\.[A-Za-z]+ = .*" "$L" | sed -E 's/^\[ *([0-9]+)\].*\.([A-Za-z]+) = (.*)$/\1 \2=\3/' | awk '{f=$1; $1=""; if(f!=p){if(p!="")print p":"s; p=f; s=""} s=s $0} END{print p":"s}'
i=0; while read -r f; do cp "$f" "/d/SnowCarUE/Saved/pics/$1$i.png"; i=$((i + 1)); done < <(find /d/SnowCarUE/Build/Test/Windows/SnowCar/Saved/Screenshots -name "*.png" -newer "$TEMP/since_$1" | sort); echo "$i pictures"
