#!/bin/sh
# git for the Claude sandbox on the user's computer. That sandbox cannot delete files, and git deletes its
# *.lock file whenever it ends without writing (e.g. a refresh that changed nothing) - the left-over lock then
# blocks every later git command. This runs git without optional locks, then moves any left-over lock into
# <common .git>/stale-locks/ (safe to delete by hand). Works in the main checkout and in worktrees.
# Do not use it while git runs in another terminal.
#   sh tools/sgit.sh status / add / commit ...
cd "$(dirname "$0")/.." || exit 1
GIT_OPTIONAL_LOCKS=0 git "$@"
rc=$?
common=$(git rev-parse --git-common-dir 2>/dev/null) || exit $rc
mkdir -p "$common/stale-locks"
find "$common" -name "*.lock" -not -path "*/stale-locks/*" 2>/dev/null | while read -r l; do
  mv "$l" "$common/stale-locks/$(echo "$l" | tr / _).$(date +%s)"
  echo "sgit: moved left-over $l to stale-locks/" >&2
done
exit $rc
