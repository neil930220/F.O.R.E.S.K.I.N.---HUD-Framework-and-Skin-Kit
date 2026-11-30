#!/bin/sh
# git for the Claude sandbox on the user's computer. That sandbox cannot delete files, and git deletes its
# *.lock file whenever it ends without writing (e.g. a refresh that changed nothing) - the left-over lock then
# blocks every later git command. This runs git without optional locks, then moves git's own left-over lock
# files (index / HEAD / config / refs / worktree locks, nothing else - other tools keep locks in .git too) into
# <common .git>/stale-locks/ (safe to delete by hand). Works in the main checkout and in worktrees.
# Do not use it while git runs in another terminal.
#   sh tools/sgit.sh status / add / commit ...
cd "$(dirname "$0")/.." || exit 1
GIT_OPTIONAL_LOCKS=0 git "$@"
rc=$?
common=$(git rev-parse --git-common-dir 2>/dev/null) || exit $rc
mkdir -p "$common/stale-locks"
{
  find "$common" -maxdepth 1 -type f -name "*.lock"
  find "$common/refs" -type f -name "*.lock" 2>/dev/null
  find "$common/worktrees" -mindepth 2 -maxdepth 2 -type f -name "*.lock" 2>/dev/null
  find "$common/objects" -maxdepth 1 -type f -name "maintenance.lock" 2>/dev/null
} | while read -r l; do
  mv "$l" "$common/stale-locks/$(echo "$l" | tr / _).$(date +%s)"
  echo "sgit: moved left-over $l to stale-locks/" >&2
done
exit $rc
