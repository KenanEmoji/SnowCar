#!/usr/bin/env bash
# usage: cam.sh '<json>'. Sets car, weather or camera values in the running game and may take a picture ("shot": true).
echo "$1" > /d/SnowCarUE/Import/cam.json; "$(dirname "$0")/ue.sh" cam.py 40 4
