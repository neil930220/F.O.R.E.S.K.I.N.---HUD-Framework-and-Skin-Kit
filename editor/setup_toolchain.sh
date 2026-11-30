#!/bin/sh
# Downloads the compiler build.sh uses (llvm-mingw, i686 target, runs on x86_64 Linux) next to this script.
# Needs network: run it in a cloud/Linux shell, not in the sandbox that only sees the game folder.
set -e
cd "$(dirname "$0")"
V=20241217
N=llvm-mingw-$V-ucrt-ubuntu-20.04-x86_64
if [ -d "$N" ]; then echo "$N already here"; exit 0; fi
curl -L -o llvm-mingw.tar.xz "https://github.com/mstorsjo/llvm-mingw/releases/download/$V/$N.tar.xz"
tar xf llvm-mingw.tar.xz
rm -f llvm-mingw.tar.xz
echo "ready: $N"
