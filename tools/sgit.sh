#!/bin/sh
# git for the Claude sandbox on the user's computer. That sandbox cannot delete files, and git deletes its
# *.lock file whenever it ends without writing (e.g. a refresh that changed nothing) - the left-over lock then
# blocks every later git command. This runs git without optional locks, then moves any left-over lock into
# .git/stale-locks/ (safe to delete by hand). Do not use it while git runs in another terminal.
#   sh tools/sgit.sh status / add / commit ...
cd "$(dirname "$0")/.." || exit 1
GIT_OPTIONAL_LOCKS=0 git "$@"
rc=$?
find .git -name "*.lock" -not -path ".git/stale-locks/*" 2>/dev/null | while read -r l; do
  mkdir -p .git/stale-locks
  mv "$l" ".git/stale-locks/$(echo "$l" | tr / _).$(date +%s)"
  echo "sgit: moved left-over $l to .git/stale-locks/" >&2
done
exit $rc
