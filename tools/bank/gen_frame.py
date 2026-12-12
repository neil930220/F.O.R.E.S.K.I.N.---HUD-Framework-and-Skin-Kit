#!/usr/bin/env python3
"""Writes bank/menus/prefabs/BANK/Frame.xml: the B.A.N.K. frame as a static include of BarterMenu (UIO line in
bank/uio/public/BANK.txt). The tiles exist from the menu's creation on; scripts only set traits (visible, x, y,
string). Runtime InjectUIComponent into BarterMenu crashed the game in the menu fade (SetNodeAlpha 0x00712450 walking
a freed NiNode; bisect 2026-12-12: hide only = no crash, frame inject without hiding = crash on the first open).
Same tiles, names and values Build.gek injected (Box: colour r*65536+g*256+b, alpha, depth; Txt: zoom, justify,
colour 1 light / 2 yellow / 3 dim)."""
import os

BOX = [  # name x y w h colour alpha depth
    ("Bg", 0, 0, 1640, 880, 789774, 246, 1), ("TtlBar", 0, 0, 1640, 46, 1579290, 255, 2),
    ("EscB", 1480, 6, 150, 34, 4210752, 255, 3),
    ("TrPl", 20, 60, 640, 800, 1710876, 255, 2), ("TrHd", 20, 60, 640, 36, 2368806, 255, 3),
    ("TrF", 610, 96, 50, 764, 1316118, 255, 3),
    ("TbB", 680, 60, 138, 44, 2631978, 255, 3), ("TbS", 822, 60, 138, 44, 2631978, 255, 3),
    ("TbOn", 680, 100, 138, 4, 15127180, 255, 4), ("Deal", 680, 114, 280, 56, 4603944, 255, 3),
    ("DlPl", 680, 180, 280, 680, 1710876, 255, 2),
    ("StPl", 980, 60, 640, 800, 1710876, 255, 2), ("StHd", 980, 60, 640, 36, 2368806, 255, 3),
    ("StQ", 1400, 64, 210, 28, 1052946, 255, 4), ("StF", 980, 96, 50, 764, 1316118, 255, 3),
    ("Hov", 0, 0, 10, 10, 16777215, 28, 20),
]
TXT = [  # name x y string zoom justify colour
    ("Logo", 20, 10, "B.A.N.K.", 110, 1, 2), ("Ttl", 170, 12, ".", 95, 1, 1),
    ("Esc", 1555, 11, "LEAVE", 75, 2, 1),
    ("TrT", 32, 66, "SHOWCASE", 90, 1, 1), ("TrR", 596, 68, "REFRESH STORE", 75, 4, 3),
    ("TbBt", 749, 70, "BUY", 95, 2, 1), ("TbSt", 891, 70, "SELL", 95, 2, 1),
    ("DealT", 820, 126, "DEAL!", 120, 2, 2), ("DlT", 820, 500, "drag items here - M3", 80, 2, 3),
    ("Info", 690, 190, "hover an item", 62, 1, 1), ("DlSum", 820, 830, "0", 95, 2, 2),
    ("StT", 1040, 66, "STASH", 90, 1, 1), ("StQt", 1410, 68, "SEARCH", 75, 1, 3),
]
COL = {1: (205, 208, 200), 2: (230, 210, 140), 3: (120, 122, 120)}
TRAITS = ["_st 1", "_on 0", "_dll 0", "_disc 0", "_bm 0", "_sm 0", "_tab 0", "_mp 0", "_hz 0", "_quit 0", "_tk 0",
          "_fc 0", "_md 3", "_ow 0", "_kq 1", "_ox 0", "_oy 0"]

out = ['<!-- B.A.N.K. frame, static include of BarterMenu (tools/bank/gen_frame.py writes this file). Hidden until',
       '     BANK\\Make.gek shows it. -->',
       '<rect name="BANK"><locus>1</locus><visible>0</visible><x>0</x><y>0</y><width>1640</width><height>880</height>'
       '<depth>150</depth>']
for t in TRAITS:
    k, v = t.split()
    out.append(f'\t<{k}>{v}</{k}>')
for n, x, y, w, h, c, a, d in BOX:
    r, g, b = c // 65536, (c // 256) % 256, c % 256
    vis = '<visible>0</visible>' if n == "Hov" else ''
    out.append(f'\t<image name="{n}"><filename>FORESKIN\\white.dds</filename><systemcolor>0</systemcolor><red>{r}</red>'
               f'<green>{g}</green><blue>{b}</blue><alpha>{a}</alpha><x>{x}</x><y>{y}</y><width>{w}</width>'
               f'<height>{h}</height><zoom>-1</zoom><depth>{d}</depth>{vis}</image>')
for n, x, y, s, z, j, c in TXT:
    r, g, b = COL[c]
    out.append(f'\t<text name="{n}"><string>{s}</string><font>1</font><justify>{j}</justify><systemcolor>0</systemcolor>'
               f'<red>{r}</red><green>{g}</green><blue>{b}</blue><alpha>255</alpha><x>{x}</x><y>{y}</y>'
               f'<zoom>{z}</zoom><depth>30</depth></text>')
out.append('</rect>')
root = os.path.join(os.path.dirname(__file__), '..', '..', 'bank')
with open(os.path.join(root, 'menus', 'prefabs', 'BANK', 'Frame.xml'), 'w', newline='\r\n') as f:
    f.write('\n'.join(out) + '\n')
with open(os.path.join(root, 'uio', 'public', 'BANK.txt'), 'w', newline='\r\n') as f:
    f.write('BANK\\Frame.xml::BarterMenu\ntrue\n')
print('ok', len(BOX), 'boxes', len(TXT), 'texts')
