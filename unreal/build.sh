#!/usr/bin/env bash
# usage: build.sh "step.py[:PARTS] step.py|step.py" ["commands to run after the build"]. Runs the steps in hidden editors ("|" begins a new one with empty memory), then packages the test build. Stops without building when a step fails. Log of the steps: $TEMP/steps.txt
cd "$(dirname "$0")"; S="${TEMP:-/tmp}/steps.txt"; : > "$S"; IFS='|' read -ra G <<< "$1"
for g in "${G[@]}"; do bash fresh.sh $g >> "$S" 2>&1; bash quit.sh >/dev/null; sleep 4; if grep -qE "FAILED|Error: |hidden editor (was|is)" "$S"; then echo "NOT BUILT"; grep -v "^  File\|~~~\|\^\^\^\|^S_" "$S" | cut -c1-700 | tail -30; exit 1; fi; echo "in: $g"; done
powershell -NoProfile -ExecutionPolicy Bypass -File package.ps1 -Config Development 2>&1 | grep -E "BUILD|FAIL|Error:" | cut -c1-260; [ -n "$2" ] && eval "$2"; echo "all done"
