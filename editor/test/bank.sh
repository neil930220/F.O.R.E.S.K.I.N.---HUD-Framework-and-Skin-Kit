#!/bin/sh
# Tests of B.A.N.K.'s plugin without the game: its rules (typed.h, trade.h) as plain programs, then the built BANK.dll with a
# stand-in for the game and the letters of the keyboard (wine with 32-bit programs, and the toolchain).
#   sh editor/bank/build.sh && sh editor/test/bank.sh
set -e
cd "$(dirname "$0")/.."
out=$(mktemp -d)
for t in typed trade; do
  g++ -std=c++17 -Wall -Wextra -o "$out/$t" test/$t.cpp
  "$out/$t" | grep -v "^ok"
done
CXX="$(ls -d "$PWD"/llvm-mingw-*)/bin/i686-w64-mingw32-clang++ -O1 -std=c++17 -static -s"
$CXX -o "$out/letters.exe" test/letters.cpp
# (its own code far away from where the game's is)
$CXX -Wl,--image-base,0x60000000 -Wl,--disable-dynamicbase -o "$out/bank_game.exe" test/bank_game.cpp
cp ../bank/NVSE/plugins/BANK.dll "$out/"
cd "$out"
mkdir -p Data/Config/FORESKIN/Addons/BANK
printf '[BANK]\r\nDebug=1\r\n' > Data/Config/FORESKIN/Addons/BANK/bank.ini
# (a clean environment: wine 9 falls over a very long one)
run() { env -i HOME="$HOME" PATH="$PATH" WINEPREFIX="${WINEPREFIX:-$out/prefix}" WINEDEBUG=-all wine "$@"; }
bad=0
run letters.exe || bad=1
run bank_game.exe || bad=1
cat BANK_dll.log
exit $bad
