#!/bin/sh
# Tests of the editor DLL's parts that run without the game: xNVSE's ids for new strings and arrays (src/varids.cpp).
#   sh editor/test/run.sh            with xNVSE's machine code as bytes (needs a g++ that can build 32-bit programs)
#   sh editor/test/run.sh <folder>   also with the real xNVSE and the FORESKIN.dll in editor/build (needs wine and the
#                                    toolchain). <folder>: of its own, with copies of nvse_1_4.dll 6.4.9 and of the game
#                                    prefix's syswow64/vcruntime140.dll. The wine prefix, ini and logs are made in it.
set -e
dir=${1:+$(cd "$1" && pwd)}
cd "$(dirname "$0")/.."
mkdir -p build
if [ -z "$dir" ]; then
  g++ -m32 -O2 -std=c++17 -Wall -Wextra -o build/varids_test test/varids_test.cpp src/varids.cpp
  exec build/varids_test
fi
CXX="$(ls -d "$PWD"/llvm-mingw-*)/bin/i686-w64-mingw32-clang++ -O2 -std=c++17 -static -s"
$CXX -o "$dir/varids_test.exe" test/varids_test.cpp src/varids.cpp
$CXX -o "$dir/varids_nvse.exe" test/varids_nvse.cpp
cp build/HSFEditor.dll "$dir/FORESKIN.dll"
cd "$dir"
export WINEPREFIX="$dir/prefix" WINEDEBUG=-all WINEDLLOVERRIDES="vcruntime140=n"
bad=0
wine varids_test.exe || bad=1
for mode in "" off other; do
  echo "== varids_nvse.exe $mode"
  rm -f FORESKIN_editor.log
  wine varids_nvse.exe $mode || bad=1
done
exit $bad
