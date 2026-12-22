#!/bin/sh
# The CRT skin from nothing: the pictures, the textures, skin.ini and ammo.ini, the tests. About a quarter of an hour on 4 cores.
#
#   PY=<python> CRT_FONTS=<folder> sh tools/crt/build.sh <work folder> [mod folder, else the repo's crt/]
#
# <python>: 3.13 with  pip install bpy numpy scipy numba pillow fonttools quicktex   (bpy = Blender without its window)
# CRT_FONTS: the free fonts as .ttf - vt323-400, special-elite-400, overpass-mono-700, permanent-marker-400, barlow-condensed-500 / 600 /
#            700, josefin-sans-700, saira-stencil-one-400 (the npm packages @fontsource/<name> have them as .woff2: fonttools converts)
# One picture alone: see the first lines of the script that draws it, then export.py <work folder> <mod folder> <group>.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
[ -n "$1" ] || { sed -n '2,11p' "$0"; exit 1; }
mkdir -p "$1"
W=$(cd "$1" && pwd)
MOD=${2:-$REPO/crt}
PY=${PY:-python3}
mkdir -p "$W/out" "$W/paper" "$W/ph" "$W/face" "$W/rows" "$W/work" "$MOD/textures/fonts"
MOD=$(cd "$MOD" && pwd)
cd "$HERE"
say() { echo "$(date +%T) $*"; }

say "drawn: X-ray, heart, glass, phosphor, paper"
"$PY" scan.py "$W/out" & "$PY" heart.py "$W/out" & "$PY" screens.py "$W/out" & "$PY" phosphor.py "$W/ph" & "$PY" paper.py "$W/paper" & wait
say "drawn: faces, cartridges"
for f in courier lady ghoul; do "$PY" face.py "$W/face" --who $f & done
"$PY" rounds.py "$W/rows" & wait
say "rendered: the cases"
for c in tower tower_lit tower_bare liquid clock clock_lit ammo melee cells cells_lit fuel fuel_on printer clipboard compass polygraph enemy enemy_lit; do
  "$PY" cases.py $c "$W/out" > "$W/work/$c.log" 2>&1 || { tail -5 "$W/work/$c.log"; exit 1; }
done
say "textures, fonts"
for g in "tower" "face" "rows" "ammo clock paper compass sneak misc prompt"; do "$PY" export.py "$W" "$MOD" $g > "$W/work/export_${g%% *}.log" 2>&1 & done; wait
cat "$W"/work/export_*.log
"$PY" fonts.py "$MOD/textures/fonts"
say "skin.ini, ammo.ini"
"$PY" make_skin.py "$MOD"
"$PY" ammo.py "$MOD"
if [ "$MOD" = "$REPO/crt" ]; then
  say "tests"
  "$PY" test_skin.py "$REPO" | tail -1
  "$PY" test_script.py "$REPO" | tail -1
  "$PY" "$REPO/tools/lint/gek_lint.py" "$MOD"/NVSE/user_defined_functions/FORESKIN_CRT/*.gek "$MOD"/NVSE/plugins/scripts/*.txt | tail -1
fi
say "done"
