#!/bin/sh
# The CRT skin from nothing: the pictures, the textures, skin.ini and ammo.ini, the tests. About nine minutes on 4 cores.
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
# waits for every job started with & and stops when one of them failed (a plain wait forgets that)
JOBS=
bg() { "$@" & JOBS="$JOBS $!"; }
ready() { for p in $JOBS; do wait "$p" || { echo "FAILED (see above, or the log in $W/work)"; exit 1; }; done; JOBS=; }
# a test script: its last line, and stop unless that says all is well
check() { "$PY" "$@" > "$W/work/test.log" 2>&1 || { tail -5 "$W/work/test.log"; exit 1; }; tail -1 "$W/work/test.log"; if grep -q "^BAD" "$W/work/test.log"; then exit 1; fi; }

say "drawn: X-ray, heart, glass, phosphor, paper"
bg "$PY" scan.py "$W/out"; bg "$PY" heart.py "$W/out"; bg "$PY" screens.py "$W/out"; bg "$PY" phosphor.py "$W/ph"; bg "$PY" paper.py "$W/paper"; ready
say "drawn: faces, cartridges"
for f in courier lady ghoul; do bg "$PY" face.py "$W/face" --who $f; done
bg "$PY" rounds.py "$W/rows"; ready
say "rendered: the cases"
for c in tower tower_lit tower_bare liquid clock clock_lit ammo melee cells cells_lit fuel fuel_on printer clipboard compass polygraph enemy enemy_lit; do
  "$PY" cases.py $c "$W/out" > "$W/work/$c.log" 2>&1 || { tail -5 "$W/work/$c.log"; exit 1; }
done
say "textures, fonts"
for g in "tower" "face" "rows" "ammo clock paper compass sneak misc prompt"; do bg sh -c '"$0" export.py "$1" "$2" $3 > "$4" 2>&1' "$PY" "$W" "$MOD" "$g" "$W/work/export_${g%% *}.log"; done; ready
cat "$W"/work/export_*.log
"$PY" fonts.py "$MOD/textures/fonts"
say "skin.ini, ammo.ini"
"$PY" make_skin.py "$MOD"
"$PY" ammo.py "$MOD"
if [ "$MOD" = "$REPO/crt" ]; then
  say "tests"
  check test_skin.py "$REPO"
  check test_script.py "$REPO"
  check "$REPO/tools/lint/gek_lint.py" "$MOD"/NVSE/user_defined_functions/FORESKIN_CRT/*.gek "$MOD"/NVSE/plugins/scripts/*.txt
fi
say "done"
