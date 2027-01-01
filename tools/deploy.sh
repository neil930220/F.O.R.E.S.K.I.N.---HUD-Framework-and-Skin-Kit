#!/bin/sh
# Copy the repo's mod files into the MO2 dev mods, so the game runs this checkout.
#   tools/deploy.sh                 core/ -> "FORESKIN (dev)", eft/ -> "FORESKIN - EFT (dev)", config/ skipped
#   tools/deploy.sh --with-config   also config/ (overwrites FORESKIN.ini and skin.ini edits made in game!)
# Only files that differ are copied; the old copy goes to HSF_dev_attic/incoming/deploy-<time>/ first.
# Config files that differ are named, not copied. bank/ -> "FORESKIN - BANK (dev)", and the other add-ons and skins below.
# Files are never deleted (the Claude sandbox cannot delete): a file removed from the repo stays in the
# dev folder until you delete it yourself. Prints sha256 (16) of every copied file.
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd)
BASE=$(cd "$REPO/.." && pwd)
# the folder that holds game/ (the repo, or a worktree under FORESKIN-wt/)
while [ ! -d "$BASE/game/mods" ] && [ "$BASE" != "/" ]; do BASE=$(dirname "$BASE"); done
MODS="$BASE/game/mods"
STAMP=$(date +%Y%m%d-%H%M%S)
BAK="$BASE/HSF_dev_attic/incoming/deploy-$STAMP"
CFG=0
[ "$1" = "--with-config" ] && CFG=1
n=0
sync_dir() {
  src="$1"; dst="$2"
  [ -d "$dst" ] || { echo "missing dev mod: $dst"; exit 1; }
  ( cd "$src" && find . -type f ) | sort | while read -r f; do
    if [ -f "$dst/$f" ] && cmp -s "$src/$f" "$dst/$f"; then continue; fi
    case "$f" in
      # sprite sheets: nothing in them is ever edited in game
      ./[Cc]onfig/FORESKIN/Sheets/*) ;;
      # (B.A.N.K., S.H.A.F.T.: Config)
      ./[Cc]onfig/*) [ $CFG = 1 ] || { if [ -f "$dst/$f" ]; then echo "left alone (differs): $(basename "$dst")/${f#./}"; else echo "NOT there yet, needs --with-config: $(basename "$dst")/${f#./}"; fi; continue; } ;;
    esac
    if [ -f "$dst/$f" ]; then mkdir -p "$BAK/$(basename "$dst")/$(dirname "$f")"; cp "$dst/$f" "$BAK/$(basename "$dst")/$f"; fi
    mkdir -p "$dst/$(dirname "$f")"
    cp "$src/$f" "$dst/$f"
    echo "$(sha256sum "$dst/$f" | cut -c1-16) $(basename "$dst")/${f#./}"
  done
}
sync_dir "$REPO/core" "$MODS/FORESKIN (dev)"
sync_dir "$REPO/eft" "$MODS/FORESKIN - EFT (dev)"
# the optional TTW weapon icons are only textures: they go into the same dev mod as core/
sync_dir "$REPO/ttw" "$MODS/FORESKIN (dev)"
# the S.H.A.F.T. addon is a mod of its own (config/ is its addon.ini: only with --with-config)
[ -d "$REPO/shaft" ] && [ -d "$MODS/FORESKIN - SHAFT (dev)" ] && sync_dir "$REPO/shaft" "$MODS/FORESKIN - SHAFT (dev)"
[ -d "$REPO/shaft_operator" ] && [ -d "$MODS/FORESKIN - SHAFT Operator (dev)" ] && sync_dir "$REPO/shaft_operator" "$MODS/FORESKIN - SHAFT Operator (dev)"
[ -d "$REPO/shaft_operator_smooth" ] && [ -d "$MODS/FORESKIN - SHAFT Operator Smooth (dev)" ] && sync_dir "$REPO/shaft_operator_smooth" "$MODS/FORESKIN - SHAFT Operator Smooth (dev)"
[ -d "$REPO/shaft_vaultboy" ] && [ -d "$MODS/FORESKIN - SHAFT Vault Boy (dev)" ] && sync_dir "$REPO/shaft_vaultboy" "$MODS/FORESKIN - SHAFT Vault Boy (dev)"
[ -d "$REPO/shaft_vaultboy_smooth" ] && [ -d "$MODS/FORESKIN - SHAFT Vault Boy Smooth (dev)" ] && sync_dir "$REPO/shaft_vaultboy_smooth" "$MODS/FORESKIN - SHAFT Vault Boy Smooth (dev)"
# the C.O.N.D.O.M. addon (power armour HUD), a mod of its own like S.H.A.F.T.
[ -d "$REPO/condom" ] && [ -d "$MODS/FORESKIN - CONDOM (dev)" ] && sync_dir "$REPO/condom" "$MODS/FORESKIN - CONDOM (dev)"
[ -d "$REPO/shaft_smooth" ] && [ -d "$MODS/FORESKIN - SHAFT Smooth (dev)" ] && sync_dir "$REPO/shaft_smooth" "$MODS/FORESKIN - SHAFT Smooth (dev)"
[ -d "$REPO/shaft_smooth_clear" ] && [ -d "$MODS/FORESKIN - SHAFT Smooth Clear (dev)" ] && sync_dir "$REPO/shaft_smooth_clear" "$MODS/FORESKIN - SHAFT Smooth Clear (dev)"
[ -d "$REPO/shaft_operator_smooth_classic" ] && [ -d "$MODS/FORESKIN - SHAFT Operator Smooth Classic (dev)" ] && sync_dir "$REPO/shaft_operator_smooth_classic" "$MODS/FORESKIN - SHAFT Operator Smooth Classic (dev)"
[ -d "$REPO/shaft_vaultboy_smooth_classic" ] && [ -d "$MODS/FORESKIN - SHAFT Vault Boy Smooth Classic (dev)" ] && sync_dir "$REPO/shaft_vaultboy_smooth_classic" "$MODS/FORESKIN - SHAFT Vault Boy Smooth Classic (dev)"
# the S.A.C.K. loot grid prototype is a mod of its own too (config/ is its SACK.ini: only with --with-config)
[ -d "$REPO/sack" ] && [ -d "$MODS/FORESKIN - SACK (dev)" ] && sync_dir "$REPO/sack" "$MODS/FORESKIN - SACK (dev)"
# B.A.N.K. (its bank.ini is under Config/)
[ -d "$REPO/bank" ] && [ -d "$MODS/FORESKIN - BANK (dev)" ] && sync_dir "$REPO/bank" "$MODS/FORESKIN - BANK (dev)"
# O.V.U.M. (Pip-Boy overlay, chat/ovum-0.16) is a mod of its own too: ovum/ -> "FORESKIN - OVUM (dev)" (config/ is its
# addon.ini: only with --with-config). Until 12-20 its files were copied into FORESKIN (dev) by hand.
[ -d "$REPO/ovum" ] && [ -d "$MODS/FORESKIN - OVUM (dev)" ] && sync_dir "$REPO/ovum" "$MODS/FORESKIN - OVUM (dev)"
# B.O.N.E.R. (chat/limb): the addon plus its DEV-ONLY placeholder pictures (boner_placeholder/, never packaged) into one
# dev mod; its addon.ini is under config/, so the first copy needs --with-config or a copy by hand
[ -d "$REPO/boner" ] && [ -d "$MODS/FORESKIN - BONER (dev)" ] && sync_dir "$REPO/boner" "$MODS/FORESKIN - BONER (dev)"
[ -d "$REPO/boner_placeholder" ] && [ -d "$MODS/FORESKIN - BONER (dev)" ] && sync_dir "$REPO/boner_placeholder" "$MODS/FORESKIN - BONER (dev)"
# the CRT skin, a mod of its own like the EFT one; its skin.ini and sprite sheet inis are under config/, so the first copy needs
# --with-config or a copy by hand
[ -d "$REPO/crt" ] && [ -d "$MODS/FORESKIN - CRT (dev)" ] && sync_dir "$REPO/crt" "$MODS/FORESKIN - CRT (dev)"
# the Outlaw skin: the same
[ -d "$REPO/outlaw" ] && [ -d "$MODS/FORESKIN - Outlaw (dev)" ] && sync_dir "$REPO/outlaw" "$MODS/FORESKIN - Outlaw (dev)"
C=$(cd "$REPO" && GIT_OPTIONAL_LOCKS=0 git rev-parse --short HEAD 2>/dev/null || echo "?")
B=$(cd "$REPO" && GIT_OPTIONAL_LOCKS=0 git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "?")
D=$(cd "$REPO" && GIT_OPTIONAL_LOCKS=0 git status --porcelain 2>/dev/null | grep -q . && echo " +uncommitted" || true)
echo "$STAMP  $B @ $C$D" >> "$BASE/HSF_dev_attic/DEPLOYED.txt"
echo "deployed $B @ $C$D (logged in HSF_dev_attic/DEPLOYED.txt)"
