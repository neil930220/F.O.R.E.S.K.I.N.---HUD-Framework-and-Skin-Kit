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
    ("Info", 690, 190, "hover an item", 62, 1, 1), ("DlSum", 820, 826, " ", 85, 2, 2),
    ("DlCap", 820, 796, " ", 62, 2, 3), ("DlWarn", 820, 772, " ", 62, 2, 2),
    ("StT", 1040, 66, "STASH", 90, 1, 1), ("StQt", 1410, 68, "SEARCH", 75, 1, 3),
    ("StQx", 1596, 67, "X", 75, 2, 1),
]
COL = {1: (205, 208, 200), 2: (230, 210, 140), 3: (120, 122, 120)}
TRAITS = ["_st 1", "_on 0", "_dll 0", "_disc 0", "_bm 0", "_sm 0", "_tab 0", "_mp 0", "_hz 0", "_quit 0", "_tk 0",
          "_fc 0", "_md 3", "_ow 0", "_kq 1", "_ox 0", "_oy 0",
          # M3: drag state (0 idle, 1 pressed, 2 dragging), item, press point, right button, caps
          "_dg 0", "_dj -1", "_dx 0", "_dy 0", "_rq 0", "_pc 0", "_tc 0",
          # M4: FORESKIN:BuyPerk in / out
          "_pfh 0", "_pfl 0", "_pa 0", "_pok 0"]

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
    wrap = '<wrapwidth>262</wrapwidth>' if n == "Info" else ''
    if n == "StQx":
        wrap += '<visible>0</visible>'
    out.append(f'\t<text name="{n}"><string>{s}</string><font>1</font><justify>{j}</justify><systemcolor>0</systemcolor>{wrap}'
               f'<red>{r}</red><green>{g}</green><blue>{b}</blue><alpha>255</alpha><x>{x}</x><y>{y}</y>'
               f'<zoom>{z}</zoom><depth>30</depth></text>')
# ---- M2 grids (same tiles Grid.gek injected): T = trader showcase (x 20, filters at 610), S = stash (x 1030,
# filters at 980). 10 x 13 cells of 56 lines, 80 item slots C0..C79 (Page.gek places, sizes and fills them by
# traits), the hover frame Hv, 6 filter buttons + labels, the filter bar, the page label.
def box(n, x, y, w, h, c, a, d, extra=''):
    r, g, b = c // 65536, (c // 256) % 256, c % 256
    return (f'<image name="{n}"><filename>FORESKIN\\white.dds</filename><systemcolor>0</systemcolor><red>{r}</red>'
            f'<green>{g}</green><blue>{b}</blue><alpha>{a}</alpha><x>{x}</x><y>{y}</y><width>{w}</width>'
            f'<height>{h}</height><zoom>-1</zoom><depth>{d}</depth>{extra}</image>')
def txt(n, x, y, s, z, j, c):
    r, g, b = COL[c]
    return (f'<text name="{n}"><string>{s}</string><font>1</font><justify>{j}</justify><systemcolor>0</systemcolor>'
            f'<red>{r}</red><green>{g}</green><blue>{b}</blue><alpha>255</alpha><x>{x}</x><y>{y}</y>'
            f'<zoom>{z}</zoom><depth>30</depth></text>')
PAR = '<copy src="parent()" trait="%s"/>'
SLOT = ('<rect name="C%d"><locus>1</locus><x>0</x><y>0</y><_w>56</_w><_h>56</_h><_ix>4</_ix><_iy>4</_iy><_iw>48</_iw>'
        '<_ih>48</_ih><visible>0</visible><depth>4</depth>'
        '<image name="B"><filename>FORESKIN\\white.dds</filename><systemcolor>0</systemcolor><red>60</red><green>62</green>'
        '<blue>61</blue><alpha>200</alpha><x>1</x><y>1</y><width>' + PAR % '_w' + '<add>-1</add></width><height>'
        + PAR % '_h' + '<add>-1</add></height><zoom>-1</zoom><depth>1</depth></image>'
        '<image name="I"><filename>FORESKIN\\white.dds</filename><alpha>255</alpha><x>' + PAR % '_ix' + '</x><y>'
        + PAR % '_iy' + '</y><width>' + PAR % '_iw' + '</width><height>' + PAR % '_ih' + '</height><zoom>-1</zoom>'
        '<depth>2</depth></image>'
        '<text name="P"><string>.</string><font>1</font><justify>1</justify><systemcolor>0</systemcolor><red>235</red>'
        '<green>215</green><blue>145</blue><alpha>255</alpha><x>4</x><y>1</y><zoom>55</zoom><depth>5</depth></text>'
        '<text name="N"><string>.</string><font>1</font><justify>4</justify><systemcolor>0</systemcolor><red>215</red>'
        '<green>218</green><blue>210</blue><alpha>255</alpha><x>' + PAR % '_w' + '<add>-4</add></x><y>' + PAR % '_h'
        + '<add>-19</add></y><zoom>55</zoom><depth>5</depth></text></rect>')
for L, gx, fx in (("T", 20, 610), ("S", 1030, 980)):
    out.append(f'\t<rect name="{L}"><locus>1</locus><x>{gx}</x><y>96</y><depth>5</depth><_pg>0</_pg><_pgn>1</_pgn>'
               f'<_ft>0</_ft><_hj>-1</_hj><_cnt>0</_cnt>')
    for i in range(11):
        out.append('\t\t' + box(f'V{i}', i * 56, 0, 1, 728, 2895150, 255, 3))
    for i in range(14):
        out.append('\t\t' + box(f'H{i}', 0, i * 56, 561, 1, 2895150, 255, 3))
    for k in range(80):
        out.append('\t\t' + SLOT % k)
    out.append('\t\t' + box('Hv', 0, 0, 56, 56, 16777215, 45, 8, '<visible>0</visible>'))
    out.append('\t</rect>')
    for i, lab in enumerate(("ALL", "WPN", "AMMO", "GEAR", "AID", "MISC")):
        out.append('\t' + box(f'{L}F{i}', fx, 96 + i * 60, 50, 56, 2632486, 255, 4))
        out.append('\t' + txt(f'{L}F{i}t', fx + 25, 114 + i * 60, lab, 48, 2, 1))
    out.append('\t' + box(f'{L}FOn', fx, 96, 4, 56, 15127180, 255, 5))
    out.append('\t' + txt(f'{L}Pg', gx + 280, 830, "1 / 1", 70, 2, 3))
# ---- M3: the deal tray rows (13, Tray.gek fills them) and the drag ghost (Drag.gek moves it)
for i in range(13):
    out.append(f'\t<rect name="R{i}"><locus>1</locus><x>686</x><y>{240 + i * 40}</y><visible>0</visible><depth>6</depth>'
               + box('B', 0, 0, 268, 36, 2631978, 255, 1)
               + '<text name="Nm"><string>.</string><font>1</font><justify>1</justify><systemcolor>0</systemcolor>'
                 '<wrapwidth>190</wrapwidth><red>205</red><green>208</green><blue>200</blue><alpha>255</alpha><x>8</x>'
                 '<y>6</y><zoom>58</zoom><depth>3</depth></text>'
               + '<text name="Pr"><string>.</string><font>1</font><justify>4</justify><systemcolor>0</systemcolor>'
                 '<red>235</red><green>215</green><blue>145</blue><alpha>255</alpha><x>262</x><y>6</y><zoom>62</zoom>'
                 '<depth>3</depth></text></rect>')
out.append('\t<rect name="Gh"><locus>1</locus><x>0</x><y>0</y><_w>56</_w><_h>56</_h><visible>0</visible><depth>60</depth>'
           '<image name="B"><filename>FORESKIN\\white.dds</filename><systemcolor>0</systemcolor><red>230</red><green>210</green>'
           '<blue>140</blue><alpha>60</alpha><x>0</x><y>0</y><width>' + PAR % '_w' + '</width><height>' + PAR % '_h'
           + '</height><zoom>-1</zoom><depth>1</depth></image>'
           '<image name="I"><filename>FORESKIN\\white.dds</filename><alpha>210</alpha><x>4</x><y>4</y><width>' + PAR % '_w'
           + '<add>-8</add></width><height>' + PAR % '_h' + '<add>-8</add></height><zoom>-1</zoom><depth>2</depth></image></rect>')
out.append('</rect>')
root = os.path.join(os.path.dirname(__file__), '..', '..', 'bank')
with open(os.path.join(root, 'menus', 'prefabs', 'BANK', 'Frame.xml'), 'w', newline='\r\n') as f:
    f.write('\n'.join(out) + '\n')
with open(os.path.join(root, 'uio', 'public', 'BANK.txt'), 'w', newline='\r\n') as f:
    f.write('BANK\\Frame.xml::BarterMenu\ntrue\n')
print('ok', len(BOX), 'boxes', len(TXT), 'texts')
