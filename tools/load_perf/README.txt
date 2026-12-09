Offline checks of chat/load-perf (2026-12-09). Run from the repo root.

restart_eq.cpp  old vs new ComputeRestart core on EFT + CONDOM + SACK, 40 runs with random changes:
                g++ -O2 -std=c++17 -Ieditor/src tools/load_perf/restart_eq.cpp editor/src/skin.cpp -o /tmp/eq && /tmp/eq .
f11_diff.cpp    what F11 would push for some typical skin.ini changes (copy of RereadQueue's diff / sorting):
                g++ -O2 -std=c++17 -Ieditor/src tools/load_perf/f11_diff.cpp editor/src/skin.cpp -o /tmp/f11 && /tmp/f11 .
ini_bench.c     GetPrivateProfileStringA cost under Wine (copy eft.ini / condom.ini / vanilla.ini next to it first):
                winegcc -O2 -o b.exe ini_bench.c && wine ./b.exe   (22-29 us a call here, no MO2 in between)
