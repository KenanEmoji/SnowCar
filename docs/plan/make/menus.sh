#!/usr/bin/env bash
# usage: menus.sh [number ...]. Takes the settings designs as 1600 x 900 pictures, side by side in time.
cd "$(dirname "$0")"; for i in ${@:-5 6 7}; do ( P="$(cygpath -w "$(mktemp -d)")"; "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" --headless=new --user-data-dir="$P" --no-first-run --allow-file-access-from-files --hide-scrollbars --force-device-scale-factor=1.5 --window-size=1600,900 --virtual-time-budget=5000 --screenshot="$(cygpath -w "$PWD/../img/menu_$i.png")" "file:///$(cygpath -m "$PWD")/menus.html#m$i" >/dev/null 2>&1 ) & done; wait
powershell -NoProfile -c "Add-Type -AssemblyName System.Drawing; foreach(\$i in '${*:-5 6 7}'.Split()){ \$p='$(cygpath -w "$PWD/../img")\menu_'+\$i; \$b=New-Object Drawing.Bitmap (\$p+'.png'); \$b.Save(\$p+'.jpg',[Drawing.Imaging.ImageFormat]::Jpeg); \$b.Dispose(); Remove-Item (\$p+'.png') }"
ls -la ../img/menu_*.jpg | awk '{print $5,$9}'
