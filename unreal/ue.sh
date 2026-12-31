#!/usr/bin/env bash
# usage: ue.sh <file.py> [seconds]. Sends one step to the hidden editor started by server.ps1 and prints its result.
B=/d/SnowCarUE/Saved/steps; H="$(cd "$(dirname "$0")" && pwd)"; id="s$(date +%s%N)"; L=/d/SnowCarUE/Saved/server.log
n=$(wc -l < $L); { echo "import sys; sys.path.insert(0, '$(cygpath -m "$H/py")'); [sys.modules.pop(m, None) for m in ('common', 'mat', 'snow_mat', 'tracks_mat', 'optlist', 'bp', 'wbp', 'bring')]"; cat "$H/py/$1"; } > $B/$id.part && mv $B/$id.part $B/$id.py
for ((i = 0; i < ${2:-100} * 4; i++)); do [ -f $B/$id.out ] && break; [ -f $B/stopped ] && { cat $B/stopped; exit 1; }; [ $((i % 20)) = 19 ] && ! tasklist 2>/dev/null | grep -q UnrealEditor-Cmd && { echo 'the hidden editor is gone'; tail -40 $L | grep -iE 'error|assert|exception' | head -5 | cut -c1-300; exit 1; }; sleep 0.25; done
[ -f $B/$id.out ] && cat $B/$id.out || echo "no answer yet: $id"
tail -n +$((n + 1)) $L | grep -E "Error|error X|Ensure|Fatal" | grep -v "Display: LogPython" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | sort -u | cut -c1-500 | head -${3:-25}
