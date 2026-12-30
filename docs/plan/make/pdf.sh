#!/usr/bin/env bash
# usage: pdf.sh. Prints plan.html to docs/SnowCar-plan.pdf.
cd "$(dirname "$0")"; P="$(cygpath -w "$(mktemp -d)")"
"/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" --headless=new --user-data-dir="$P" --no-first-run --allow-file-access-from-files --virtual-time-budget=6000 --no-pdf-header-footer --print-to-pdf="$(cygpath -w "$PWD/../../SnowCar-plan.pdf")" "file:///$(cygpath -m "$PWD")/plan.html" 2>&1 | grep -iE "written|error" | head -3
ls -la ../../SnowCar-plan.pdf
