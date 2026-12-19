#!/bin/sh
# BANK.dll (the B.A.N.K. add-on's helper plugin) with the editor's compiler: sh editor/setup_toolchain.sh once.
set -e
cd "$(dirname "$0")"
# the toolchain lives in the main checkout's editor/ (gitignored); a git worktree finds it there
TC=$(ls -d ../llvm-mingw-* 2>/dev/null | head -n 1)
if [ -z "$TC" ]; then
  MAIN=$(cd "$(git rev-parse --git-common-dir)/.." && pwd)
  TC=$(ls -d "$MAIN"/editor/llvm-mingw-* 2>/dev/null | head -n 1)
fi
[ -n "$TC" ] || { echo "no llvm-mingw: run sh editor/setup_toolchain.sh"; exit 1; }
TC=$TC/bin
mkdir -p ../../bank/NVSE/plugins
$TC/i686-w64-mingw32-clang++ -O2 -std=c++17 -Wall -Wno-unused-function -shared -static -s \
  -o ../../bank/NVSE/plugins/BANK.dll bank.cpp
echo "built bank/NVSE/plugins/BANK.dll"
