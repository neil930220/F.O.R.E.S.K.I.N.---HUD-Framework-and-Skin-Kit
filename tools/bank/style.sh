#!/bin/sh
# Switch the B.A.N.K. style of the dev mod: sh tools/bank/style.sh A|C
# Copies Frame_<key>.xml -> Frame.xml and Style_<key>.ini -> style.ini into "FORESKIN - BANK (dev)" (old ones backed
# up to HSF_dev_attic/incoming/style-<ts>/). Refuses while FalloutNV.exe runs (XML is read at game start).
set -e
K="$1"
case "$K" in A|C) ;; *) echo "usage: sh tools/bank/style.sh A|C"; exit 1;; esac
if ps -eo args | grep -i "falloutnv.exe" | grep -v grep >/dev/null; then echo "the game is running - close it first"; exit 1; fi
HERE=$(cd "$(dirname "$0")/../.." && pwd)
ROOT=/mnt/win-extra2/fallout_nuclear_sunset
D="$ROOT/game/mods/FORESKIN - BANK (dev)"
B="$ROOT/HSF_dev_attic/incoming/style-$(date +%Y%m%d-%H%M%S)-$K"
mkdir -p "$B"
cp -p "$D/menus/prefabs/BANK/Frame.xml" "$B/" 2>/dev/null || true
cp -p "$D/Config/FORESKIN/Addons/BANK/style.ini" "$B/" 2>/dev/null || true
mkdir -p "$D/Config/FORESKIN/Addons/BANK"
cp "$HERE/bank/menus/prefabs/BANK/Frame_$K.xml" "$D/menus/prefabs/BANK/Frame.xml"
cp "$HERE/bank/Config/FORESKIN/Addons/BANK/Style_$K.ini" "$D/Config/FORESKIN/Addons/BANK/style.ini"
echo "$(date '+%Y-%m-%d %H:%M:%S') style.sh: FORESKIN - BANK (dev) Frame.xml + style.ini = style $K. Backup $B" >> "$ROOT/HSF_dev_attic/DEPLOYED.txt"
echo "B.A.N.K. style $K installed in the dev mod (backup $B) - start the game"
