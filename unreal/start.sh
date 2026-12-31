#!/usr/bin/env bash
# usage: start.sh. Waits until the hidden editor (server.ps1 -Rhi, started in the background) can take steps.
for ((i = 0; i < 90; i++)); do [ -f /d/SnowCarUE/Saved/steps/ready ] && grep -q "Engine is initialized" /d/SnowCarUE/Saved/server.log && exit 0; sleep 1.5; done; echo "the editor did not start"; exit 1
