#!/usr/bin/env bash
# usage: lamps.sh out.png. Rebuilds the lamps and photographs every state by day and by night. Needs server.ps1 -Rhi.
cd "$(dirname "$0")"; export WAIT=0.6; ./ue.sh stop.py 20 >/dev/null; [ -z "$KEEP" ] && { ./ue.sh lamps.py 100; ./ue.sh car_logic.py 100; }; ./ue.sh play.py 60 >/dev/null; sleep 6
V='"from":[-560,130,150],"to":[-120,0,66],"fov":45'; OFF='"Hazard":false,"Signal":0,"HandOn":false,"Beam":0'; N='"weather":{"WantNight":true}'
./pic.sh off "{\"car\":{$OFF},$V}" low "{\"car\":{\"Beam\":1}}" hazard "{\"car\":{\"Beam\":0,\"Hazard\":true,\"BlinkTime\":-90.0}}" left "{\"car\":{\"Hazard\":false,\"Signal\":-1,\"BlinkTime\":-90.0}}" stop "{\"car\":{\"Signal\":0,\"HandOn\":true}}" back "{\"car\":{\"HandOn\":false},\"gear\":-1}"
echo "{$N,\"gear\":0,\"car\":{\"Beam\":1}}" > /d/SnowCarUE/Import/cam.json; ./ue.sh free.py 20 >/dev/null; sleep 6
./pic.sh n_low "{\"car\":{\"Beam\":1}}" n_hazard "{\"car\":{\"Hazard\":true,\"BlinkTime\":-90.0}}" n_stop "{\"car\":{\"Hazard\":false,\"HandOn\":true}}" n_back "{\"car\":{\"HandOn\":false},\"gear\":-1}" n_front '{"gear":0,"car":{"Hazard":true,"BlinkTime":-90.0},"from":[560,170,120],"to":[120,0,72],"fov":45}'
echo '{"weather":{"WantNight":false}}' > /d/SnowCarUE/Import/cam.json; ./ue.sh free.py 20 >/dev/null; sleep 6; ./pic.sh front '{"car":{"Hazard":true,"BlinkTime":-90.0}}'
powershell -NoProfile -ExecutionPolicy Bypass -File sheet.ps1 "$1" 3 off low hazard left stop back n_low n_hazard n_stop n_back n_front front
