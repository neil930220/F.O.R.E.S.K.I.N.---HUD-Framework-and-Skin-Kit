#!/bin/sh
# B.A.N.K. screenshot watcher (Hyprland/Wayland: grim). Follows FORESKIN.log and takes a full-screen shot
# ~1.5 s after the trade screen opens, after the deal grid gets its first item and after each DEAL.
# Shots: HSF_dev_attic/incoming/shots/<time>-<event>.png, the newest 20 kept (older ones moved to shots/old/).
# Run it in a terminal while testing: sh tools/bank/shot_watch.sh   (Ctrl+C stops it)
ROOT=/mnt/win-extra2/fallout_nuclear_sunset
LOG="$ROOT/game/overwrite/config/FORESKIN/FORESKIN.log"
OUT="$ROOT/HSF_dev_attic/incoming/shots"
mkdir -p "$OUT/old"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}" XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
tail -n 0 -F "$LOG" 2>/dev/null | while IFS= read -r line; do
	case "$line" in
		"bank: merchant "*) ev=open ;;
		"bank: deal grid got its first item"*) ev=tray ;;
		"bank: DEAL done"*) ev=deal ;;
		*) continue ;;
	esac
	sleep 1.5
	f="$OUT/$(date +%Y%m%d-%H%M%S)-$ev.png"
	grim -t png "$f" && echo "shot $f"
	ls -1t "$OUT"/*.png 2>/dev/null | tail -n +21 | while read -r o; do mv "$o" "$OUT/old/"; done
done
