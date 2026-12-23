#!/bin/sh
# Downloads the compiler build.sh uses (llvm-mingw, i686 target, runs on x86_64 Linux) next to this script.
# Needs network: run it in a cloud/Linux shell, not in the sandbox that only sees the game folder.
set -e
cd "$(dirname "$0")"
V=20241217
N=llvm-mingw-$V-ucrt-ubuntu-20.04-x86_64
if [ -d "$N" ]; then echo "$N already here"; exit 0; fi
SHA=cfe4aac3d245a77d8cd0c41bdcd7971b1002c771d3bba2ac39702733b0fb0c12
curl -fL -o llvm-mingw.tar.xz "https://github.com/mstorsjo/llvm-mingw/releases/download/$V/$N.tar.xz"
echo "$SHA  llvm-mingw.tar.xz" | sha256sum -c - || { echo "the download is not the expected file (broken off?) - try again"; exit 1; }
# unpacked beside and renamed at the end: a folder with this name is a whole one
rm -rf toolchain.tmp
mkdir toolchain.tmp
tar xf llvm-mingw.tar.xz -C toolchain.tmp
mv "toolchain.tmp/$N" "$N"
rmdir toolchain.tmp
rm -f llvm-mingw.tar.xz
echo "ready: $N"
