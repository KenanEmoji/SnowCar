#!/usr/bin/env bash
# usage: drive.sh folder [class = BP_Driver_C]. Two fixed drives in the test build with every frame the same length: the hands, the lever, the buttons and the wheel are written to <folder>/hands.txt, pictures of the same moments to <folder>/*.png.
# Run it before and after a change that must not change anything, then: node same.mjs folder1 folder2
H="$(cd "$(dirname "$0")" && pwd)"; O="$1"; C="${2:-BP_Driver_C}"; mkdir -p "$O"; export ARGS="-UseFixedTimeStep -FPS=60"; cam="150:set BP_Niva_C CamIndex 2,151:ke * ApplyCamera"
at(){ q="$q,$1:ke * SetSteeringInput $2"; }; rec(){ f=$1; while [ $f -lt $2 ]; do for v in $4; do q="$q,$f:getall $C $v"; done; f=$((f + $3)); done; }
out(){ grep -oE "\[ *[0-9]+\].*_C_[0-9]+\.[A-Za-z]+ = .*" "/d/SnowCarUE/Saved/a_$1.log" | sed -E "s/^\[ *([0-9]+)\].*\.([A-Za-z]+) = (.*)\$/$1 \1 \2 \3/" | tr -d '\r'; }
q="$cam"; at 300 1; at 380 -1; at 460 1; at 490 -1; at 520 0.4; at 580 0; rec 300 650 5 "NowL NowR SteerNow"; bash "$H/acts.sh" b_turn "ke * CloseMenu" "$q" 12 >/dev/null
q="$cam,260:ke * SetThrottleInput 0.6,300:ke * AskGear 1,306:ke * AskPress ${LEFT:-1},420:ke * AskPress ${HAZARD:-0}"; at 440 0.5; at 520 -0.5; rec 262 640 6 "NowR JobR LeverGear LegPush"; bash "$H/acts.sh" b_jobs "ke * CloseMenu" "$q" 12 >/dev/null
{ out b_turn; out b_jobs; } > "$O/hands.txt"; wc -l < "$O/hands.txt"
q="$cam,300:Shot"; at 301 1; q="$q,330:Shot,380:Shot,381:ke * AskGear 1,404:Shot"; at 405 0; q="$q,470:set $C LookYaw 60,490:Shot,491:set $C LookPitch -50,510:Shot"; bash "$H/acts.sh" b_pic "ke * CloseMenu" "$q" 12 | tail -1; for i in 0 1 2 3 4 5; do cp "/d/SnowCarUE/Saved/pics/b_pic$i.png" "$O/$i.png"; done
