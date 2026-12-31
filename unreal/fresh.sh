#!/usr/bin/env bash
# usage: fresh.sh [step.py[:STEPS] ...]. Gives heavy steps an editor with empty memory: closes the hidden one, opens a new one and runs the steps in it. "cabin.py:import,dress" runs only these parts.
H="$(cd "$(dirname "$0")" && pwd)"; bash "$H/quit.sh" >/dev/null; rm -f /d/SnowCarUE/Saved/steps/ready; (powershell -NoProfile -ExecutionPolicy Bypass -File "$H/server.ps1" -Rhi -MinCommitGB 0.6 > /d/SnowCarUE/Saved/server.out 2>&1 &) ; sleep 5; bash "$H/start.sh" || exit 1
for s in "$@"; do f="${s%%:*}"; p="${s#*:}"; [ "$p" = "$s" ] && p=""; { [ -n "$p" ] && echo "STEPS = tuple('$p'.split(','))"; cat "$H/py/$f"; } > "$H/py/_step.py"; echo "== $s"; "$H/ue.sh" _step.py 230 12 | grep -v " ok$\|^  warn\|^LogBlueprint\|LoadErrors" | cut -c1-600; done
