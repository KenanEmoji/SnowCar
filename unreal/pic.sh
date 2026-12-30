#!/usr/bin/env bash
# usage: pic.sh name '<json for free.py>' ... Sets each state in the running game, waits for lamps and exposure, and saves Saved/pics/<name>.png.
H="$(cd "$(dirname "$0")" && pwd)"; mkdir -p /d/SnowCarUE/Saved/pics
while [ $# -gt 1 ]; do echo "$2" > /d/SnowCarUE/Import/cam.json; "$H/ue.sh" free.py 20 3 | grep -v '^OK'; sleep "${WAIT:-1.2}"; echo "{\"shot\":\"$1\"}" > /d/SnowCarUE/Import/cam.json; "$H/ue.sh" free.py 20 3 | grep -v '^OK'; sleep 0.5; shift 2; done
