#!/usr/bin/env bash
# usage: sky.sh prefix. Photographs day, storm, night and stormy night with the game's own slow change between them.
cd "$(dirname "$0")"; ./ue.sh stop.py 20 >/dev/null; ./ue.sh play.py 60 >/dev/null; sleep 5; export WAIT=0.3; V='"from":[-620,200,190],"to":[200,0,110],"fov":70'
st(){ echo "$1" > /d/SnowCarUE/Import/cam.json; ./ue.sh free.py 20 >/dev/null; }
st "{\"car\":{\"Beam\":0},$V}"; sleep 2; ./pic.sh $1_day '{}'; st '{"weather":{"WantStorm":true}}'; sleep 6; ./pic.sh $1_storm '{}'; st '{"weather":{"WantNight":true}}'; sleep 6; ./pic.sh $1_nightstorm '{}'; st '{"weather":{"WantStorm":false}}'; sleep 8; ./pic.sh $1_night '{}'
