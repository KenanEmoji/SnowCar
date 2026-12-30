#!/usr/bin/env bash
# usage: trial.sh '{"car":{...}}'. Runs the driving tests in the running game with these values on the car.
H="$(dirname "$0")"; echo "$1" > /d/SnowCarUE/Import/cam.json; : > /d/SnowCarUE/Import/trial.txt; "$H/ue.sh" trial.py 20 3 | grep -v "^OK"
for ((i = 0; i < 45; i++)); do grep -qE "^(done|failed)" /d/SnowCarUE/Import/trial.txt && break; sleep 2; done; cat /d/SnowCarUE/Import/trial.txt; echo
