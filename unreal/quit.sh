#!/usr/bin/env bash
# usage: quit.sh. Closes the hidden editor and waits until it is really gone: two at once do not fit into memory.
touch /d/SnowCarUE/Saved/steps/quit; for ((i = 0; i < 60; i++)); do tasklist 2>/dev/null | grep -q UnrealEditor-Cmd || break; sleep 0.5; done; rm -f /d/SnowCarUE/Saved/steps/quit; tasklist | grep -c UnrealEditor-Cmd
