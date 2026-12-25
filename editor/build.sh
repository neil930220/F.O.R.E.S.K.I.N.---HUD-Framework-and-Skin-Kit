#!/bin/sh
set -e
cd "$(dirname "$0")"
TC=$(ls -d llvm-mingw-*)/bin
CXX=$TC/i686-w64-mingw32-clang++
mkdir -p build
FLAGS="-O2 -std=c++17 -Iimgui -Iimgui/backends -DIMGUI_DISABLE_DEFAULT_SHELL_FUNCTIONS -DIMGUI_DISABLE_OBSOLETE_FUNCTIONS -Wall -Wno-unused-function"
# a header (or the font) that is newer than an object file makes all of them again
NEW=$(ls -t src/*.h src/*.inc imgui/*.h imgui/backends/*.h | head -1)
for f in imgui/imgui.cpp imgui/imgui_draw.cpp imgui/imgui_tables.cpp imgui/imgui_widgets.cpp imgui/backends/imgui_impl_dx9.cpp src/skin.cpp src/varids.cpp src/main.cpp; do
  o=build/$(basename $f .cpp).o
  if [ ! -f $o ] || [ $f -nt $o ] || [ "$NEW" -nt $o ]; then $CXX $FLAGS -c $f -o $o; fi
done
$CXX -shared -static -s -o build/HSFEditor.dll build/*.o -luser32 -lshell32
